PY=/home/user/Furuta-Pendulum/.venv/bin/python; export PY PYTHONDONTWRITEBYTECODE=1
comp(){ d=$(mktemp -d); TMPDIR=$d $PY tap.py $1 0 0 compile 2>/dev/null; cp $d/furuta_nmpc/*.so /tmp/furuta_nmpc/; rm -rf $d; }
comp 0.5 & comp 1.0 & wait
for s in 40 20 60 5; do for a in 0 1 2; do for H in 1.0 0.5; do echo "$H $s $a"; done; done; done | xargs -P4 -I{} bash -c 'timeout 1500 $PY tap.py {} 2>"tap/err_$(echo {} | tr " " _).txt" || echo "NOT FINISHED: {}"'
echo "== all done"
