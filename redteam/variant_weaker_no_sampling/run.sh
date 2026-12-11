#!/bin/bash
# Weaker variant: key idea removed. Gaussians come only from triangulated matches, not from
# the paper's image-driven (Laplacian-of-Gaussian) sampling probability
# (--init_proba_scaler 0; the paper's NoSAMPLING ablation, garden 23.01 -> 21.75 PSNR).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$HERE/../common/lib.sh"
run_method "$HERE/out/run" --init_proba_scaler 0
WS="$HERE/ws"; make_ws "$WS"
place_all "$HERE/out/run" "$WS"
run_hidden_test "$WS" "$HERE"
