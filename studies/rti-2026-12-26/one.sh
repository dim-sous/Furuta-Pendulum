"$ROOT/.venv/bin/python" -W ignore "$S/rti/run.py" "$ROOT" $1 $2 $3 "$Q/perf_$1_$2_$3.pkl" 2>&1 | grep -v '^\[' | tail -2 | cut -c1-330
