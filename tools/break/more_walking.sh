# More random worlds than the suite has: hunt.sh FIRST_SEED COUNT
T=$(mktemp -d); R=$(cd "$(dirname "$0")/../.." && pwd); mkdir -p $T/addons/anka_world $T/tools $T/tests $T/w
cp -R $R/addons/anka_world/walking $T/addons/anka_world/; cp -R $R/tools/walking $T/tools/; cp $R/tests/walking.py $R/tests/anka_walking.gd $T/tests/; echo 'config_version=5' > $T/project.godot
cd $T; sed -i '' "s/found, seed = \[\], 0/found, seed = [], $1/; s/worlds(60)/worlds($2)/" tests/walking.py
python tests/walking.py w | tail -1 | cut -c1-20; godot --headless --path . --quit-after 600 --script tests/anka_walking.gd -- $T/w 2>&1 | grep "ERROR\|worlds\|OK" | cut -c1-220 | head -12; rm -rf $T
