"""Takes the pictures of the app again, with made-up data.

- `uv run python tests/shots`: README and docs, with the fake engine of the tests.
- `uv run python tests/shots live [name...]`: the site's home page (`docs/images/app`), with the
  real engine registered to an Asterisk in Docker. Linux, Docker and openssl.
- `--fill` takes no picture: it puts the made-up data in the default profile, for the `publish`
  workflow to photograph the packaged app on each system. It stops if Sonare already has data there.

Linux with Qt. Nothing touches the user's folder.
"""

import os
import sys
import tempfile
from pathlib import Path

# the language is read once, at the import
os.environ['SONARE_LANG'] = 'en'
os.environ['QT_SCALE_FACTOR'] = '2'  # two pixels for each one of the size: sharp on any screen
if '--fill' not in sys.argv:
    os.environ['XDG_DATA_HOME'] = tempfile.mkdtemp()
sys.path.insert(1, str(Path(__file__).parent.parent))  # conftest, for the fake engine


def main() -> None:
    if sys.argv[1:2] == ['live']:
        import lab

        lab.main(sys.argv[2:])
        return
    import readme

    if '--fill' in sys.argv:
        readme.fill()
        return
    for each in readme.SHOTS:
        readme.shot(*each)


if __name__ == '__main__':
    main()
