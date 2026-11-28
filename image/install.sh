#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -o Acquire::Retries=3
apt-get install -y --no-install-recommends python3 python3-tk xserver-xorg xserver-xorg-video-modesetting xserver-xorg-input-libinput xinit xauth openbox x11-xserver-utils dbus-x11 alsa-utils libgl1-mesa-dri libegl1 libgles2 libopenal1 libsdl2-2.0-0 cloud-guest-utils e2fsprogs initramfs-tools ca-certificates git cmake make gcc g++ pkg-config libopenal-dev libfreetype6-dev zlib1g-dev libbz2-dev libpng-dev libzip-dev libsdl2-dev libsdl2-image-dev libgles2-mesa-dev
id player >/dev/null 2>&1 || useradd -m -s /bin/bash player
usermod -aG audio,video,input,render player
passwd -l player
install -d /srv/am2r /etc/systemd/system/getty@tty1.service.d /etc/systemd/journald.conf.d /home/player/.config/openbox
install -m 0644 /opt/am2r-pi/system/am2r-data.service /etc/systemd/system/
install -m 0755 /opt/am2r-pi/system/am2r-data /usr/local/sbin/
install -m 0644 /opt/am2r-pi/system/openbox.xml /home/player/.config/openbox/rc.xml
install -m 0755 /opt/am2r-pi/system/xsession /usr/local/bin/am2r-session
printf '%s\n' 'if [ "$(tty)" = /dev/tty1 ]; then exec startx /usr/local/bin/am2r-session -- :0 vt1 -nolisten tcp; fi' > /home/player/.bash_profile
chown -R player:player /home/player
cat > /etc/systemd/system/getty@tty1.service.d/am2r.conf <<'EOF'
[Unit]
Requires=am2r-data.service
After=am2r-data.service
[Service]
ExecStart=
ExecStart=-/sbin/agetty --autologin player --noclear %I $TERM
RestartSec=2
EOF
cat > /etc/systemd/journald.conf.d/am2r.conf <<'EOF'
[Journal]
Storage=volatile
RuntimeMaxUse=16M
EOF
printf 'am2r-pi\n' > /etc/hostname
sed -i '/^127\.0\.1\.1[[:space:]]/d' /etc/hosts
printf '127.0.1.1 am2r-pi\n' >> /etc/hosts
for unit in userconfig.service ssh.service ssh.socket apt-daily.timer apt-daily-upgrade.timer man-db.timer dphys-swapfile.service rpi-zram-swap.service NetworkManager-wait-online.service systemd-networkd-wait-online.service hciuart.service bluetooth.service; do
 systemctl disable "$unit" 2>/dev/null || true
 systemctl mask "$unit" 2>/dev/null || true
done
if id pi >/dev/null 2>&1; then passwd -l pi; fi
systemctl enable am2r-data.service getty@tty1.service
git clone --recursive https://github.com/JohnnyonFlame/droidports.git /tmp/droidports
cd /tmp/droidports
git checkout 9e43646b43ca3bf80a50edfc1a212d2c702b617d
git submodule update --init --recursive
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DPLATFORM=linux -DPORT=gmloader
cmake --build build -j2
install -m 0755 build/gmloader /usr/local/bin/gmloader
install -d /usr/share/doc/gmloader
cp LICENSE.md /usr/share/doc/gmloader/
git rev-parse HEAD > /usr/share/doc/gmloader/source-commit
cd /
rm -rf /tmp/droidports
install -m 0644 /opt/am2r-pi/image/amroot /etc/initramfs-tools/scripts/amroot
for mod in overlay ext4; do grep -qx "$mod" /etc/initramfs-tools/modules || echo "$mod" >> /etc/initramfs-tools/modules; done
k=$(find /lib/modules -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | grep -E '(-rpi-v7|v7\+)$' | sort -V | tail -1)
[[ -n "$k" && -f /boot/firmware/kernel7.img ]]
mkinitramfs -o /boot/firmware/am-initramfs "$k"
lsinitramfs /boot/firmware/am-initramfs | grep -E '(^|/)scripts/amroot$' >/dev/null
truncate -s 0 /etc/machine-id
rm -f /etc/ssh/ssh_host_* /boot/firmware/userconf /boot/firmware/userconf.txt /boot/firmware/ssh /boot/firmware/ssh.txt
apt-get clean
rm -rf /var/lib/apt/lists/*
python3 -m compileall -q /opt/am2r-pi/app
