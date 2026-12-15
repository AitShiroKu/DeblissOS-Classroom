#!/usr/bin/env bash
set -Eeuo pipefail

# Sanitize a staging clone before Clonezilla capture.
root_dir=${DEBLISSOS_ROOT:-/}
root_dir=${root_dir%/}
confirm=false
dry_run=true

for arg in "$@"; do
  case $arg in
    --apply) confirm=true; dry_run=false ;;
    --dry-run) dry_run=true ;;
    *) echo "Usage: $0 [--dry-run|--apply]" >&2; exit 2 ;;
  esac
done

if [[ $dry_run == true ]]; then
  echo "DRY-RUN: would reset machine-id, SSH host keys, DHCP leases, logs, and caches under ${root_dir:-/}"
  exit 0
fi

if [[ -z $root_dir ]] && [[ $(id -u) -ne 0 ]]; then
  echo "Root privileges required for --apply." >&2
  exit 1
fi

printf 'uninitialized\n' > "${root_dir}/etc/machine-id"
rm -f "${root_dir}/var/lib/dbus/machine-id"
rm -f "${root_dir}/etc/ssh/ssh_host_"*_key "${root_dir}/etc/ssh/ssh_host_"*_key.pub
rm -f "${root_dir}/var/lib/dhcp/"*.leases "${root_dir}/var/lib/NetworkManager/"*.lease
rm -f "${root_dir}/var/lib/systemd/random-seed" "${root_dir}/var/lib/deblissos/firstboot.done"
printf 'deblissos-template\n' > "${root_dir}/etc/hostname"

for user_home in "${root_dir}/root" "${root_dir}/home/"*; do
  [[ -d $user_home ]] || continue
  rm -f "$user_home/.bash_history" "$user_home/.lesshst" "$user_home/.viminfo"
  rm -rf "$user_home/.cache/"*
done

if [[ -z $root_dir ]] && command -v journalctl >/dev/null 2>&1; then
  journalctl --rotate >/dev/null 2>&1 || true
  journalctl --vacuum-time=1s >/dev/null 2>&1 || true
fi

echo "Staging clone generalized and ready for shutdown/capture."
