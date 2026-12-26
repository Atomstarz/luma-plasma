#!/bin/sh
set -eu
cd "$(dirname "$0")"
version=$(awk '$1 == "Version:" {print $2}' packaging/control)
mkdir -p dist
export TMPDIR="$PWD/dist"
stage=$(mktemp -d "$PWD/dist/.stage.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
share=$stage/usr/share
app=$share/luma-plasma/luma
docs=$share/doc/luma-plasma
motion=$share/plasma/wallpapers/org.luma.motion
mkdir -p "$stage/DEBIAN" "$app" "$motion" "$docs" dist
install -m 644 packaging/control "$stage/DEBIAN/"
install -Dm755 packaging/luma-plasma "$stage/usr/bin/luma-plasma"
install -Dm644 packaging/luma-plasma.desktop "$share/applications/luma-plasma.desktop"
install -Dm644 luma/luma-plasma.svg "$share/icons/hicolor/scalable/apps/luma-plasma.svg"
install -m644 luma/*.py luma/*.svg luma/*.tsv "$app/"
cp -R wallpaper/. "$motion/"
install -m644 README.md docs/ru.md "$docs/"
install -m644 LICENSE "$docs/copyright"
chmod 755 "$stage"
find "$stage" -type d -exec chmod 755 {} +
find "$motion" -type f -exec chmod 644 {} +
(cd "$stage" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum >DEBIAN/md5sums)
dpkg-deb --root-owner-group -Zxz --build "$stage" "dist/luma-plasma_${version}_all.deb"
