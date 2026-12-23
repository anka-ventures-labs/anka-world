# Random rooms, rays and furniture for measuring. Arguments: seeds
R=$(cd "$(dirname "$0")/../.." && pwd); T=$(mktemp -d); trap "rm -rf $T" EXIT; cp -R $R/{addons,tools,tests,project.godot} $T/; cd $T
sed -i '' 's/random.Random(7)/random.Random(int(sys.argv[2]))/; s/random.Random(name)/random.Random(name + sys.argv[2])/; s/furniture(12)/furniture(24)/' tests/measuring.py
for s in "$@"; do (mkdir w$s; python tests/measuring.py w$s $s 2>&1 | tail -1; timeout 60 godot --headless --path . --quit-after 600 --script tests/anka_measuring.gd -- $PWD/w$s 2>&1 | grep -E "ERROR|OK" | cut -c1-700 | head -4) & done; wait
