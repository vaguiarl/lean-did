#!/usr/bin/env bash
# Run the timing experiment in a temporary directory, keeping the stored results intact.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -r "$work"' EXIT
if [ "$#" = 1 ]; then
  cp "$1" "$work/mpdta.rda"
elif [ "$#" = 0 ]; then
  curl --fail --location --retry 2 -sS \
    'https://raw.githubusercontent.com/bcallaway11/did/9ead26b9d37c7f2bc202bebc4f5e8220ab7e8c13/data/mpdta.rda' \
    -o "$work/mpdta.rda"
else
  echo 'Usage: bash run-closed.sh [local-mpdta.rda]' >&2
  exit 2
fi
cd "$work"
echo '0be3bc5eaaedaa50e047deaf45ad0e193e7210df1644103c63a6c1baa75965d4  mpdta.rda' | shasum -a 256 -c -
Rscript --vanilla "$here/extract.R"
echo '66a94fdefc40b019598cd6cbded51ea061c1f136b4dbe3ef059d7dc7cdf5a04c  panel.csv' | shasum -a 256 -c -
rustc -V
rustc --edition 2021 -O --test "$here/accelerated.rs" -o accelerated_tests
./accelerated_tests
rustc --edition 2021 -O "$here/accelerated.rs" -o accelerated
./accelerated panel.csv 80 15
./accelerated --scale
julia --startup-file=no "$here/check_exact.jl" panel.csv "$here/results.csv"
