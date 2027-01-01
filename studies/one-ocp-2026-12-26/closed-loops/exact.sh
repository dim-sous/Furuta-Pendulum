OMP_NUM_THREADS=1 "/home/dsous/code/learning/toys/Furuta Pendulum/.venv/bin/python" -W ignore exact.py out/exact_$1.pkl ${@:2} 2>&1 | grep -v '^\[' | tail -3 | cut -c1-700
