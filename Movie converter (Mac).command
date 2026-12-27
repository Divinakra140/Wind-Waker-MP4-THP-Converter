#!/bin/bash
cd "$(dirname "$0")"
clear
echo "Wind Waker MP4-THP Converter"
echo
PY=""
for p in python3 /usr/local/bin/python3 /opt/homebrew/bin/python3; do
  "$p" -c "import sys; sys.exit(sys.version_info < (3, 9))" >/dev/null 2>&1 && PY="$p" && break
done
if [ -z "$PY" ]; then
  echo "This tool needs Python. You can get it for free at python.org, then start this again."
else
  "$PY" "program files/mp4_to_thp.py" "$@"
fi
echo
read -n 1 -s -r -p "Press any key to close."
echo
