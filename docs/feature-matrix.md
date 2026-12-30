# Feature matrix

Status as of 0.0.35.

States: **done** (with automated test), **partial**, **missing**, **blocked** (depends on another
library). The engine is simple-phone 0.1.45.

## Accounts

| Feature                                                            | State   | Tests                               | Limitations                                                                                                                                                                                                          |
| ------------------------------------------------------------------ | ------- | ----------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Several simultaneous accounts: Registration, By IP, Local          | done    | `test_engine`, `test_accounts`      | 64 accounts per process                                                                                                                                                                                              |
| Register and unregister                                            | partial | `test_app` (events)                 |                                                                                                                                                                                                                      |
| Direct call by IP or URI                                           | done    | `test_app`                          |                                                                                                                                                                                                                      |
| List with search, filters by state and by type                     | done    | `test_accounts`                     |                                                                                                                                                                                                                      |
| Test (REGISTER again and OPTIONS)                                  | done    | `test_accounts`                     | Without credentials: 401/407 means "alive"                                                                                                                                                                           |
| Do not disturb per account and for all; default account; duplicate | done    | `test_accounts`                     |                                                                                                                                                                                                                      |
| Import accounts (JSON, TOML, MicroSIP) and export JSON             | done    | `test_accounts`, `test_diagnostics` | Side panel with JSON and TOML file buttons and downloadable examples; export encrypted with a passphrase or plain without passwords; imported off; TOML fills defaults; a written password goes to a secret variable |
| Import with no id or no password                                   | done    | `test_accounts`                     | The password becomes a secret variable `${LABEL_PASSWORD}`, filled in Settings > Variables                                                                                                                           |
| Bulk edit of selected accounts                                     | done    | `test_accounts`                     | Server, domain, port, password, on/off                                                                                                                                                                               |
| Page editor, with dialing preview                                  | done    | `test_accounts`                     |                                                                                                                                                                                                                      |
| Dial plan, rules, prefix and suffix                                | done    | `test_units`                        |                                                                                                                                                                                                                      |
| Extra headers with `${var}`, call limit, calls per second          | done    | `test_accounts`                     |                                                                                                                                                                                                                      |
| Busy if on a call, auto-answer                                     | done    | `test_diagnostics`                  |                                                                                                                                                                                                                      |
| Answer after N s (0 to 30), canceled if the call ends first        | done    | `test_incoming`, `test_engine`      | Rings during the wait                                                                                                                                                                                                |
| DTMF mode per account: RFC 4733, SIP INFO or in-band               | done    | `test_incoming`, `test_engine`      |                                                                                                                                                                                                                      |
| Ringtone per account: default, silent or a WAV                     | partial | `test_incoming`, `test_engine`      | A WAV that is gone falls back to default                                                                                                                                                                             |
| Codecs in the account editor                                       | done    | `test_incoming`                     | Of the endpoint: it is the Settings list, applies to all                                                                                                                                                             |
| Keep alive by OPTIONS, with latency                                | done    | `test_accounts`                     |                                                                                                                                                                                                                      |
| Local SIP port per account                                         | done    | `test_engine`                       |                                                                                                                                                                                                                      |
| Transport, STUN, public IP, bind, User-Agent per account           | blocked |                                     | They belong to the endpoint: they live in Settings                                                                                                                                                                   |
| AMD and RTT per account                                            | done    | `test_live`, `test_engine`          | The AMD verdict goes to Logs; the text of a call is kept until Sonare closes                                                                                                                                         |
| TLS                                                                | partial |                                     |                                                                                                                                                                                                                      |

## Calls and audio

