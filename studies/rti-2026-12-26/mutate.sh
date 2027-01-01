i=$1; old=$2; new=$3; D=$M/$i; mkdir -p $D/tests; cp *.py $D/; cp tests/test_nmpc.py $D/tests/; cp pyproject.toml $D/
python3 - "$D/control.py" "$old" "$new" <<'P'
import sys; p,a,b=sys.argv[1:]; s=open(p).read(); assert s.count(a)==1,(s.count(a),a); open(p,"w").write(s.replace(a,b))
P
r=$(cd $D && OMP_NUM_THREADS=1 PYTHONPATH=$D "$ROOT/.venv/bin/python" -m pytest -q -p no:cacheprovider tests/test_nmpc.py 2>&1 | tail -1); echo "$old -> $new: $r"
