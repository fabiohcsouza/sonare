"""Windows and macOS ignore case in file names: two that differ only there break the checkout."""

import shutil
import subprocess
from collections import Counter
from pathlib import Path


def test_no_two_tracked_paths_differ_only_by_case() -> None:
    git = shutil.which('git')
    assert git is not None
    names = subprocess.run(  # noqa: S603
        [git, 'ls-files'], cwd=Path(__file__).parents[1], capture_output=True, text=True, check=True
    ).stdout.splitlines()
    assert [n for n, count in Counter(n.casefold() for n in names).items() if count > 1] == []
