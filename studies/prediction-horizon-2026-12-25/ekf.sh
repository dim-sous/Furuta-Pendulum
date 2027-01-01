PY=/home/user/Furuta-Pendulum/.venv/bin/python; export PY
$PY ekf.py N 1.0 0 compile 2>/dev/null
for H in 1.0 0.5; do for a in 0 1 2; do for c in B Afree N; do echo "$c $H $a"; done; done; done | xargs -P4 -I{} bash -c 'timeout 1200 $PY ekf.py {} 2>ekf/err_$(echo {} | tr " " _).txt || echo "NOT FINISHED: {}"'
echo "== all done"
