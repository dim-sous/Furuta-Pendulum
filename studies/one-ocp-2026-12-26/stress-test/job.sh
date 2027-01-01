cd /tmp/claude-1000/s/732038436774/scratchpad/stress2
OMP_NUM_THREADS=1 "/home/dsous/code/learning/toys/Furuta Pendulum/.venv/bin/python" -W ignore run.py $1 2>&1 | grep -v '^\[' | tail -1 | cut -c1-400
