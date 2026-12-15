#!/usr/bin/env bash
set -Eeuo pipefail

# Apply desktop environment selection (kde-plasma | cinnamon | both-desktops) for Live/Installed system.
root_dir=${DEBLISSOS_ROOT:-/}
root_dir=${root_dir%/}
choice=${1:-kde-plasma}

sddm_conf_dir="${root_dir}/etc/sddm.conf.d"
session_file=""

case $choice in
  kde-plasma)
    session_file="plasmax11.desktop"
    ;;
  cinnamon)
    session_file="cinnamon.desktop"
    ;;
  both-desktops)
    session_file="plasmax11.desktop"
    ;;
  *)
    echo "Usage: $0 [kde-plasma|cinnamon|both-desktops]" >&2
    exit 2
    ;;
esac

mkdir -p "$sddm_conf_dir"
cat > "${sddm_conf_dir}/20-deblissos-desktop-choice.conf" <<EOF
[Autologin]
Session=${session_file}
Relogin=false
EOF

# Preserve Calamares' explicit autologin choice and seed the SDDM greeter.
if [[ -f "${root_dir}/etc/sddm.conf" ]]; then
  sed -i -E "/^\[Autologin\]/,/^\[/{s/^Session=.*/Session=$session_file/;}" "${root_dir}/etc/sddm.conf"
fi
install -d "${root_dir}/var/lib/sddm"
printf '[Last]\nSession=/usr/share/xsessions/%s\n' "$session_file" > "${root_dir}/var/lib/sddm/state.conf"
if [[ -z "$root_dir" ]]; then
  chown sddm:sddm /var/lib/sddm/state.conf
fi
mkdir -p "${root_dir}/var/lib/deblissos"
printf '%s\n' "$choice" > "${root_dir}/var/lib/deblissos/desktop-choice"
echo "Configured default desktop choice '$choice' (Session=${session_file})."
