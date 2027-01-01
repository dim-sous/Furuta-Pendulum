#!/bin/bash
# Repeat copies of saved closed-loop simulations with the code in one folder, and print what RunLab's --refly reports.
#   usage: repeat.sh <folder of the code under test> <folder of the saved simulations> <folder for the copies>
# RunLab repeats each saved simulation from the settings in its own file and compares every series it kept, to one part
# in 10^9. Exit 0: all the same. Exit 3: a difference, which it names. It rewrites a file that matches, so copies are
# repeated, never the originals. The code under test is found through PYTHONPATH; the command is the pendulum's own.
# One process, inside the memory cap of the pendulum's CLAUDE.md.
set -u
code=$(realpath "$1"); saved=$(realpath "$2"); copies=$3
furuta="${FURUTA:-$HOME/code/learning/toys/Furuta Pendulum/.venv/bin/furuta}"
rm -rf "$copies" && mkdir -p "$copies" && cp "$saved"/*.json "$copies"/
cd "$code" && systemd-run --user --scope -q -p MemoryMax=4500M -p MemorySwapMax=0 \
    env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$code" "$furuta" run simulation --refly "$copies"/*.json
echo "exit $?"
