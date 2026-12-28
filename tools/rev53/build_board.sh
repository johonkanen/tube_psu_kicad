#!/bin/bash
# kicad_5_3/tube_psu_5_3.kicad_pcb from the 5.2 board: build, fill, DRC with parity.   tools/rev53/build_board.sh [--no-route]
# A board changed by hand is not overwritten: its checksum must match kicad_5_3/tube_psu_5_3.generated.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
W=build/rev53; P=kicad_5_3/tube_psu_5_3.kicad_pcb; G=kicad_5_3/tube_psu_5_3.generated
mkdir -p $W
if [ -f $P ] && ! { [ -f $G ] && sha256sum --status -c $G; }; then echo "$P was changed by hand (or $G is missing): not overwritten"; exit 1; fi
python3 tools/rev53/setup_project.py
rm -f $W/new.kicad_pcb
tools/p2k/bin/kipy tools/rev53/build_board.py $W/new.kicad_pcb "$@" 2>&1 | grep -v "^$" | grep -v "swig\|Debug" || true
[ -s $W/new.kicad_pcb ] || { echo "no board written"; exit 1; }
cp $W/new.kicad_pcb $P
# DRC on a copy beside the project, without the creepage pass (more than 3 GB): distances between domains are checked by check_domains.py
D=.drc53; rm -rf $D; mkdir $D; trap 'rm -rf '$D EXIT
cp kicad_5_3/*.kicad_sch kicad_5_3/*-lib-table kicad_5_3/tube_psu_5_3.kicad_{pcb,dru,pro} $D/
sed -i 's/"creepage": "error"/"creepage": "ignore"/' $D/tube_psu_5_3.kicad_pro
tools/p2k/bin/kicad-cli pcb drc --refill-zones --save-board --schematic-parity --severity-all --format json -o $W/drc.json $D/tube_psu_5_3.kicad_pcb > /dev/null
cp $D/tube_psu_5_3.kicad_pcb $P
sha256sum $P > $G
python3 tools/rev53/drc_summary.py $W/drc.json
