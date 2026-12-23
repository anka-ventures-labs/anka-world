#!/bin/sh
# One step, or a chain of them, on one captured person: run.sh KEY step [step ...]
# With no step: everything from the labelled scan to the rest pose.
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=${ATUM_HUMANS:-$HOME/.local/share/atum-world/humans}
key=$1; shift
for step in ${@:-hands wrap relabel cloth skin face limbs eyes hair cards rest}; do
  echo "== $step"
  "$root/work/m/bin/python" -W ignore "$here/$step.py" "$key"
done
