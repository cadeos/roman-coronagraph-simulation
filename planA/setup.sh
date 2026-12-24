#!/bin/sh
# Plan A environment, pinned. Usage: sh planA/setup.sh WORKDIR   (needs uv, git, unzip, curl; about 1 GB)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd); W=$1; mkdir -p "$W/dl"; cd "$W"
get() { # name sha256 url
  [ -f "dl/$1.zip" ] || curl -sSfL --retry 3 --max-time 1500 "$3" -o "dl/$1.zip"
  echo "$2  dl/$1.zip" | shasum -a 256 -c -
  mkdir -p "src/$1"; unzip -q -o "dl/$1.zip" -d "src/$1"; }
clone() { # name url commit
  [ -d "src/$1" ] || { git init -q "src/$1"; git -C "src/$1" fetch -q --depth 1 "$2" "$3"; GIT_LFS_SKIP_SMUDGE=1 git -C "src/$1" checkout -q FETCH_HEAD; }; }
mkdir -p src
get proper 07a0da4285fa5a36863ad7a86e373d1daca8b27c9845c0c5fd59724a99abaecb https://sourceforge.net/projects/proper-library/files/proper_v3.3.7_python.zip/download
get cgisim 1a1f61ee2fc080ad8ae9c3f9ce4ddee576bb197245974de4a9e6b0b5f033ea58 https://sourceforge.net/projects/cgisim/files/cgisim_v4.1.zip/download
get preflight 59d94a371fec552fd203d08e92a0036f2ab677d562e3da6686078ba0f12a6555 https://sourceforge.net/projects/cgisim/files/roman_preflight_proper_public_v3.0_python.zip/download
clone corgisim https://github.com/roman-corgi/corgisim 5e1b819bb4f031f350453a590422b449859f37c2
clone cgi-eetc https://github.com/nasa-jpl/cgi-eetc 20e73abb0ce0f90b49e4eb15e97a7eb8fcea5ae2
uv venv -q --allow-existing --python 3.12 env
P="--python env/bin/python"
uv pip install -q $P -r "$HERE/requirements.lock"
for d in $(find src/proper src/cgisim src/preflight src/cgi-eetc -maxdepth 3 -name setup.py | grep -v __MACOSX | grep proper_v) $(find src/preflight src/cgi-eetc -maxdepth 3 -name setup.py | grep -v __MACOSX) $(find src/cgisim -maxdepth 3 -name setup.py | grep -v __MACOSX); do
  uv pip install -q $P --no-build-isolation "$(dirname "$d")"; done
uv pip install -q $P --no-build-isolation -e src/corgisim
env/bin/python -W ignore -c "import corgisim, corgidrp, cgisim, roman_preflight_proper; print('Plan A environment ready, corgidrp', corgidrp.__version__)"
