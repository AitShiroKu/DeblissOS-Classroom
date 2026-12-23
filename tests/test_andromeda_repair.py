import importlib.util
from pathlib import Path
from unittest.mock import Mock

import pytest

spec = importlib.util.spec_from_file_location(
    'repair', Path(__file__).parents[1] / 'scripts/repair-andromeda-power.py')
repair = importlib.util.module_from_spec(spec)
spec.loader.exec_module(repair)


@pytest.fixture
def profile(tmp_path, monkeypatch):
    target = tmp_path / repair.RELATIVE
    target.parent.mkdir(parents=True)
    target.write_bytes(repair.OLD + b'\n')
    monkeypatch.setattr(repair, 'ORIGINAL', repair.digest(target.read_bytes()))
    monkeypatch.setattr(repair, 'PATCHED', repair.digest(repair.NEW + b'\n'))
    monkeypatch.setattr(repair.subprocess, 'run', Mock(return_value=Mock(returncode=1)))
    return tmp_path, target, target.stat().st_uid


def test_dry_run_apply_and_idempotence(profile):
    home, target, uid = profile
    original = target.read_bytes()
    assert 'eligible' in repair.repair(home, uid)
    assert target.read_bytes() == original
    assert 'Patched;' in repair.repair(home, uid, True)
    assert target.with_name('Header.qml.deblissos-before-power-click').read_bytes() == original
    assert 'Already patched' in repair.repair(home, uid, True)


def test_unknown_content(profile):
    home, target, uid = profile
    target.write_text('customized')
    with pytest.raises(RuntimeError, match='Unknown'):
        repair.repair(home, uid, True)
    assert target.read_text() == 'customized'


def test_running_plasma(profile, monkeypatch):
    home, target, uid = profile
    monkeypatch.setattr(repair.subprocess, 'run', Mock(return_value=Mock(returncode=0)))
    with pytest.raises(RuntimeError, match='Plasma is running'):
        repair.repair(home, uid, True)
    assert target.read_bytes() == repair.OLD + b'\n'


def test_existing_backup(profile):
    home, target, uid = profile
    backup = target.with_name('Header.qml.deblissos-before-power-click')
    backup.write_text('keep')
    with pytest.raises(FileExistsError):
        repair.repair(home, uid, True)
    assert backup.read_text() == 'keep'


def test_symlink(profile):
    home, target, uid = profile
    real = target.with_suffix('.real')
    target.rename(real)
    target.symlink_to(real)
    with pytest.raises(RuntimeError, match='Symlink'):
        repair.repair(home, uid, True)


def test_wrong_owner(profile):
    home, target, uid = profile
    with pytest.raises(RuntimeError, match='owned'):
        repair.repair(home, uid + 1, True)
