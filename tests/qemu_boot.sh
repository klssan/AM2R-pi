#!/bin/bash
# Test-only alterations to a disposable copy of the release image.
# No AM2R APK, real GPU, HDMI or Logitech dongle is exercised.
set -euo pipefail
IMG=$(realpath "$1")
LOGS=$(realpath -m "$2")
mkdir -p "$LOGS"
WORK=$(mktemp -d)
LOOP=''; PID=''
cleanup(){
  if [[ -n $PID ]]; then kill -KILL "$PID" 2>/dev/null || true; wait "$PID" 2>/dev/null || true; fi
  for p in boot root; do if mountpoint -q "$WORK/$p"; then umount "$WORK/$p"; fi; done
  if [[ -n $LOOP ]]; then losetup -d "$LOOP"; fi
  if ! mountpoint -q "$WORK/root" && ! mountpoint -q "$WORK/boot"; then rm -rf "$WORK"; fi
}
trap cleanup EXIT
mkdir "$WORK/root" "$WORK/boot"
# QEMU's SD controller expects a power-of-two capacity.
n=$(stat -c %s "$IMG"); size=1
while ((size<n)); do size=$((size*2)); done
truncate -s "$size" "$IMG"
LOOP=$(losetup --find --show --partscan "$IMG")
udevadm settle || true
for i in $(seq 1 50); do [[ -b ${LOOP}p3 ]] && break; sleep .1; done
[[ -b ${LOOP}p3 ]]
mount "${LOOP}p1" "$WORK/boot"
mount "${LOOP}p2" "$WORK/root"
{
  sfdisk --dump "$IMG"
  blkid "${LOOP}p1" "${LOOP}p2" "${LOOP}p3"
  cat "$WORK/root/etc/fstab" "$WORK/boot/cmdline.txt"
  df -h "$WORK/boot"
} | tee "$LOGS/image-layout.log"
cp "$WORK/boot/kernel7.img" "$WORK/kernel"
bash "$(dirname "$0")/make_hdmi_patch.sh" "$WORK/boot/am-initramfs" "$LOGS/../patch"
cp "$LOGS/../patch/am-initramfs" "$WORK/boot/am-initramfs"
cp "$WORK/boot/am-initramfs" "$WORK/initrd"
cp "$WORK/boot/bcm2709-rpi-2-b.dtb" "$WORK/pi2.dtb"
# Preserve real root PARTUUID and custom initramfs boot mode.
cmd=$(cat "$WORK/boot/cmdline.txt")
cmd=$(echo "$cmd" | sed -E 's/(^| )console=[^ ]+//g; s/(^| )quiet( |$)/ /g')
cmd="$cmd console=ttyAMA0,115200 loglevel=7 systemd.show_status=1 systemd.mask=serial-getty@ttyAMA0.service systemd.log_target=console"
# Report actual device enumeration independently of local-fs.target.
cat > "$WORK/root/etc/systemd/system/am2r-ci-diagnose.service" <<'EOF'
[Unit]
Description=Disposable CI device diagnostics
DefaultDependencies=no
After=systemd-udev-trigger.service
Wants=systemd-udev-trigger.service
Before=local-fs.target
[Service]
Type=oneshot
TimeoutStartSec=25
ExecStart=/usr/local/sbin/am2r-ci-diagnose
StandardOutput=console
StandardError=console
EOF
cat > "$WORK/root/usr/local/sbin/am2r-ci-diagnose" <<'EOF'
#!/bin/bash
set -x
echo AM2R_CI_DEVICE_DIAGNOSTICS
cat /proc/cmdline /proc/partitions
findmnt
ls -l /dev/mmc* /dev/ttyAMA* /dev/disk/by-partuuid/ /sys/class/block/ || true
blkid || true
udevadm settle --timeout=10 || true
ls -l /dev/disk/by-partuuid/ || true
udevadm info --query=all --name=/dev/mmcblk0p1 || true
dmesg | grep -Ei 'mmc|sdhci|sdhost|overlay|uart|udev' | tail -100 || true
echo AM2R_CI_DEVICE_DIAGNOSTICS_END
EOF
chmod 755 "$WORK/root/usr/local/sbin/am2r-ci-diagnose"
mkdir -p "$WORK/root/etc/systemd/system/sysinit.target.wants"
ln -sf ../am2r-ci-diagnose.service "$WORK/root/etc/systemd/system/sysinit.target.wants/am2r-ci-diagnose.service"
# Probe runs only after the actual persistent data mount service.
cat > "$WORK/root/etc/systemd/system/am2r-qemu-probe.service" <<'EOF'
[Unit]
Description=Disposable CI probe
Requires=am2r-data.service
After=am2r-data.service
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/am2r-qemu-probe
[Install]
WantedBy=multi-user.target
EOF
cat > "$WORK/root/usr/local/sbin/am2r-qemu-probe" <<'EOF'
#!/bin/bash
set -euo pipefail
[[ $(findmnt -n -o FSTYPE /) == overlay ]]
mountpoint -q /srv/am2r
[[ $(findmnt -n -o FSTYPE /srv/am2r) == ext4 ]]
[[ $(uname -m) == armv7l ]]
test -x /usr/local/bin/gmloader
ldd /usr/local/bin/gmloader > /dev/console 2>&1
! ldd /usr/local/bin/gmloader | grep -q "not found"
test -f /opt/am2r-pi/app/menu.py
# Confirm both patched scripts are active in the actual volatile root.
grep -q "Preserve the mode selected by KMS" /usr/local/bin/am2r-session
! grep -q "xrandr -s" /usr/local/bin/am2r-session
grep -q "graphics-start.log" /home/player/.bash_profile
[[ -x /usr/local/bin/am2r-session ]]
[[ $(stat -c %U /home/player/.bash_profile) == player ]]
echo AM2R_HDMI_PATCH_OK > /dev/console
p=/srv/am2r/profiles/ci-probe
if [[ -f $p ]]; then
    [[ $(cat "$p") == persistence-test ]]
    echo AM2R_QEMU_PERSISTENCE_OK > /dev/console