| Feature                                            | State   | Tests                               | Limitations                                                                                 |
| -------------------------------------------------- | ------- | ----------------------------------- | ------------------------------------------------------------------------------------------- |
| Floating phone: keypad, contacts, redial           | done    | `test_desk`, `test_app`             |                                                                                             |
| Narrow window: bottom menu, full-screen phone      | done    | `test_narrow`                       |                                                                                             |
| Place, answer, decline, hang up                    | done    | `test_engine`, `test_desk`          |                                                                                             |
| Hold and mute                                      | done    | `test_engine`, `test_desk`          |                                                                                             |
| DTMF                                               | done    | `test_desk`, `test_engine`          | The method belongs to the account (see Accounts)                                            |
| Ringing for incoming calls, looping until answered | partial | `test_incoming`, `test_engine`      | No ringing with silent media                                                                |
| Tone on dialer keys (Settings > Audio)             | partial | `test_incoming`, `test_engine`      | Off by default                                                                              |
| Early media: 183 with SDP before answer            | done    | `test_incoming`, `test_engine`      | Settings > Audio; off by default                                                            |
| Decline with 486 (busy) or 480 (unavailable)       | done    | `test_incoming`, `test_engine`      | Menu next to Decline                                                                        |
| Several calls at the same time                     | done    | `test_app`                          |                                                                                             |
| Blind transfer                                     | done    | `test_diagnostics`                  |                                                                                             |
| Attended transfer                                  | done    | `test_engine`, `test_desk`          |                                                                                             |
| Conference                                         | done    | `test_diagnostics`                  | Local mix                                                                                   |
| Manual and automatic recording                     | done    | `test_diagnostics`, `test_settings` | WAV; automatic off by default                                                               |
| Listen to a recording, one track per side          | partial | `test_player`                       | Only in the recordings folder; in `--web` without `Range` (seeking in a long file may fail) |
| Devices, gain, test tone, echo, codec order        | partial | `test_settings`                     | Levels and volume during the call                                                           |
| Play a WAV into the call                           | done    | `test_live`, `test_engine`          | WAV only                                                                                    |
| Simulate packet loss, received and sent            | done    | `test_live`                         | The same for all accounts                                                                   |
| Network change warning                             | partial |                                     | Manual, by button                                                                           |
| System notification, tray                          | done    | `test_desktop`                      |                                                                                             |
| Quit while the engine stops                        | partial |                                     | The window does not wait for the engine                                                     |

## Home and History

| Feature                                                     | State   | Tests                                   | Limitations                                                            |
| ----------------------------------------------------------- | ------- | --------------------------------------- | ---------------------------------------------------------------------- |
| Home: day summary, recents, accounts, keep alive, contacts  | done    | `test_desk`, `test_home`                | Customizing changes order, column and hides                            |
| Warnings on Home, each with its fix button                  | done    | `test_home_cards`                       | Disk: 1 GiB; only Linux and Windows measure the folder                 |
| Windows Firewall alert: Allow (UAC) fixes missing or block  | done    | `test_home_cards`, `test_firewall`      | Windows only; checked on Windows 11 with real RTP                      |
| Quality on Home: MOS, jitter, loss, codecs, 24 h and 7 days | done    | `test_home_cards`                       | Jitter and loss come from the call's stored RTP                        |
| Mode on Home: Do not disturb, Auto-answer, Record           | done    | `test_home_cards`                       | The first two belong to the outgoing account                           |
| Scripts pinned on Home                                      | done    | `test_automation`                       |                                                                        |
| Persistent history with search and filters                  | done    | `test_desk`, `test_units`               | Cap of 5000 calls                                                      |
| Notes and tags per call, in search and in the list          | done    | `test_history_notes`                    | 4000 characters; 20 tags of 32                                         |
| Scripts filter: calls dialed by a script                    | done    | `test_history_notes`, `test_automation` | Only those the script dialed; answered ones are not                    |
| Period: Today, Yesterday, 7 days, 30 days, All and dates    | done    | `test_history_notes`                    | Local day, from midnight to midnight                                   |
| Clear history: older than 7, 30, 90 days or everything      | done    | `test_history_notes`                    | No safety copy; deletes the recordings                                 |
| Copy call summary                                           | done    | `test_history_notes`                    | Plain text, without notes                                              |
| Ongoing call at the top of the list                         | done    | `test_desk`                             |                                                                        |
| Call card: metrics and controls                             | done    | `test_desk`, `test_diagnostics`         | No AMD                                                                 |
| Signaling and RTP stored per call                           | done    | `test_diagnostics`                      |                                                                        |
| SIP ladder: raw, headers, SDP, differences                  | done    | `test_diagnostics`                      | Table folds wrapped headers and splits multipart SDP attributes        |
| PDD and "Ended by" on the call card                         | done    | `test_player`                           | From the engine; from the SIP trace on old calls                       |
| RTP report: TX and RX, charts                               | done    | `test_diagnostics`                      | Warns when TX > 0 and RX = 0; TX side depends on the other side's RTCP |
| Export ladder, messages and report                          | done    | `test_diagnostics`                      | No credentials; with numbers and IPs                                   |
| Statistics as Home cards: rates, MOS, charts by period      | done    | `test_tools`                            | Replaces the Dashboard page, removed in 0.0.15                         |
| PCAP                                                        | partial | `test_diagnostics`                      | SIP, and the RTP when the setting is on; no network capture (RFC 0005) |

