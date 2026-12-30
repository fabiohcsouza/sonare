"""The release runs packaging/aur/update.sh: version, pkgrel and the three checksums."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def run(*command: str, cwd: Path) -> None:
    subprocess.run(command, cwd=cwd, check=True, capture_output=True)  # noqa: S603


@pytest.mark.skipif(sys.platform != 'linux', reason='the release runs it on Linux')
@pytest.mark.parametrize(
    ('files', 'sources'),
    [
        (
            {
                'assets/desktop/sonare.desktop': 'desktop',
                'assets/icons/sonare.svg': 'svg',
            },
            ('assets/desktop/sonare.desktop', 'assets/icons/sonare.svg'),
        ),
        (
            {
                'packaging/sonare.desktop': 'desktop',
                'packaging/sonare.svg': 'svg',
            },
            ('packaging/sonare.desktop', 'packaging/sonare.svg'),
        ),
    ],
)
def test_update_points_the_pkgbuild_at_the_release(
    tmp_path: Path, files: dict[str, str], sources: tuple[str, str]
) -> None:
    git = shutil.which('git')
    assert git is not None
    for name in ('update.sh', 'PKGBUILD'):
        (tmp_path / 'packaging' / 'aur').mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / 'packaging' / 'aur' / name, tmp_path / 'packaging' / 'aur' / name)
    for name, content in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    (tmp_path / 'app').write_text('appimage')
    run(git, 'init', '-q', cwd=tmp_path)
    tops = sorted({'packaging', *(name.split('/')[0] for name in files)})
    run(git, 'add', *tops, cwd=tmp_path)
    identity = ('-c', 'user.name=t', '-c', 'user.email=t@example.com')
    run(git, *identity, 'commit', '-qm', 'x', cwd=tmp_path)
    run(git, 'tag', 'v9.8.7', cwd=tmp_path)

    run(str(tmp_path / 'packaging' / 'aur' / 'update.sh'), '9.8.7', 'app', cwd=tmp_path)

    text = (tmp_path / 'packaging' / 'aur' / 'PKGBUILD').read_text()
    assert '\npkgver=9.8.7\npkgrel=1\n' in text
    desktop, svg = sources
    assert f'${{_raw}}/{desktop}"' in text
    assert f'${{_raw}}/{svg}"' in text
    sums = ''.join(
        f"  '{hashlib.sha256(data).hexdigest()}'\n" for data in (b'appimage', b'desktop', b'svg')
    )
    assert f'sha256sums=(\n{sums})\n' in text
