# Download

Version 0.0.47. Older ones and the release notes are on [GitHub](https://github.com/fabiohcsouza/sonare/releases); check a file against
[`SHA256SUMS`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/SHA256SUMS).

| System                     | File                                                                                                                                              |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| Windows x86_64 (installer) | [`Sonare-0.0.47.msi`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/Sonare-0.0.47.msi)                                         |
| Windows x86_64 (portable)  | [`Sonare-0.0.47.zip`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/Sonare-0.0.47.zip)                                         |
| macOS on Apple silicon     | [`Sonare-0.0.47-macos-apple-silicon.dmg`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/Sonare-0.0.47-macos-apple-silicon.dmg) |
| Linux x86_64               | [`Sonare-0.0.47-x86_64.AppImage`](https://github.com/fabiohcsouza/sonare/releases/download/v0.0.47/Sonare-0.0.47-x86_64.AppImage)                 |

## Other ways

With [uv](https://docs.astral.sh/uv/) and Python 3.14 or newer:

```bash
uvx sonare                # run it
uv tool install sonare    # or keep it installed
uvx sonare@latest         # the newest release
uvx --from git+https://github.com/fabiohcsouza/sonare@dev sonare    # not released yet, to test
uv tool install --reinstall https://github.com/fabiohcsouza/sonare/archive/refs/heads/dev.zip    # the same, installed and without git
```

From the source code:

```bash
uv sync
uv run sonare
```

On Arch, the project's `PKGBUILD` installs the AppImage of the release:

```bash
curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
makepkg -si -D ~/sonare-bin
```

More notes in [Install](installation.md): Windows, Linux and the `voz` extra.

The files are not signed, so the system warns the first time: [First run](installation.md#first-run).
