#!/usr/bin/env bash
# Re-run the 10 suspect zero-yield active dorks in Modules 1-3 (possible false zeros).
set -u
cd "C:/Users/nicol/Documents/0. UMA Sync/Market scanning"

echo "=== suspects_pass start $(date) ==="

probe() {
python - <<'PY'
import urllib.request,urllib.parse,json,sys
key=[l.split('=',1)[1].strip().strip('"').strip("'") for l in open('.env',encoding='utf-8') if l.startswith('SERPAPI_KEY=')][0]
p={'engine':'google','q':'site:linkedin.com/in/ "Food Editor"','num':1,'api_key':key,'gl':'uk','hl':'en'}
try:
    d=json.load(urllib.request.urlopen('https://serpapi.com/search.json?'+urllib.parse.urlencode(p),timeout=40))
    sys.exit(0 if not d.get('error') else 2)
except urllib.error.HTTPError as e:
    sys.exit(1 if e.code==429 else 2)
except Exception:
    sys.exit(2)
PY
}
tries=0
until probe; do
  tries=$((tries+1)); echo "probe blocked (try $tries) — sleeping 300s ($(date))"
  if [ "$tries" -ge 12 ]; then echo "ABORT: throttled"; exit 3; fi
  sleep 300
done
echo "probe OK ($(date))"

echo "===== MODULE 1 suspects ($(date)) ====="
python -u run_dorks.py --module 1 --dork-id 1A.D001,1A.D006,1A.D015,1A.D022

echo "===== MODULE 2 suspects ($(date)) ====="
python -u run_dorks.py --module 2 --dork-id 2A.D003,2A.D004,2A.D009,2A.D013

echo "===== MODULE 3 suspects ($(date)) ====="
python -u run_dorks.py --module 3 --dork-id 3A.D023,3A.D024

echo "===== SYNC ($(date)) ====="
python -u sync_master.py 2>&1 | tail -8

echo "=== suspects_pass DONE $(date) ==="
