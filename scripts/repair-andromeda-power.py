#!/usr/bin/python3
"""Explicit, unprivileged maintenance for the tested Andromeda Header.qml."""
import argparse
import hashlib
import os
from pathlib import Path
import pwd
import stat
import subprocess
import tempfile

ORIGINAL = '11dbc9503beda1acb80cdd185a0e56be83f5707c84c6b4f81aaf7c80fd3ce41e'
PATCHED = '6c9cba922b2e3e5dc6a84a4feb8a5616dd4f79ca12b6e2700fc05287e8cc5b13'
OLD = b'onPressed: contextMenu.openRelative()'
NEW = b'onClicked: contextMenu.openRelative()'
RELATIVE = '.local/share/plasma/plasmoids/AndromedaLauncher/contents/ui/Header.qml'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def repair(home, uid, apply=False):
    target = Path(home) / RELATIVE
    # Do not follow profile or launcher symlinks, even for an unprivileged run.
    for path in [target, *target.parents]:
        if path.is_symlink():
            raise RuntimeError(f'Symlink not supported: {path}')
    metadata = target.stat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != uid:
        raise RuntimeError('Expected a regular file owned by the target user')
    data = target.read_bytes()
    checksum = digest(data)
    if checksum == PATCHED:
        return 'Already patched; no changes'
    if checksum != ORIGINAL or data.count(OLD) != 1:
        raise RuntimeError('Unknown launcher version/customization; refusing to modify')
    candidate = data.replace(OLD, NEW, 1)
    if digest(candidate) != PATCHED:
        raise RuntimeError('Candidate checksum mismatch')
    if not apply:
        return 'Known original; eligible for offline repair (--apply)'
    running = subprocess.run(['pgrep', '-u', str(uid), '-x', 'plasmashell'],
                             stdout=subprocess.DEVNULL, check=False)
    if running.returncode != 1:
        raise RuntimeError('Plasma is running or process check failed; log out first')
    backup = target.with_name('Header.qml.deblissos-before-power-click')
    # Exclusive creation never overwrites an existing backup or follows a link.
    with backup.open('xb') as stream:
        os.fchmod(stream.fileno(), stat.S_IMODE(metadata.st_mode))
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.deblissos-',
                                         delete=False) as stream:
            temporary = Path(stream.name)
            os.fchmod(stream.fileno(), stat.S_IMODE(metadata.st_mode))
            stream.write(candidate)
            stream.flush()
            os.fsync(stream.fileno())
        if target.read_bytes() != data:
            raise RuntimeError('File changed during repair; refusing replacement')
        os.replace(temporary, target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return f'Patched; backup: {backup}. Start a new Plasma session to load it.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='apply while Plasma is stopped')
    args = parser.parse_args()
    uid = os.getuid()
    if uid == 0 or os.geteuid() != uid:
        parser.exit(1, 'Run as the profile owner, not root (sudo -u student is supported)\n')
    try:
        print(repair(pwd.getpwuid(uid).pw_dir, uid, args.apply))
    except (OSError, RuntimeError) as error:
        parser.exit(1, f'Refused: {error}\n')


if __name__ == '__main__':
    main()
