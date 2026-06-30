#!/usr/bin/env bash
# Final pass: Module 4 (cold) + error-zeroed re-run candidates.
# Waits out the SerpAPI 200/hr throttle, PROBES until a real search succeeds
# (never harvests into a throttle => no false zeros), harvests, then syncs.
set -u
cd "C:/Users/nicol/Documents/0. UMA Sync/Market scanning"

M4="4A.D003,4A.D005,4A.D006,4A.D007,4A.D008,4A.D009,4A.D010,4A.D011,4A.D012,4A.D013,4A.D014,4A.D015,4A.D016,4A.D017,4A.D018,4A.D019,4A.D020,4A.D021"

echo "=== final_pass start $(date) ==="

# Initial head-start cooldown; the probe gate below is the real throttle guard.
echo "Cooldown sleep 1500s ($(date))..."
sleep 1500

# Probe gate: one cheap real search; if 429, wait 5 min and retry (cap 12 tries = 1h).
probe() {
python - <<'PY'
import urllib.request,urllib.parse,json,sys
key=[l.split('=',1)[1].strip().strip('"').strip("'") for l in open('.env',encoding='utf-8') if l.startswith('SERPAPI_KEY=')][0]
p={'engine':'google','q':'site:linkedin.com/in/ "Food Editor"','num':1,'api_key':key,'gl':'uk','hl':'en'}
try:
    req=urllib.request.urlopen('https://serpapi.com/search.json?'+urllib.parse.urlencode(p),timeout=40)
    d=json.load(req)
    sys.exit(0 if not d.get('error') else 2)
except urllib.error.HTTPError as e:
    sys.exit(1 if e.code==429 else 2)
except Exception:
    sys.exit(2)
PY
}

tries=0
until probe; do
  rc=$?
  tries=$((tries+1))
  echo "probe blocked (rc=$rc), try $tries — sleeping 300s ($(date))"
  if [ "$tries" -ge 12 ]; then echo "ABORT: still throttled after 1h of probing"; exit 3; fi
  sleep 300
done
echo "probe OK — throttle clear ($(date))"

echo "===== MODULE 4 (excl D001/D002/D004) ($(date)) ====="
python -u run_dorks.py --module 4 --dork-id "$M4"

echo "===== RE-RUN 5A.D007 ($(date)) ====="
python -u run_dorks.py --module 5 --dork-id 5A.D007

echo "===== RE-RUN module 6 error-zeroed ($(date)) ====="
python -u run_dorks.py --module 6 --dork-id 6A.D005,6A.D006,6A.D007,6A.D008,6A.D012,6A.D013

echo "===== SYNC ($(date)) ====="
python -u sync_master.py 2>&1 | tail -8

echo "=== final_pass DONE $(date) ==="