## Contacts and messages

| Feature                                                                              | State   | Tests                                  | Limitations                                                              |
| ------------------------------------------------------------------------------------ | ------- | -------------------------------------- | ------------------------------------------------------------------------ |
| List by letter, search, counter                                                      | done    | `test_contacts`                        |                                                                          |
| Open contact: Details, Messages, Calls                                               | done    | `test_contacts`                        |                                                                          |
| Several labeled numbers, preferred account, notes                                    | done    | `test_contacts`                        |                                                                          |
| BLF by SUBSCRIBE (free or busy)                                                      | done    | `test_contacts`                        |                                                                          |
| BLF ringing and on a call                                                            | blocked |                                        | The engine does not pass on the dialog state                             |
| SIP messages on the contact, with delivery state                                     | done    | `test_contacts`                        | Cap of 500 per counterpart                                               |
| Messages page: search, unread, open conversation                                     | done    | `test_messages`                        | Unread badge in the sidebar; body as plain text                          |
| Typing notice, both ways (RFC 3994)                                                  | done    | `test_live`, `test_engine`             | Yours can be turned off                                                  |
| Retry an undelivered message                                                         | done    | `test_messages`                        | Resends through the same account                                         |
| Contact ↔ conversation ↔ History (links)                                             | done    | `test_messages`                        | History filters only by the 1st number                                   |
| Import vCard 2.1, 3.0 and 4.0; Google and Outlook CSV                                | done    | `test_contacts`                        | Skips duplicates                                                         |
| Import and export contacts (vCard, CSV, JSON) from a side panel, with examples       | done    | `test_contacts`, `test_transfers`      | Skips duplicates; CSV and JSON keep labels                               |
| Import and export messages (JSON, JSON Lines) from a side panel, with examples       | done    | `test_transfers`                       | Skips duplicates; cap of 500 per counterpart                             |
| History: import and export JSON, JSON Lines and CSV from a side panel, with examples | done    | `test_history_notes`, `test_transfers` | Export follows the filters; import skips duplicates and omits recordings |
| Duplicate contact                                                                    | partial | `test_contacts`                        | Opens the copy without numbers: number is unique                         |
| Voicemail (MWI)                                                                      | partial | `test_contacts` (events)               |                                                                          |
| Ctrl+N and Ctrl+F shortcuts in Contacts                                              | done    | `test_commands`                        | Work on any page                                                         |

## Scripts

| Feature                                                                | State   | Tests             | Limitations                                                                              |
| ---------------------------------------------------------------------- | ------- | ----------------- | ---------------------------------------------------------------------------------------- |
| List with search, filters, pin, active, run, last run                  | done    | `test_automation` |                                                                                          |
| Flow editor in cards: blocks, properties, undo, drag a step to reorder | done    | `test_automation` |                                                                                          |
| Flow zoom: in, out and actual size                                     | done    | `test_automation` | From 50% to 150%                                                                         |
| 26 step types and 11 templates                                         | done    | `test_automation` |                                                                                          |
| Triggers: manual, interval, cron and incoming call                     | done    | `test_automation` | Only with Active on                                                                      |
| "Registration" and "after" triggers (script or startup)                | done    | `test_voice`      | One run at a time, the others wait; chain up to 5                                        |
| Notify and webhook steps                                               | done    | `test_automation` | The webhook fails the step if the response is not 2xx                                    |
| Inputs asked when running                                              | done    | `test_automation` | Numbers in the run dialog are authorized for that run; account starts on the dialpad one |
| Summary by number, charts and CSV                                      | done    | `test_automation` | Includes AMD; updates live while the run is going                                        |
| Import and export script JSON from a side panel, with an example       | done    | `test_transfers`  | Imported script enters with audio paths cleared                                          |
| Compare two runs of a script                                           | done    | `test_automation` | Finished runs only                                                                       |
| Listen (STT) and speak (TTS), in Settings › Voice                      | partial | `test_voice`      | `voz` extra; model and voice are the user's, nothing is downloaded                       |
| Limits and authorized destinations                                     | done    | `test_automation` | Up to 100 calls per run; numbers in the run dialog are authorized for that run           |

