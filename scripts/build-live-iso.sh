#!/usr/bin/env bash
set -Eeuo pipefail

# Prepare or build a DeblissOS Live/USB Installer ISO with KDE Plasma and Cinnamon.
repo_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
work_dir=${DEBLISSOS_LIVE_WORKDIR:-"$repo_root/dist/live-build"}
mode="prepare"

for arg in "$@"; do
  case $arg in
    --prepare) mode="prepare" ;;
    --build) mode="build" ;;
    --workdir=*) work_dir="${arg#*=}" ;;
    *) echo "Usage: $0 [--prepare|--build] [--workdir=/path]" >&2; exit 2 ;;
  esac
done

src="$repo_root/config/live-iso"
cfg="$work_dir/config"
root="$cfg/includes.chroot_after_packages"
key=deblissos-archive-keyring.gpg
deb=deblissos-tools_0.1.1_all.deb
(cd "$repo_root" && printf '%s  %s\n' \
  7f99873991dc1da3752fb3c3c2c97a8a31fc48584baacaa0293ced376a3a0714 "config/apt/$key" \
  c3f0a5ba135695223c8c4ddc85fa5a0f7f4593f48febdfe6ef047651d993f235 "dist/$deb" | sha256sum -c -)
install -Dm644 "$src/packages.list.chroot" "$cfg/package-lists/deblissos.list.chroot"
install -Dm644 "$src/efi.list.binary" "$cfg/package-lists/efi.list.binary"
install -Dm644 "$src/grub.list.binary" "$cfg/package-lists/grub.list.binary"
install -Dm644 "$repo_root/dist/$deb" "$cfg/packages.chroot/$deb"
install -Dm644 "$repo_root/config/apt/$key" "$root/usr/share/keyrings/$key"
install -Dm644 "$src/deblissos.sources" "$root/etc/apt/sources.list.d/deblissos.sources"
install -Dm644 "$src/calamares/settings.conf" "$root/etc/calamares/settings.conf"
brand="$root/etc/calamares/branding/deblissos"
install -Dm644 "$repo_root/branding/deblissos-logo.png" "$brand/logo.png"
for asset in branding.desc welcome.png show.qml stylesheet.qss; do
  install -Dm644 "$src/calamares/deblissos/$asset" "$brand/$asset"
done
install -Dm644 "$src/calamares/installer.desktop" "$root/usr/share/applications/calamares-install-debian.desktop"
for module in packagechooser contextualprocess; do
  install -Dm644 "$src/calamares/$module.conf" "$root/etc/calamares/modules/$module.conf"
done
install -Dm755 "$repo_root/scripts/apply-desktop-choice.sh" "$root/usr/local/sbin/deblissos-apply-desktop-choice"
install -Dm755 "$src/live-session" "$root/usr/lib/live/config/0099-deblissos"
install -Dm644 "$src/installer.desktop" "$root/etc/xdg/autostart/deblissos-install.desktop"
install -Dm755 "$src/launch-installer" "$root/usr/local/bin/deblissos-install"
for stage in chroot binary; do
  install -Dm755 "$src/9900-deblissos.hook.$stage" "$cfg/hooks/live/9900-deblissos.hook.$stage"
done
if [[ $mode == prepare ]]; then
  echo "Prepared DeblissOS Live-ISO workspace at: $work_dir"
  exit 0
fi
[[ $EUID == 0 ]] || { echo 'Build in a disposable Debian 13 VM as root.' >&2; exit 1; }
# live-build copies includes with ownership preserved, including parent directories.
chown -R 0:0 -- "$root"
cd "$work_dir"
lb config --distribution trixie \
  --archive-areas "main contrib non-free non-free-firmware" \
  --debian-installer none \
  --apt-recommends false \
  --binary-images iso-hybrid \
  --bootloaders "syslinux,grub-efi" \
  --bootappend-live "boot=live components quiet username=student hostname=deblissos-live" \
  --firmware-chroot false \
  --firmware-binary false \
  --iso-volume DEBLISSOS \
  --chroot-squashfs-compression-type zstd \
  --chroot-squashfs-compression-level 12 \
  --memtest none
lb build
