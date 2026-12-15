"""Tests for DeblissOS staging generalization and first-boot identity provisioning."""

import os
from pathlib import Path
import subprocess

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERALIZE = REPO_ROOT / "scripts" / "generalize-staging-clone.sh"
FIRSTBOOT = REPO_ROOT / "scripts" / "firstboot-provision.sh"
SERVICE = REPO_ROOT / "packaging" / "deblissos-tools" / "deblissos-firstboot.service"


def test_generalize_and_firstboot_cycle(tmp_path):
    """Verify generalize strips state and firstboot regenerates distinct identities."""
    for rel in (
        "etc/ssh",
        "var/lib/dbus",
        "var/lib/dhcp",
        "var/lib/deblissos",
        "home/student/.cache",
    ):
        (tmp_path / rel).mkdir(parents=True, exist_ok=True)

    (tmp_path / "etc" / "machine-id").write_text("0123456789abcdef0123456789abcdef\n", encoding="utf-8")
    (tmp_path / "etc" / "hostname").write_text("main-test\n", encoding="utf-8")
    (tmp_path / "etc" / "ssh" / "ssh_host_ed25519_key").write_text("old-key", encoding="utf-8")
    (tmp_path / "home" / "student" / ".bash_history").write_text("secret", encoding="utf-8")
    (tmp_path / "home" / "student" / ".cache" / "junk").write_text("cached", encoding="utf-8")

    env = {**os.environ, "DEBLISSOS_ROOT": str(tmp_path)}
    subprocess.run(["bash", str(GENERALIZE), "--apply"], env=env, check=True)

    assert (tmp_path / "etc" / "machine-id").read_text(encoding="utf-8").strip() == "uninitialized"
    assert (tmp_path / "etc" / "hostname").read_text(encoding="utf-8").strip() == "deblissos-template"
    assert not list((tmp_path / "etc" / "ssh").glob("ssh_host_*_key*"))
    assert not (tmp_path / "home" / "student" / ".bash_history").exists()

    subprocess.run(["bash", str(FIRSTBOOT)], env=env, check=True)
    mid = (tmp_path / "etc" / "machine-id").read_text(encoding="utf-8").strip()
    host = (tmp_path / "etc" / "hostname").read_text(encoding="utf-8").strip()
    assert len(mid) == 32 and mid != "uninitialized"
    assert host == f"deblissos-pc-{mid[:6]}"
    assert (tmp_path / "etc" / "ssh" / "ssh_host_ed25519_key").is_file()
    assert (tmp_path / "var" / "lib" / "deblissos" / "firstboot.done").is_file()
    assert SERVICE.is_file()