## Logs and tools

| Feature                                                                | State   | Tests                            | Limitations                                                        |
| ---------------------------------------------------------------------- | ------- | -------------------------------- | ------------------------------------------------------------------ |
| Logs: All, Errors, SIP, RTP, DTMF; search; account; pause; copy; clear | done    | `test_logs`                      | Last 500 lines on screen                                           |
| Logs: export the filtered lines as JSON, JSON Lines or CSV             | done    | `test_transfers`                 | Always redacted; no credentials                                    |
| Full SIP message, probable cause, View the call                        | done    | `test_logs`                      |                                                                    |
| Logs: PJSIP errors and warnings (origin `pjsip`)                       | done    | `test_logs`                      | Only levels 1 and 2; this is where a refused TLS certificate shows |
| Logs: AMD                                                              | blocked |                                  | The engine does not deliver it                                     |
| Logs: scrolling up pauses                                              | blocked |                                  | Ardor does not report scrolling                                    |
| Standalone OPTIONS, with the messages sent and received                | done    | `test_tools`                     | Results only in memory                                             |
| Calculators: bandwidth per codec; trunks for a load (Erlang B)         | done    | `test_tools`                     |                                                                    |
| URI and address header inspector                                       | done    | `test_tools`                     |                                                                    |
| Message check: headers, NAT, refusal, SDP answer against its offer     | done    | `test_check`                     | In the trace, an OPTIONS and a call                                |
| SIP code reference                                                     | done    | `test_tools`                     |                                                                    |
| Dial plan tester                                                       | done    | `test_tools`                     |                                                                    |
| DNS A/AAAA, SRV and TCP test                                           | done    | `test_tools`                     | No SRV on Windows                                                  |
| TLS test: certificate, validity, why it was refused                    | partial | `test_tools`                     | A refused certificate shows the reason, not its fields             |
| STUN test: the address seen from outside                               | done    | `test_tools`                     | IPv4; does not test whether the RTP port answers                   |
| SIP ALG test: an OPTIONS and what came back changed                    | done    | `test_tools`                     | UDP, IPv4; an ALG that undoes its change does not show             |
| MTU test: the largest packet that reaches the server                   | done    | `test_tools`                     | UDP; up to 1500 bytes, on the way out                              |
| Calculators: MOS (E-model), SIP timers, digest, subnet, codec table    | done    | `test_tools`                     | MOS is an estimate, for five codecs                                |
| Trace from outside: pasted text, `.pcap` or `.pcapng`, as a ladder     | done    | `test_diagnostics`, `test_tools` | UDP and TCP, IPv4 and IPv6; IP fragments joined; no TLS            |
| SIP-I: ISUP in a trace, and its check against the SIP                  | done    | `test_sipi`                      | ITU-T Q.763 from a `.pcap` or hexadecimal text; ANSI only by name  |
| Size of each message, and a warning above the MTU                      | done    | `test_size`                      | Over UDP; assumes an MTU of 1500                                   |
| Compare two calls side by side                                         | done    | `test_diagnostics`               | Two calls from history, or two traces                              |
| RTP of a `.pcap`: loss, jitter and longest gap                         | done    | `test_diagnostics`               | RTP over UDP                                                       |
| Dialog and Timing tabs: who each side is, how long each step took      | done    | `test_diagnostics`, `test_tools` | In a call and in a trace                                           |
| SDP offer beside its answer                                            | done    | `test_diagnostics`               | Audio only                                                         |
| Call package in a `.zip`                                               | done    | `test_diagnostics`               | SIP only in the `.pcap`; log of this session only                  |
| Rewritten SIP (SIP ALG) warning                                        | done    | `test_diagnostics`               | From the Via of the answers                                        |
| Findings in a call                                                     | done    | `test_diagnostics`               |                                                                    |
| Export a call as a SIPp scenario                                       | partial | `test_diagnostics`               | The side that sent only                                            |
| NAT diagnosis                                                          | partial |                                  | Needs a saved STUN server                                          |
| Editor for arbitrary SIP messages                                      | missing |                                  | Out of scope: risk of abuse                                        |

