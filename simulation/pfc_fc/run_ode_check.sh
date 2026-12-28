#!/bin/sh
# usage: run_ode_check.sh [hVHDL_ode directory]; builds in a temporary directory, writes nothing to the repositories
O=${1:-$HOME/dev/hVHDL_ode}; H=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); cd "$W" || exit 1
M=$O/testbenches/converter/multilevel
nvc --std=2019 --work=ode -a "$O"/ode_solvers/real_vector_pkg.vhd "$O"/ode_solvers/linalg_pkg.vhd "$O"/ode_solvers/ode_pkg.vhd $M/fc_modulator_common_pkg.vhd $M/fc_4level_modulator_pkg.vhd $M/fc_4level_modulator.vhd || exit 1
nvc --std=2019 -L . -a "$H"/fc_4level_pfc_check_tb.vhd || exit 1
for c in "500 330" "500 220" "500 150" "300 330" "300 220"; do set -- $c
  nvc --std=2019 -L . -e -gg_fsw_khz=$1 -gg_cfc_nf=$2 fc_4level_pfc_check_tb -r 2>&1 | grep -E "RESULT|rror" | sed 's/.*RESULT/RESULT/'
done
