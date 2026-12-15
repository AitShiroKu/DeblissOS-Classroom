"""Tests for DeblissOS Live/USB installer preparation and KDE Plasma / Cinnamon desktop selection."""

import os
from pathlib import Path
import subprocess
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
BUILD_LIVE = REPO_ROOT / "scripts" / "build-live-iso.sh"
APPLY_DESKTOP = REPO_ROOT / "scripts" / "apply-desktop-choice.sh"


def test_live_iso_prepare_stages_kde_and_cinnamon(tmp_path):
    """Verify build-live-iso.sh --prepare stages Calamares and package lists for KDE and Cinnamon."""
    workdir = tmp_path / "live-build"
    subprocess.run(
        ["bash", str(BUILD_LIVE), "--prepare", f"--workdir={workdir}"],
        check=True,
    )

    pkg_list = (workdir / "config" / "package-lists" / "deblissos.list.chroot").read_text(encoding="utf-8")
    assert "kde-plasma-desktop" in pkg_list
    assert "cinnamon-desktop-environment" in pkg_list
    assert "calamares" in pkg_list
    # With APT Recommends disabled, libpwquality needs an explicit dictionary.
    assert {"cracklib-runtime", "wamerican"} <= set(pkg_list.splitlines())
    assert {"locales", "squashfs-tools"} <= set(pkg_list.splitlines())

    chooser = yaml.safe_load(
        (workdir / "config" / "includes.chroot_after_packages" / "etc" / "calamares" / "modules" / "packagechooser.conf").read_text(encoding="utf-8")
    )
    root = workdir / "config/includes.chroot_after_packages"
    assert (root / "usr/share/keyrings/deblissos-archive-keyring.gpg").read_bytes() == (REPO_ROOT / "config/apt/deblissos-archive-keyring.gpg").read_bytes()
    assert "Signed-By: /usr/share/keyrings/deblissos-archive-keyring.gpg" in (root / "etc/apt/sources.list.d/deblissos.sources").read_text()
    calamares = root / "etc/calamares"
    theme = yaml.safe_load((calamares / "settings.conf").read_text())["branding"]
    assert theme == "deblissos"
    assets = calamares / "branding" / theme
    desc = yaml.safe_load((assets / "branding.desc").read_text())
    assert desc["componentName"] == theme
    assert desc["strings"]["versionedName"] == "DeblissOS Classroom 13"
    for filename in desc["images"].values():
        assert (assets / filename).read_bytes().startswith(b"\x89PNG")
    assert (assets / desc["images"]["productLogo"]).read_bytes() == (REPO_ROOT / "branding/deblissos-logo.png").read_bytes()
    assert desc["images"]["productWelcome"] in (assets / desc["slideshow"]).read_text()
    assert (assets / "stylesheet.qss").is_file()
    launcher = (root / "usr/share/applications/calamares-install-debian.desktop").read_text()
    assert "Icon=/etc/calamares/branding/deblissos/logo.png" in launcher
    actions = yaml.safe_load((root / "etc/calamares/modules/contextualprocess.conf").read_text())
    for item in chooser["items"]:
        assert actions["packagechooser_packagechooser"][item["id"]].endswith(" " + item["id"])
    item_ids = [item["id"] for item in chooser["items"]]
    assert "kde-plasma" in item_ids
    assert "cinnamon" in item_ids
    assert "both-desktops" in item_ids


def test_apply_desktop_choice_switches_sddm_session(tmp_path):
    """Verify apply-desktop-choice.sh configures SDDM for KDE Plasma or Cinnamon."""
    env = {**os.environ, "DEBLISSOS_ROOT": str(tmp_path)}

    subprocess.run(["bash", str(APPLY_DESKTOP), "cinnamon"], env=env, check=True)
    conf = (tmp_path / "etc" / "sddm.conf.d" / "20-deblissos-desktop-choice.conf").read_text(encoding="utf-8")
    assert "Session=cinnamon.desktop" in conf
    assert (tmp_path / "var" / "lib" / "deblissos" / "desktop-choice").read_text(encoding="utf-8").strip() == "cinnamon"

    subprocess.run(["bash", str(APPLY_DESKTOP), "kde-plasma"], env=env, check=True)
    conf = (tmp_path / "etc" / "sddm.conf.d" / "20-deblissos-desktop-choice.conf").read_text(encoding="utf-8")
    assert "Session=plasmax11.desktop" in conf