## Settings

| Feature                                                                                             | State | Tests                                            | Limitations                                                                                |
| --------------------------------------------------------------------------------------------------- | ----- | ------------------------------------------------ | ------------------------------------------------------------------------------------------ |
| Variables with environments and secrets in the vault                                                | done  | `test_settings`                                  | No `${env.X}`; Environment card and table with inline values                               |
| Network and NAT: ports, interface, transport, User-Agent, STUN, public IP                           | done  | `test_settings`, `test_engine`                   | Changing restarts the engine                                                               |
| Recording: when, folder, name, retention                                                            | done  | `test_settings`                                  |                                                                                            |
| Webhooks with HMAC-SHA256                                                                           | done  | `test_settings`                                  |                                                                                            |
| Appearance: theme, color, radius, scale, width                                                      | done  | `test_settings`                                  |                                                                                            |
| Export and import the configuration as .zip (TOML); edit `config.toml` in the app or in another one | done  | `test_bundle`, `test_settings`, `test_transfers` | Merges by id, deletes nothing, copy made first; `logs.jsonl` carries redacted session logs |
| Passwords encrypted in the .zip                                                                     | done  | `test_bundle`, `test_settings`                   | Only the ones missing on the other machine are filled in                                   |

## Platform

| Feature                                                                                      | State   | Tests                             | Limitations                                                                                                                  |
| -------------------------------------------------------------------------------------------- | ------- | --------------------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Menu, collapsible bar, Ctrl+K, shortcuts                                                     | done    | `test_desk`, visual               |                                                                                                                              |
| Palette: pages, Settings sections, active call                                               | done    | `test_commands`                   | What is typed without matching a command becomes "Call <text>" (the same path as the dialer)                                 |
| Call shortcuts: answer, hang up, mute, hold, transfer, redial                                | done    | `test_commands`                   | Act on the active call; without a call, nothing                                                                              |
| Menus: File, View, Call, Help; About; Reconnect accounts                                     | done    | `test_commands`                   | Full screen and Always on top only in the app window                                                                         |
| Window in Settings › General: start with the system, minimized, close to tray, always on top | partial | `test_home_cards`, `test_desktop` | macOS does not; close to tray only with the tray active                                                                      |
| Zoom (Ctrl+=, Ctrl+-, Ctrl+0)                                                                | done    | `test_commands`                   | Steps through the scales of the Appearance panel: 90, 100, 110, 125                                                          |
| Languages: mechanism and catalogs                                                            | partial | `test_i18n`                       | English is the default; Ardor's fixed texts (palette footer, base colors) still in English in pt-BR; applies on next startup |
| Single instance                                                                              | done    | `test_units`                      |                                                                                                                              |
| `sip:` and `tel:` from the command line                                                      | done    | `test_units`, `test_diagnostics`  | Only fills the dialer                                                                                                        |
| Passwords in the system vault                                                                | done    | `test_app`, `test_units`          |                                                                                                                              |
| Global shortcuts: answer, hang up, show the window (Settings > General)                      | partial | `test_desktop`                    | Off by default; not on Wayland; uses pynput                                                                                  |
| Optional AI                                                                                  | missing |                                   | RFC 0002, draft                                                                                                              |
| Release by tag (`publish` workflow)                                                          | partial |                                   |                                                                                                                              |
| Windows installer (.msi, Briefcase)                                                          | partial |                                   | Not code-signed (SmartScreen warns)                                                                                          |
| Portable Windows .zip                                                                        | partial |                                   | Not code-signed                                                                                                              |
| macOS app (.dmg, Briefcase)                                                                  | partial | `test_microphone`                 | Apple silicon only; not signed by Apple (Gatekeeper warns)                                                                   |
| New version notice, "Check now" and Help > Check for updates                                 | done    | `test_updates`                    | Notice on by default; only notifies and opens the page, does not install                                                     |
| Linux AppImage (`packaging/appimage.sh`)                                                     | partial |                                   |                                                                                                                              |
| AUR                                                                                          | missing |                                   |                                                                                                                              |
