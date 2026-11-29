#!/bin/bash
# Use only the original beta 2 initramfs, preserving its kernel modules.
set -euo pipefail
base=$(realpath "$1")
out=$(realpath -m "$2")
src=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/scripts" "$tmp/am2r-hdmi"
install -m 0644 "$src/tests/hdmi-patch/amroot" "$tmp/scripts/amroot"
install -m 0755 "$src/tests/hdmi-patch/xsession" "$tmp/am2r-hdmi/xsession"
install -m 0644 "$src/tests/hdmi-patch/bash_profile" "$tmp/am2r-hdmi/bash_profile"
cp "$base" "$out/am-initramfs"
# The kernel accepts a sequence of compressed/uncompressed cpio archives.
# Align the additional newc archive to a four-byte boundary.
n=$(stat -c %s "$out/am-initramfs")
truncate -s "$(( (n+3)/4*4 ))" "$out/am-initramfs"
(cd "$tmp" && printf '%s\n' scripts/amroot am2r-hdmi am2r-hdmi/xsession am2r-hdmi/bash_profile | cpio -o -H newc --quiet) >> "$out/am-initramfs"
(cd "$out" && sha256sum am-initramfs > SHA256SUMS-HDMI && zip -q AM2R-beta2-HDMI-initramfs.zip am-initramfs SHA256SUMS-HDMI)
