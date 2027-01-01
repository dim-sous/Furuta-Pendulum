IFS='|' read name root args <<< "$1"
OMP_NUM_THREADS=1 "/home/dsous/code/learning/toys/Furuta Pendulum/.venv/bin/python" -W ignore one.py "$root" "out/$name.pkl" $args > "out/$name.log" 2>&1 || echo "FAILED $name: $(tail -1 out/$name.log | cut -c1-200)"
