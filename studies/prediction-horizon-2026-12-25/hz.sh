PY=/home/user/Furuta-Pendulum/.venv/bin/python
# compile side by side, each in a temporary folder of its own (the code's lock would serialise them), then share the libraries
comp(){ d=$(mktemp -d); TMPDIR=$d $PY hz.py $1 $2 0 compile 2>/dev/null; cp -n $d/furuta_nmpc/*.so /tmp/furuta_nmpc/; rm -rf $d; }
export -f comp; export PY
printf '%s\n' "Afree 0.5" "N 1.0" "A 1.0" "Afree 1.0" "N 1.5" "A 1.5" "Afree 1.5" | xargs -P4 -I{} bash -c 'comp {}'
echo "== compiled"; for H in 0.5 1.0 1.5; do for a in 0 1 2; do for c in N B A Afree; do echo "$c $H $a"; done; done; done | xargs -P4 -I{} bash -c 'timeout 1200 $PY hz.py {} 2>/dev/null || echo "NOT FINISHED: {}"'
echo "== all done"
