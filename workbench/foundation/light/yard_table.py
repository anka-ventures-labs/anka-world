"""What yard_lab.gd found beside what tracing says, as shares of open ground: python3 yard_table.py YARD.json OUT.json..."""
import json
import sys

true = {k: v["light"] for k, v in json.load(open(sys.argv[1]))["spots"].items()}
got = {}
for f in sys.argv[2:]: got |= json.load(open(f))
print("%-32s %6s " % ("", "traced") + " ".join("%11s" % k[:11] for k in got))
off = dict.fromkeys(got, 0.0)
for spot, light in true.items():
    if spot == "open ground": continue
    row = [got[k][spot] / got[k]["open ground"] for k in got]
    for k, v in zip(got, row): off[k] += abs(v - light)
    print("%-32s %6.2f " % (spot, light) + " ".join("%11.2f" % v for v in row))
print("%-39s " % "mean difference" + " ".join("%11.3f" % (off[k] / (len(true) - 1)) for k in got))
