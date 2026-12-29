# Sonare

[![lint](https://img.shields.io/github/actions/workflow/status/fabiohcsouza/sonare/lint.yml?branch=master&label=lint)](https://github.com/fabiohcsouza/sonare/actions/workflows/lint.yml)
[![test](https://img.shields.io/github/actions/workflow/status/fabiohcsouza/sonare/test.yml?branch=master&label=test)](https://github.com/fabiohcsouza/sonare/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/fabiohcsouza/sonare)](https://github.com/fabiohcsouza/sonare/releases/latest)
[![PyPI](https://img.shields.io/pypi/v/sonare)](https://pypi.org/project/sonare/)
[![Python](https://img.shields.io/pypi/pyversions/sonare)](https://pypi.org/project/sonare/)
[![PyPI downloads](https://img.shields.io/pypi/dm/sonare)](https://pypistats.org/packages/sonare)
[![GitHub downloads](https://img.shields.io/github/downloads/fabiohcsouza/sonare/total)](https://github.com/fabiohcsouza/sonare/releases)
[![license](https://img.shields.io/github/license/fabiohcsouza/sonare)](https://github.com/fabiohcsouza/sonare/blob/master/LICENSE)
[![Sponsor](https://img.shields.io/badge/Sponsor-GitHub-ea4aaa)](https://github.com/sponsors/fabiohcsouza)

Desktop SIP softphone with call diagnostics, written in Python. Website:
<https://sonare.fabiohcsouza.dev/>. Em português: <https://sonare.fabiohcsouza.dev/pt-BR/>.

![Home](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/home.png)

## Install

Download from the [latest release](https://github.com/fabiohcsouza/sonare/releases/latest): the `.msi`
or the portable `.zip` for Windows, the `.dmg` for macOS on Apple silicon (M1 or newer), the
`.AppImage` for Linux. They are not signed, so Windows and macOS warn before the first run:
[how to open them](https://github.com/fabiohcsouza/sonare/blob/master/docs/installation.md#first-run).

| Windows                                                                                                           | macOS                                                                                                         | Linux                                                                                                         |
| ----------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| ![Sonare on Windows](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/windows.png) | ![Sonare on macOS](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/macos.png) | ![Sonare on Linux](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/linux.png) |

Or from PyPI, with [uv](https://docs.astral.sh/uv/):

```bash
uvx sonare
```

On Arch, with the project's `PKGBUILD`, which installs the AppImage of the release:

```bash
curl -fsSL --create-dirs -o ~/sonare-bin/PKGBUILD https://raw.githubusercontent.com/fabiohcsouza/sonare/dev/packaging/aur/PKGBUILD
```

```bash
makepkg -si -D ~/sonare-bin
```

From source:

```bash
uv sync
uv run sonare
```

The Speak and Listen script steps need the `voz` extra (`uv sync --extra voz`) and Python 3.14.
More in [docs/installation.md](https://github.com/fabiohcsouza/sonare/blob/master/docs/installation.md).

## Features

| Area      | What you get                                                                        |
| --------- | ----------------------------------------------------------------------------------- |
| Accounts  | Several at once: registration, by IP or local; bulk import and edit, dial rules     |
| Calls     | Hold, mute, DTMF, recording, blind and attended transfer, conference                |
| History   | Every call with its SIP ladder, log and RTP report, live or ended                   |
| Contacts  | CSV and vCard import, BLF, SIP messages                                             |
| Scripts   | Test calls as flows: templates, triggers, inputs, a summary with charts             |
| Logs      | SIP, RTP and DTMF, with the probable cause of known errors                          |
| Tools     | SIP and network tests, trace reader, inspectors, calculators: [see below](#tools)   |
| Settings  | Variables, audio, network and NAT, recording, webhooks; export and import as a .zip |
| Interface | English and Portuguese, themes, command palette (Ctrl+K), tray, global shortcuts    |

![A call in History, with its SIP ladder](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/history.png)

![Scripts](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/scripts.png)

## Tools

For testing and reading SIP without placing a call.

| Tool        | What it does                                                                                           |
| ----------- | ------------------------------------------------------------------------------------------------------ |
| OPTIONS     | Asks a server if it answers, and how fast; a click shows what was sent and received                    |
| Trace       | Paste a trace, one SIP message or an SDP, or open a `.pcap`: the ladder, what failed and what is wrong |
| Network     | DNS (A, AAAA, SRV) and TCP, the TLS certificate, the address seen from outside (STUN), SIP ALG, MTU    |
| URI         | Takes apart a URI or a From, To, Contact or Via header                                                 |
| SIP codes   | What each code means                                                                                   |
| Dialing     | What a typed number becomes without its punctuation, and whether it is a direct call                   |
| Calculators | Bandwidth per codec, trunks (Erlang B), MOS, SIP timers, digest, subnet                                |

An ended call has more, in History: two calls side by side, each SDP offer beside its answer, and an
export as `.pcap`, as a SIPp scenario or as a `.zip` with the messages, the report and the log.

![Trace: a pasted trace, why the call failed and its ladder](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/tools.png)

## Themes

Light, dark or the system's, with a base tone and an accent colour.

| Light, violet                                                                                                 | Dark, blue                                                                                                       |
| ------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| ![Home](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/home-light.png)       | ![Settings](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/settings-blue.png)   |
| **Dark, green**                                                                                               | **Dark, orange**                                                                                                 |
| ![Scripts](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/scripts-green.png) | ![Accounts](https://raw.githubusercontent.com/fabiohcsouza/sonare/master/docs/assets/images/accounts-orange.png) |

What is done and what is missing: [docs/feature-matrix.md](https://github.com/fabiohcsouza/sonare/blob/master/docs/feature-matrix.md).

## Privacy

Passwords stay in the system vault and never reach the database or the logs. An export has them only
if you ask, encrypted with a passphrase. No telemetry. The new-version check asks GitHub at startup and can be turned off. Details: [docs/security.md](https://github.com/fabiohcsouza/sonare/blob/master/docs/security.md).

## Docs

[Tutorials](https://github.com/fabiohcsouza/sonare/blob/master/docs/tutorials/index.md) ·
[User guide](https://github.com/fabiohcsouza/sonare/blob/master/docs/user-guide/README.md) · [Architecture](https://github.com/fabiohcsouza/sonare/blob/master/docs/architecture.md) ·
[Development](https://github.com/fabiohcsouza/sonare/blob/master/docs/development.md) · [Changelog](https://github.com/fabiohcsouza/sonare/blob/master/CHANGELOG.md) · [Contributing](https://github.com/fabiohcsouza/sonare/blob/master/CONTRIBUTING.md)

## License

GPL-2.0-or-later.
