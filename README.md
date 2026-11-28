# AM2R Pi – Hardware-Beta

Dedicated keyboard-only console for Raspberry Pi 2 Model B V1.1 (BCM2836, ARMv7, 1 GB). Not a finished or hardware-verified game distribution.

## Setup
1. Download the ZIP from Releases, extract the .img on Android, flash with EtchDroid (all old SD data erased).
2. On the FAT boot partition, copy your own compatible **AM2R.apk** (ARMv7 GameMaker Android build; the historical community guide used AM2R 1.5.5). No full game assets are distributed here. Current ARM64-only ports do not work.
3. Insert SD, connect HDMI, paired Logitech USB receiver and power. Select Klaus, Anton or Annika with arrows and Enter.
4. Save at normal in-game save stations. F12 opens exit confirmation; Enter returns to player selection, Escape cancels. F2 at the profile menu requests safe shutdown.

The game is copied to the persistent data partition on first launch. Each profile has its own HOME/.config and separate backups (10 distinct versions). Backups of existing saves are not save states. No network required in normal operation. The root filesystem uses a volatile overlay, with persistent ext4 profile storage; abrupt power loss can still damage data.

## Compatibility and acceptance
Historical GMLoader guide: https://www.reddit.com/r/AM2R/comments/pgp2x7/am2r_raspberry_pi_take_4/ (Pi 2 steps, AM2R 1.5.5; modern KMS/X11 is a different stack and needs testing).
Official FAQ: https://am2r-community-developers.github.io/DistributionCenter/faq.html (ARM Linux unsupported; original assets must be supplied).
GMLoader GPLv3 source: https://github.com/JohnnyonFlame/droidports/tree/9e43646b43ca3bf80a50edfc1a212d2c702b617d ; image/install.sh provides build commands. No changes to upstream GMLoader. Source and licenses of OS packages: Raspberry Pi OS / Debian package sources.
Test on the actual Pi: boot, Logitech input, graphics acceleration and FPS, sound via HDMI, F12 focus, isolated actual save paths, backups after saving, unplug and restart, cold boot duration. The APK structural check is not a guarantee of playability. The unit tests use dummy archives, not real game assets.

## Automated X11 integration test
The `integration` Actions job runs a stub GameMaker-like window under Xvfb/Openbox, tests real keyboard events for all three profiles, the global F12 hotkey, cancellation and separate save backups. This does not execute AM2R or verify Raspberry Pi GPU or HDMI hardware.
