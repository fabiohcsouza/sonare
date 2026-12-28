# Installation

## Download { #packages }

Take the file for your system from the
[latest release](https://github.com/fabiohcsouza/sonare/releases/latest), which also has `SHA256SUMS`.

| System                 | File                                                        |
| ---------------------- | ----------------------------------------------------------- |
| Windows x86_64         | `.msi` installer (offers to open Sonare) or portable `.zip` |
| macOS on Apple silicon | `.dmg` (no Intel build yet)                                 |
| Linux x86_64           | `.AppImage`                                                 |
| Arch Linux             | the project's `PKGBUILD`, [below](#arch)                    |
| PyPI                   | `uvx sonare`, [below](#pypi)                                |

<div class="systems" markdown>

![Sonare on Windows](assets/images/windows.png)
![Sonare on macOS](assets/images/macos.png)
![Sonare on Linux](assets/images/linux.png)

</div>

### On Arch { #arch }

The `PKGBUILD` installs the AppImage of the release:

```bash
curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
```

```bash
makepkg -si -D ~/sonare-bin
```

## First run { #first-run }

Nothing is signed yet, so the system warns the first time.

- **Windows:** in the SmartScreen warning choose "More info", then "Run anyway".
- **macOS:** open the `.dmg` and drag Sonare to Applications. Open it once and close the warning, then go to
  System Settings › Privacy & Security and choose "Open Anyway". Allow the microphone when Sonare asks:
  without it, the other side hears nothing. To change it later: Privacy & Security › Microphone.
- **Linux:** make the file executable: `chmod +x Sonare-*.AppImage`.

## From PyPI { #pypi }

With [uv](https://docs.astral.sh/uv/) and Python 3.14 or newer:

```bash
uvx sonare                # run it
uv tool install sonare    # or keep it installed
uvx sonare@latest         # the newest release
uvx --from git+https://github.com/fabiohcsouza/sonare@dev sonare    # not released yet, to test
```

On Windows, a Sonare installed with `uv tool install` adds itself to the Start menu the first time it
opens, and `sonarew` opens it without a console window. `uv tool uninstall sonare` leaves that entry
behind: delete it from the menu.

On Linux, `uv` builds evdev (the global shortcuts) and needs a C compiler. On Debian and Ubuntu:

```bash
sudo apt install build-essential
```

## From the source code

```bash
uv sync
uv run sonare
```

## Speak and Listen (`voz` extra)

```bash
uv sync --extra voz
```

Installs `simple-phone[stt,tts]`: Piper and faster-whisper with ONNX Runtime, about 400 MB. On Python 3.15
the extra installs without the engines, because ONNX Runtime has no wheel there yet. Use 3.14. No model
comes with it. Download a Piper voice (`.onnx` and `.onnx.json`) and a faster-whisper model yourself, then
choose both in Settings › Voice.

## Open `sip:` and `tel:` links (Linux)

Copy `packaging/sonare.desktop` to `~/.local/share/applications/` and `packaging/sonare.svg` to
`~/.local/share/icons/hicolor/scalable/apps/`, then run:

```bash
xdg-mime default sonare.desktop x-scheme-handler/sip x-scheme-handler/tel
```

## Where the data lives

| System  | Folder                                 |
| ------- | -------------------------------------- |
| Linux   | `~/.local/share/sonare`                |
| macOS   | `~/Library/Application Support/sonare` |
| Windows | `%APPDATA%\sonare`                     |

The folder holds `sonare.db` (accounts without passwords, history, contacts, messages, automations) and
`recordings/`.

## Requirements

- Linux x86_64, Windows x86_64 or macOS arm64 (the platforms with a simple-phone wheel). PJSIP is inside
  that wheel, with TLS and SRTP on Linux.
- Python 3.14 or newer and uv, to run from PyPI or the source.
- A system password vault: Secret Service (Linux), Credential Manager (Windows), Keychain (macOS). Without
  one, passwords last only until Sonare closes.
- On Linux, the X11 or Wayland libraries (for Qt WebEngine) and ALSA or PulseAudio/PipeWire. macOS uses
  CoreAudio, Windows WASAPI.

## License

Sonare is GPL-2.0-or-later, because it embeds PJSIP through simple-phone.
