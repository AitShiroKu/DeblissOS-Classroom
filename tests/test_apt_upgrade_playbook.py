"""Tests for DeblissOS APT repository enrollment and classroom apt-upgrade playbook."""

from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
ANSIBLE_DIR = REPO_ROOT / "ansible"


def test_keyring_and_deb822_template_exist():
    """Verify exported public keyring and DEB822 template exist."""
    keyring = REPO_ROOT / "config" / "apt" / "deblissos-archive-keyring.gpg"
    template = ANSIBLE_DIR / "roles" / "base" / "templates" / "etc" / "apt" / "sources.list.d" / "deblissos.sources.j2"
    assert keyring.is_file() and keyring.stat().st_size > 0
    assert template.is_file()
    tpl_text = template.read_text(encoding="utf-8")
    assert "Signed-By:" in tpl_text
    assert "Types: deb" in tpl_text


def test_apt_upgrade_playbook_structure():
    """Verify apt-upgrade.yml parses cleanly and defaults to safe non-reboot upgrades."""
    playbook_path = ANSIBLE_DIR / "apt-upgrade.yml"
    assert playbook_path.is_file()
    plays = yaml.safe_load(playbook_path.read_text(encoding="utf-8"))
    assert isinstance(plays, list) and len(plays) == 1
    play = plays[0]
    assert play["become"] is True
    assert play["vars"]["apt_upgrade_mode"] == "safe"
    assert play["vars"]["apt_allow_reboot"] is False
    assert "https://aitshiroku.github.io/DeblissOS-Classroom/" == play["vars"]["deblissos_apt_uri"]
    task_modules = [next(k for k in t if k.startswith("ansible.builtin.")) for t in play["tasks"]]
    assert "ansible.builtin.apt" in task_modules
    assert "ansible.builtin.reboot" in task_modules
