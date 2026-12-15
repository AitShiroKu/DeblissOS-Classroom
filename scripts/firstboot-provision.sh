#!/usr/bin/env bash
set -Eeuo pipefail

# Ensure unique machine identity on first boot after image restoration.
root_dir=${DEBLISSOS_ROOT:-/}
root_dir=${root_dir%/}
stamp_file="${root_dir}/var/lib/deblissos/firstboot.done"
hostname_prefix=${DEBLISSOS_HOSTNAME_PREFIX:-deblissos-pc}
dry_run=false

if [[ ${1:-} == --dry-run ]]; then
  dry_run=true
elif [[ $# -ne 0 ]]; then
  echo "Usage: $0 [--dry-run]" >&2
  exit 2
fi

if [[ -f $stamp_file ]]; then
  echo "First-boot provisioning already completed ($stamp_file)."
  exit 0
fi

if [[ $dry_run == true ]]; then
  echo "DRY-RUN: would initialize machine-id, SSH host keys, and hostname under ${root_dir:-/}"
  exit 0
fi

if [[ -z $root_dir ]] && [[ $(id -u) -ne 0 ]]; then
  echo "Root privileges required." >&2
  exit 1
fi

if [[ ! -s "${root_dir}/etc/machine-id" ]] || [[ $(tr -d '\n' < "${root_dir}/etc/machine-id") == "uninitialized" ]]; then
  if [[ -z $root_dir ]] && command -v systemd-machine-id-setup >/dev/null 2>&1; then
    systemd-machine-id-setup
  else
    cat /proc/sys/kernel/random/uuid | tr -d '-' > "${root_dir}/etc/machine-id"
  fi
fi

if ! compgen -G "${root_dir}/etc/ssh/ssh_host_*_key" >/dev/null; then
  if [[ -z $root_dir ]]; then
    ssh-keygen -A
  else
    for key_type in rsa ecdsa ed25519; do
      ssh-keygen -q -t "$key_type" -N '' -f "${root_dir}/etc/ssh/ssh_host_${key_type}_key"
    done
  fi
fi

current_host=""
if [[ -f "${root_dir}/etc/hostname" ]]; then
  current_host=$(tr -d '[:space:]' < "${root_dir}/etc/hostname")
fi
if [[ -z $current_host || $current_host == "localhost" || $current_host == "deblissos-template" ]]; then
  suffix=$(head -c 6 "${root_dir}/etc/machine-id")
  new_host="${hostname_prefix}-${suffix}"
  printf '%s\n' "$new_host" > "${root_dir}/etc/hostname"
  if [[ -z $root_dir ]] && command -v hostnamectl >/dev/null 2>&1; then
    hostnamectl set-hostname "$new_host" || hostname "$new_host" || true
  fi
fi

mkdir -p "${root_dir}/var/lib/deblissos"
date -u +"%Y-%m-%dT%H:%M:%SZ" > "$stamp_file"
echo "First-boot provisioning completed."
