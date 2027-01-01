#!/usr/bin/env bash
# Build the CPU film renderer with Python headers, Embree 4, GLM and pybind11.
set -euo pipefail
cd "$(dirname "$0")"
hdr=()
if [ -n "${HDRINC:-}" ]; then hdr=(-I"$HDRINC"); fi
# Preserve spaces in paths (including a venv inside the unpacked project).
inc=("-I$(python -c 'import sysconfig; print(sysconfig.get_path("include"))')"
     "-I$(python -c 'import pybind11; print(pybind11.get_include())')")
lib="shutter$(python -c 'import sysconfig; print(sysconfig.get_config_var("EXT_SUFFIX"))')"
# Keep any loaded copy in memory during a rebuild.
target="$(mktemp ./build-XXXXXX.so)"
trap 'rm -f "$target"' EXIT
g++ -O3 -fopenmp -fno-math-errno -ffast-math -fvisibility=hidden -fPIC -shared \
   -march=native -std=c++20 "${hdr[@]}" "${inc[@]}" material.cpp -l:libembree4.so.4 \
   -o "$target"
chmod 755 "$target"
mv -f "$target" "$lib"
