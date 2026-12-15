# DeblissOS Classroom 13

The Debian 13 amd64 live image offers KDE Plasma X11 and Cinnamon. Calamares uses the DeblissOS artwork and lets users select a desktop during offline installation.

## Prepare the live image

Run these commands at the repository root. The ISO builder verifies the SHA-256 digests of the published package and public keyring before staging files. The same package is required for the installer tests.

```sh
mkdir -p dist
curl --fail --location --output dist/deblissos-tools_0.1.1_all.deb \
  https://aitshiroku.github.io/DeblissOS-Classroom/pool/main/deblissos-tools_0.1.1_all.deb
bash scripts/build-live-iso.sh --prepare
python3 -m pytest -q tests
```

The tests require pytest and PyYAML. For a full build, run `sudo bash scripts/build-live-iso.sh --build` in a disposable Debian 13 amd64 VM with live-build, debootstrap, xorriso, squashfs-tools, GRUB and ISOLINUX installed. Artwork is included. To regenerate the welcome image, use `scripts/render-installer-art.py` with Pillow, NumPy and Noto Sans Bold.

## Classroom maintenance

The live image and Ansible base role use the [signed stable repository](https://aitshiroku.github.io/DeblissOS-Classroom/). The keyring in `config/apt` contains the public key. See [update delivery](docs/distro-updates.md) for package and signing procedures. That document is bundled in the published 0.1.1 package and its deployment notes describe an earlier stage. Version 0.1.1 includes a first-boot service for machine identity provisioning. Test it on a disposable machine before enrolling existing hosts.

Use `ansible/inventory/hosts.ini.example` as a template for a private inventory. Check the target list with `ansible-playbook -i ansible/inventory/hosts.ini ansible/apt-upgrade.yml --list-hosts`. The playbook enables repository enrollment, safe upgrades, autoremove and autoclean by default. Reboots require explicit opt-in. Limit the first run to a pilot host with `--limit`.
