#!/bin/bash
# All checks of the revision after 5.2, side by side (about 35 s).   tools/rev53/check.sh
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
W=build/rev53; mkdir -p $W; st=0
run() { name=$1; shift; "$@" > $W/check_$name.txt 2>&1; echo $? > $W/check_$name.rc; }
drc() {
    D=.drc53c; rm -rf $D; mkdir $D
    cp kicad_5_3/*.kicad_sch kicad_5_3/*-lib-table kicad_5_3/tube_psu_5_3.kicad_{pcb,dru,pro} $D/
    sed -i 's/"creepage": "error"/"creepage": "ignore"/' $D/tube_psu_5_3.kicad_pro
    tools/p2k/bin/kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --format json -o $W/check_drc.json $D/tube_psu_5_3.kicad_pcb > /dev/null; rm -rf $D
    python3 tools/rev53/drc_summary.py $W/check_drc.json --strict
}
run footprints python3 tools/rev53/gen_footprints.py --check &
run sheets python3 tools/rev53/gen_schematic.py --check &
run schematic python3 tools/rev53/check_schematic.py &
run classes python3 tools/rev53/setup_project.py --check &
run board python3 tools/rev53/check_board.py &
run isolation python3 tools/rev53/check_isolation.py &
run fit python3 tools/rev53/check_fit.py &
run plate python3 tools/pfc/plate_drawing.py --check &
run drc drc &
run by_script sha256sum --status -c kicad_5_3/tube_psu_5_3.generated &
wait
for n in footprints sheets schematic classes board isolation fit plate drc by_script; do
    [ "$(cat $W/check_$n.rc)" = 0 ] && r=ok || { r=FAILED; st=1; }
    echo "== $n: $r"; cut -c1-300 $W/check_$n.txt
done
[ $st = 0 ] && echo "ALL 5.3 CHECKS PASSED"
exit $st
