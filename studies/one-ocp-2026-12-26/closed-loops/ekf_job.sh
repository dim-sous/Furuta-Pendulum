IFS='|' read root solver case rep out <<< "$1"
OMP_NUM_THREADS=1 "/home/dsous/code/learning/toys/Furuta Pendulum/.venv/bin/python" -W ignore /tmp/claude-1000/s/732038436774/scratchpad/rti/run.py "$root" $solver $case $rep "$out" 2>&1 | grep -v '^\[' | tail -1 | sed "s|^|$(basename "$out" .pkl) |" | cut -c1-260
