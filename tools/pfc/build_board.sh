#!/bin/bash
# Places and routes the plug-in board: schematic -> kicad_pfc/pfc_plugin.kicad_pcb, filled and checked.
#     tools/pfc/build_board.sh [WORKDIR]
# A board that was changed by hand is not overwritten: its checksum must match kicad_pfc/pfc_plugin.generated.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
W=${1:-build/pfc}; P=kicad_pfc/pfc_plugin.kicad_pcb; G=kicad_pfc/pfc_plugin.generated
mkdir -p "$W"
if [ -f $P ] && ! { [ -f $G ] && sha256sum --status -c $G; }; then echo "$P was changed by hand (or $G is missing): not overwritten"; exit 1; fi
tools/p2k/bin/kipy tools/pfc/place_board.py --out "$W/placed.kicad_pcb" --png "$W/placement.png"
tools/p2k/bin/kipy tools/pfc/route_power.py "$W/placed.kicad_pcb" "$W/routed.kicad_pcb" 2>&1 | grep -v "^$"
cp "$W/routed.kicad_pcb" $P
tools/p2k/bin/kicad-cli pcb drc --refill-zones --save-board --schematic-parity --severity-all --format json -o "$W/drc.json" $P > /dev/null
sha256sum $P > $G
python3 -B tools/pfc/drc_summary.py "$W/drc.json"
st=0; p=()
for c in layers necks coupling; do tools/p2k/bin/kipy tools/pfc/$c.py > "$W/$c.txt" 2>&1 & p[${#p[@]}]=$!; done
for k in "${p[@]}"; do wait "$k" || st=1; done
cat "$W"/{layers,necks,coupling}.txt
exit $st
