"$ROOT/.venv/bin/python" -W ignore same.py old $1 > o$1.txt 2>&1 || tail -3 o$1.txt; "$ROOT/.venv/bin/python" -W ignore same.py new $1 2>&1 | grep -v '^\[' | tail -4 | cut -c1-330