else
    printf 'persistence-test\n' > "$p"
    sync
    echo AM2R_QEMU_FIRST_BOOT_OK > /dev/console
fi
EOF
chmod 755 "$WORK/root/usr/local/sbin/am2r-qemu-probe"
ln -sf ../am2r-qemu-probe.service "$WORK/root/etc/systemd/system/multi-user.target.wants/am2r-qemu-probe.service"
# Skip graphical login in this limited hardware emulation test.
# The separate Xvfb integration test covers the actual launcher UI.
rm -f "$WORK/root/etc/systemd/system/getty.target.wants/getty@tty1.service"
sync
umount "$WORK/root"; umount "$WORK/boot"; losetup -d "$LOOP"; LOOP=''
boot(){
  local log=$1 marker=$2
  qemu-system-arm -M raspi2b -m 1G -kernel "$WORK/kernel" -initrd "$WORK/initrd" -dtb "$WORK/pi2.dtb" -append "$cmd" -drive "file=$IMG,format=raw,if=sd" -display none -monitor none -serial stdio -no-reboot > "$log" 2>&1 &
  PID=$!
  for _ in $(seq 1 300); do
    if grep -q "$marker" "$log"; then
      kill -KILL "$PID" 2>/dev/null || true; wait "$PID" 2>/dev/null || true; PID=''
      sync
      return 0
    fi
    if ! kill -0 "$PID" 2>/dev/null; then break; fi
    sleep 1
  done
  grep -A 120 AM2R_CI_DEVICE_DIAGNOSTICS "$log" >&2 || true
  tail -100 "$log" >&2
  return 1
}
boot "$LOGS/first.log" AM2R_QEMU_FIRST_BOOT_OK
boot "$LOGS/restart.log" AM2R_QEMU_PERSISTENCE_OK
echo 'PASS: ARMv7 boot, HDMI patch active, overlay, data service, synced persistence after virtual power loss'
