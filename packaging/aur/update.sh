#!/usr/bin/env bash
# Point the PKGBUILD at a release: update.sh VERSION APPIMAGE. The other sources are read from tag vVERSION.
set -euo pipefail

version=$1
appimage=$(realpath "$2")
cd "$(dirname "$0")/../.."

sum() { sha256sum | cut -d' ' -f1; }
sums="  '$(sum <"$appimage")'"
for file in packaging/sonare.desktop packaging/sonare.svg; do
  content=$(git show "v$version:$file" | sum)
  sums+=$'\n'"  '$content'"
done

SUMS=$sums awk -v version="$version" '
  /^pkgver=/ { $0 = "pkgver=" version }
  /^pkgrel=/ { $0 = "pkgrel=1" }
  /^sha256sums=\($/ { print; print ENVIRON["SUMS"]; skip = 1; next }
  skip && /^\)$/ { skip = 0 }
  !skip
' packaging/aur/PKGBUILD >packaging/aur/PKGBUILD.new
mv packaging/aur/PKGBUILD.new packaging/aur/PKGBUILD
