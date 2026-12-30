# AGENTS.md

Sonare is a desktop SIP softphone with call diagnostics and test scripts. Python, UI on Ardor (`pyardor`),
SIP on `simple-phone` (PJSIP), SQLite storage, passwords in the system vault. License: GPL-2.0-or-later.

## Environment

- Python 3.14 or newer and [uv](https://docs.astral.sh/uv/). `uv sync` installs the app and the dev tools.
- `uv run sonare` opens the window. No server and no database to set up.

## Tasks

| Command                         | Does                                         |
| ------------------------------- | -------------------------------------------- |
| `uv run task fmt`               | Format Python and Markdown, apply safe fixes |
| `uv run task lint`              | `ruff` and `rumdl` checks                    |
| `uv run task type`              | `ty`, every rule as an error                 |
| `uv run task rot`               | `tach`, `vulture`, `xenon` and `semgrep`     |
| `uv run task sec`               | `bandit` and `pip-audit`                     |
| `uv run task test`              | `pytest`                                     |
| `uv run task check`             | The five above; run it before a PR           |
| `uv run --group docs task docs` | Build the site, strict, into `site/`         |

A failing check is fixed in the code, never turned off or loosened.

## Tests

- Tests marked `sip` start real PJSIP and place calls on the local machine, on fixed UDP ports. `pytest -m "not
  sip"` leaves them out.
- Interface tests use the `desk` fixture (`tests/conftest.py`): no window, in-memory database, fake engine.
  They read the interface in `pt-BR`.
- `tests/shots` takes the screenshots of the README and the site; see `docs/development.md`.

## Code

- Code, comments, logs and UI text are English. Text the user reads goes through `t()`, with its translation
  in `src/sonare/locale/pt-BR/`.
- `telephony/engine.py` owns the SIP phones and does not know the interface. Screens only read state: no SIP and no
  disk during rendering.
- A secret never goes into logs, exports or the repository. No real hosts or personal data in tests, docs or
  screenshots.
- Read [DESIGN.md](DESIGN.md) for the UI design system, [docs/development.md](docs/development.md)
  before touching the interface and [docs/architecture.md](docs/architecture.md) for the module map.

## Changes

- Work goes into `dev`; `master` receives it by PR.
- A new behavior comes with its test, its docs (`docs/` and `docs/pt-BR/`) and a line under "Unreleased" in
  `CHANGELOG.md` and `docs/pt-BR/changelog.md`.
