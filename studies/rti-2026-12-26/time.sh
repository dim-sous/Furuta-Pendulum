for k in 0 1 2 3 4; do for c in tap step; do for s in IPOPT RTI; do
d=""; [ $c = step ] && d="duration=7.0"
"$ROOT/.venv/bin/python" -W ignore "$S/rti/run.py" "$ROOT" $s $c 0 "$Q/time_${s}_${c}_$k.pkl" $d 2>&1 | grep -v '^\[' | tail -1 | cut -c1-200
done; done; done
