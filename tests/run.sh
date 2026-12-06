#!/bin/sh
# Runs every test. Needs Python 3 and Playwright for Python (pip install playwright && playwright install chromium).
cd "$(dirname "$0")/.." || exit 1
python3 -m http.server 8766 >/dev/null 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null' EXIT
sleep 1
status=0
echo "== Logic =="
python3 tests/logic_test.py || status=1
echo "== Flows =="
python3 tests/smoke_test.py || status=1
echo "== Scanner =="
python3 tests/scan_test.py || status=1
echo "== Header and backup =="
python3 tests/backup_test.py || status=1
echo "== Alerts service =="
python3 tests/alerts_test.py || status=1
echo "== Alerts in the app =="
python3 tests/alerts_app_test.py || status=1
[ $status -eq 0 ] && echo "All tests passed." || echo "Some tests FAILED."
exit $status
