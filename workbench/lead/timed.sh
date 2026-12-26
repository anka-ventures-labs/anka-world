S=${BENCH}; L=${BENCH}/work/lead; O=$2; mkdir -p $O; : > $O/times; export TIMES=$O/times PATH=${BENCH}/work/lead/shim:${BENCH}/work/lead/ve/bin:$PATH GODOT=${BENCH}/work/lead/shim/godot
R=$1; cd $R; sed 's/PATH=[^ ]* GODOT=[^;]*/GODOT=$GODOT/; s/anka_x/&/' ${BENCH}/work/lead/suite.sh > $O/suite.sh; sh $O/suite.sh $R $O
