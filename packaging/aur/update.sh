#!/usr/bin/env bash
# Point the PKGBUILD at a release: update.sh VERSION APPIMAGE. The other sources are read from tag vVERSION.
set -euo pipefail

version=$1
appimage=$(realpath "$2")
cd "$(dirname "$0")/../.."

sum() { sha256sum | cut -d' ' -f1; }
file_in_tag() {  # current path, path before the assets move
  if git cat-file -e "v$version:$1" 2>/dev/null; then
    printf '%s' "$1"
  else
    printf '%s' "$2"
  fi
}
desktop=$(file_in_tag assets/desktop/sonare.desktop packaging/sonare.desktop)
svg=$(file_in_tag assets/icons/sonare.svg packaging/sonare.svg)
sums="  '$(sum <"$appimage")'"
for file in "$desktop" "$svg"; do
  content=$(git show "v$version:$file" | sum)
  sums+=$'\n'"  '$content'"
done

DESKTOP=$desktop SVG=$svg SUMS=$sums awk -v version="$version" '
  /^pkgver=/ { $0 = "pkgver=" version }
  /^pkgrel=/ { $0 = "pkgrel=1" }
  /^  "sonare-\$\{pkgver\}\.desktop::/ {
    $0 = "  \"sonare-${pkgver}.desktop::${_raw}/" ENVIRON["DESKTOP"] "\""
  }
  /^  "sonare-\$\{pkgver\}\.svg::/ {
    $0 = "  \"sonare-${pkgver}.svg::${_raw}/" ENVIRON["SVG"] "\""
  }
  /^sha256sums=\($/ { print; print ENVIRON["SUMS"]; skip = 1; next }
  skip && /^\)$/ { skip = 0 }
  !skip
' packaging/aur/PKGBUILD >packaging/aur/PKGBUILD.new
mv packaging/aur/PKGBUILD.new packaging/aur/PKGBUILD
