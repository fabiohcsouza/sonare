# User guide

Many buttons show only an icon: rest the pointer on one (or reach it with Tab) to see its name, the one in bold
in this guide. The "i" beside a title or a field explains it. SIP messages never wrap: scroll sideways.

## Home

The day's summary: calls, answered, missed, failed, time on the line, average MOS. Also the pinned scripts,
recent calls, accounts and contacts. Clicking an account selects it for the next calls.

The statistics are cards too: success and quality, final SIP codes and MOS by day, with one period switch at the top. **Customize** drags any card and **Add** brings in the ones left out (MOS by account, MOS by destination). **View options** sets the column widths and makes each card normal, compact or wide. The app name in the sidebar opens a menu with the everyday commands.

## Profiles

A profile is a separate set of accounts, contacts, settings, history and recordings: one for work,
one for a test lab. **Profile** in the app-name menu lists them; **New profile** creates one.
Changing profile closes Sonare and opens it again on the other, so hang up first. The language is
the same for all of them. The default profile is the data folder itself; the others are in
`profiles/<name>` inside it. There is no delete in the app: remove the folder.

- **Keep alive** tab: each account's state, latency and last 30 OPTIONS. It sends an OPTIONS right away and
  turns on the monitor.

**Customize** drags each card to another position or column, and hides or shows it. Drag any edge or corner so the card follows the pointer: the top and bottom edges set its height, and the sides or corners also switch between wide and normal, pushing the cards below down while you pull; double-click an edge or corner to undo. Three cards show what
needs attention:

- **Alerts**: real problems only, each with the button that fixes it: engine stopped (Reconnect); accounts with
  a failure or no registration (opens Accounts, filtered); recordings folder not writable or under 1 GiB free
  (opens Settings › Recording); Windows Firewall may block call audio (Allow, which asks for administrator
  permission, or Open firewall when a rule blocks Sonare); Do not disturb on (Turn off). With no problems it shows
  "All good".
- **Quality**: for answered calls in the last 24 hours or 7 days, the average MOS, received jitter and loss (from
  each call's saved RTP), how many fell below the MOS alert in Settings › General (3.5 if off), and the best and
  worst codec by MOS. "—" when there is no measurement. The worst codec appears only with two or more codecs.
- **Mode**: Do not disturb and Auto answer (of the outgoing account), Record all calls, and Do not disturb on all
  accounts (the same as the bell in the header). The first two are off on the direct call, which has no account.

## Narrow window

Below 768 px wide the menu is at the bottom: **Home**, **History**, **Phone**, **Contacts** and **More**. More has the
profile, Messages, Accounts, Scripts, Tools, Logs and Settings. Phone opens the dialer over the whole page; tap it
again to close. The Sonare icon at the top opens the app menu.

## Phone

The round button in the corner (Ctrl+D) opens the dialer. Choose where to call from ("Direct" or an account),
type the number or URI, and press Enter. The Contacts tab calls with one click. Ctrl+R repeats the last call.
During a call the dialer shows who it is with; click there to open the call.
While a script runs, **Call** stays available, so you can make other calls on the same account. **Hang up** is a
separate button and ends the active call; the dialer keypad types the number without sending DTMF while a script
runs.

An incoming call appears on any screen with **Answer** and **Decline**. The arrow next to Decline picks the code:
Busy (486) or Unavailable (480). The account's ringtone (Accounts > edit > Features) repeats while the call rings,
until you answer, decline, or the caller gives up. It does not ring with Do not disturb, with auto answer right
away, or with the ringtone set to Silent.

"Key tones" is on by default (turn it off in Settings > Audio). Each dialer key then plays its DTMF tone right away.
Press and hold the delete key to erase the number faster.
"Early media (183)" lets the caller be heard before you answer.

## History

On the left, the list. Search by number, Call-ID, account, note or tag. Tabs: All, Missed, Failures and Scripts (calls
a script dialed, with a "script" badge inline with the row actions). **Filters** holds account, period and direction, and says how many
are on. Period: All (the default), Today, Yesterday, 7 days, 30 days (these count today), or "Dates…" for a start and
end. Calls in progress stay at the top. The download icon opens a side panel that exports the filtered calls as JSON, JSON Lines or CSV; the upload icon imports calls from JSON or JSON Lines and skips duplicates. Both panels offer a downloadable example of each format.

On the right, the chosen call: timer, codec, MOS, jitter, RTT, loss, PDD and "Ended by". During the call, a wave draws the sound of the last seconds, the
microphone above the line and the other side below. The controls are one row of icons, with the name and the shortcut on
hover: Mute, Hold, Keypad, Transfer, Record, Play audio, **Volume** (how loud each side is), "…" and, at the end, Hang up.
One that is on is filled and its name says what a click does: Unmute, Resume, Stop recording. In the ladder, requests are
neutral and each answer has the color of its class; only errors are red. Tabs: Ladder SIP, SDP, Dialog, Timing, RTP report, Notes, Text and Log. An ended call has "Compare", "Export", "Call again" and its
recording, if there is one. "Export" saves a `.zip` with everything, the ladder, the SIP messages, a `.pcap` and the report, all without
credentials. The `.pcap` opens in Wireshark and holds only the SIP messages Sonare saw, not the audio.
For a file with the audio too, turn on "Keep the audio packets of each call" in Settings > Recording before the call.
Then "Export" in the last 5 ended calls has **Export as PCAP (with audio)**. Whoever opens that file can hear the call,
even one that used SRTP. The packets stay in memory until Sonare quits.
Under each message with an SDP, and under the RTP, the ladder shows the IP and port each side wants the audio at, and the
codecs. They come from the SDP: behind NAT the packets may use another address.
The button at the top of the list collapses it to icons, to give the call more room; Compare collapses it by itself.
When a call sends RTP and receives none, the **RTP report** warns of one-way audio and points to Windows Firewall,
NAT or the other side. The ladder also marks each DTMF digit of a call of this session, with its method and duration. The report and the
`.zip` list the digits too, so a PIN typed during the call goes with them. To replace each digit with "x" in both, turn
on "Hide the digits typed in the call" in Settings > Recording.

- **Play audio**: choose a WAV and the other side hears it. **Stop audio** ends it.
- **Text**: real-time text (RTT) of the call. Turn on **Real-time text (RTT)** in the account; the other side needs
  it too. What they type shows letter by letter. Yours leaves when you press Enter. The text is kept only until
  Sonare closes.
- **PDD** (post-dial delay): time from the INVITE sent to the first 180 or 183. Only on calls made. "—" if the call
  did not ring on the other side, or was received.
- **Ended by**: who sent the BYE or CANCEL ("You" or "Other side"). On a declined call, the side the error code came
  from, such as "Other side (486)". Both come from the saved SIP trace. "—" when the trace does not say.
- **Recording**: a player under the numbers, with one track for You and one for the Other side. Click a track to jump to
  that point, and the speaker icon to mute that side. Recordings from before 0.0.27 have a single track. It opens only
  files in the recordings folder (the default one, or the one in Settings › Recording). After a folder change, reopen
  Sonare to play the new ones. In `--web` mode the server does not serve `Range`, so jumping to a point in a very long
  recording may fail.
- **Notes**: up to 4000 characters and up to 20 tags of up to 32 characters, separated by commas. **Save** keeps
  them. Tags show on the list row. Search finds tags and notes.
- **Copy summary** (in "…"): who, account, direction, start, duration, result, codec, MOS, jitter, loss and Call-ID,
  as plain text. Unmeasured values are left out.
- **Clear history** (the trash icon on the list): delete the calls older than 7, 30 or 90 days, or all of them. The
  signaling, RTP, notes and recording of each call leave the computer. There is no backup and no undo.

## Contacts and messages

The Monitored card has its own options: rows in view, a compact size and busy first. In Messages you can pin a conversation to the top; the star there is the contact's favorite. The **i** button of a conversation opens who the peer is: numbers, notes and recent calls.

Contacts have several labeled numbers, favorites, a preferred account and notes. Import vCard, CSV (Google, Outlook
and Sonare's own) or JSON, and export vCard, CSV or JSON from the side panels, with an example of each format to download. "Monitor" shows the extension's state (BLF) when the server reports it. A contact has
Details (numbers, last call, last message, notes), Messages and Calls. The Message button opens the conversation.
"Open in Messages" goes to the Messages page. "View in History" filters History by the contact's number. The tabs
show how many messages are unread.

The Messages page lists all conversations. Search by name, number or text, or use the "Unread" filter. The upload and
download buttons of the header open side panels to import and export messages as JSON or JSON Lines, with examples. Each row shows
the time of the last message and the unread count. The unread count also appears as a badge on the Messages item of
the side bar ("99+" from 100; a dot on the collapsed bar).

Message text is plain: `*`, `#` and backticks show as typed, with no Markdown. These are SIP MESSAGEs, sent outside a
call. Each message shows its time and whether it was delivered. Messages are grouped by day under a label (Today,
Yesterday, the date). Enter sends, and Shift+Enter breaks the line. An undelivered message shows the reason and "Try
again". In a conversation, "View contact" opens the contact. For a number outside the address book, "Save contact"
creates one. In a narrow window, the list or the conversation shows, with an arrow to go back.

"typing…" shows while the other side writes, if their phone reports it. Sonare tells them when you write; turn that off
in Settings › General.

## Accounts

Click an account to see it beside the list: registration state, last result, server, codecs and keep alive. The pencil opens the form. Its "…" menu has Edit, Test and Do not disturb.

The list divider stops at the narrowest width that keeps its filters whole, as on the other pages.

See [user flows](../user-flows.md). **Export accounts...** opens a side panel. It can write plain JSON with no
passwords, or, with "Take the passwords along" on, encrypt the saved passwords in the file with a passphrase of at
least 12 characters; without the passphrase nobody recovers them. The general export in Settings is a different file.

The account form keeps the account itself in one card: type, name, server and port, user and password (with the
"Store the password in the system vault" switch under it), domain, outbound proxy, authentication user, display
name, description, active, the transport note (transport applies to all accounts and changes in Settings > Network
and NAT) and the account ID. A **Features** card keeps Monitor with OPTIONS, Do not disturb, Detect who answered
(AMD), Busy if on a call and SIP-I outside Advanced too. Everything else is under **Advanced**, which says how many
options differ from the default. In Advanced:

- **Codecs**: the same list as Settings > Audio. Drag to reorder. The order applies at once to all accounts, because
  simple-phone accepts codecs only for the whole endpoint, so changing it reconnects. With none chosen, PCMA and PCMU
  apply.
- **DTMF**: how digits are sent on the call: RFC 4733 (the most accepted), SIP INFO, or in-band (tones in the audio).
- **Ringtone**: Sonare's own (generated), Silent, or a WAV file of yours. If the file is missing, Sonare's ringtone applies.
- **Answer after (s)**, 0 to 30: with "Auto answer" on, the call rings for that long, then is answered. If the caller
  gives up first, nothing is answered. 0 answers right away.

On import, an unknown DTMF mode goes back to RFC 4733, and a WAV file that does not exist goes back to Sonare's
ringtone.

**Import accounts...** opens a side panel with **JSON file...**, **TOML file...** and **From MicroSIP...**, plus a
JSON example and a TOML example to download. A Sonare file in JSON or TOML can have one account, `[[accounts]]` or
`[accounts.<name>]` tables; only the fields you want need to be there. Missing fields get their default and an
account with no id gets a new one (the same works for an account without id in `config.toml`). A password written in
the file goes into a secret variable; an empty or missing password creates an empty secret variable, for you to fill
in Settings > Variables. The variable is the file's `${NAME}` or one named after the account (`Alfa Support` becomes
`${ALFA_SUPPORT_PASSWORD}`); if that name is already used, a suffix (`_2`, `_3`...) keeps each account's password
apart. An explicit `${NAME}` keeps its name and value. The import message says how many accounts still wait. A
password typed in the editor can be a `${NAME}` too. When the account opens, a stored password that is exactly one
`${NAME}` is replaced by that variable. A file exported with encrypted passwords asks for its passphrase; leave it
empty to import the accounts without the passwords, or enter it to bring them into their secret variables. The
import refuses a file whose accounts changed after the export.

**Import from MicroSIP...** reads `microsip.ini` (`%APPDATA%\MicroSIP\microsip.ini` on Windows, or beside the
portable program): server with port if present, user, authentication user, domain, outbound proxy, display name,
SRTP and ICE. MicroSIP keeps its password encrypted, so it is not read: the account waits for its secret variable.
Accounts imported from any source come in disabled, without automatic answer and with a new id; check the outbound
proxy warning.

To edit several accounts, tick them in the list (or **Select all** for what the filter shows), then **Edit selected**.
Server, domain, port, password and on/off apply to all of them; an empty field keeps each account's value. The
accounts reconnect as after a single edit.

## Scripts

Step by step, with ready files to import: [Tutorials](../tutorials/index.md) and [script reference](../tutorials/script-reference.md).

Test flows made of steps: call, wait, DTMF, check RTP, check AMD, repeat, and so on. They run by hand, by interval, by
cron, when a call arrives, when an account registers, or after another script. They dial only authorized destinations:
**Authorized destinations**, plus numbers in the run dialog's number fields for that run; automatic runs use only the
list. When a script has inputs, the run dialog has an **Account** select that starts with the dialpad account; a step
that names an account uses it. In the editor, drag a step card onto another to change the order; the trigger stays
first.

### Running

Starting a manual run opens the run panel on **Summary**; the script opens unless another script has unsaved edits, and
automatic runs do not change the page. The summary follows the run live: answered calls, MOS, RTP and AMD as they
arrive. **Calls** has one row per call;
**Summary** and its CSV include AMD. The templates include **Validate RTP**, **Validate AMD** and **Measure numbers**.
A run that dials turns AMD on for the account and restores it when the run ends.

While a script runs, the dialer keeps **Call** available so you can make other calls on the same account; **Hang up**
is a separate button.

### Triggers

| Mode      | When it runs                                                                                                    |
| --------- | --------------------------------------------------------------------------------------------------------------- |
| Register  | Once each time the chosen account (or any one) registers. Renewing the registration does not count              |
| After     | After the named script ends (and passed, unless you turn that off), waiting N seconds                           |

In **After**, an empty script field runs the script after Sonare opens. A script waiting its turn stays in the queue:
only one run goes at a time. A chain of **After** that goes past 5 scripts in a row (A after B, B after A) stops, so a
loop does not run forever.

### Compare runs

Open a run and its **Compare** tab, then choose another run of the same script. The table shows the result, duration,
calls, quality and each step side by side, and the rows that differ stand out.

### Speak and Listen

Steps from the Audio group, for the open call:

- **Speak** says the text (accepts `${variable}`) with the Piper voice chosen in Settings › Voice.
- **Listen** waits up to 60 s for the other side's next speech, transcribes it with Whisper, and stores the text in
  the variable (default `fala`). With **Must contain** (no capitals or accents), the step fails if the phrase does not
  come, or goes to the label set in **If it does not contain, go to**. The heard text appears only in the run log, on
  this computer.

Both need the `voz` extra (from source: `uv sync --extra voz`; installed with uv: `uv tool install --reinstall --python 3.14 "sonare[voz]"`) and a model that **you** downloaded. Sonare never downloads
anything. Without the extra, the steps show the warning "Install Sonare with the voz extra", and the run fails at that
step with the same message. On Python 3.15 the engines have no build yet, so the extra installs none: the warning then
says so ("use Python 3.14").

## Logs and Tools

Walkthroughs: [why a call failed](../tutorials/why-it-failed.md) and [check the network](../tutorials/check-network.md).

- **Logs**: All, Errors, SIP, RTP and DTMF. Search, account filter, pause, copy and clear. The download icon opens a
  side panel that exports the filtered lines as JSON, JSON Lines or CSV, always without credentials. The chosen line shows
  the whole SIP message and the likely cause of the error. **View options** hides columns, wraps long lines and sets how
  many lines are drawn.
- **Tools**: pick one in the menu at the left: OPTIONS, URI, trace, SIP codes, network, dial plan.
- **OPTIONS** (in Tools): click a result to see the message sent and the answer.
- **URI** (in Tools): paste a URI or a whole From, To, Contact or Via line. It shows the name, each part and what each
  parameter is for, such as `tag` and `branch`.
- **Network** (in Tools): **Test** runs everything at once. DNS and TCP; TLS, with the certificate or why it was refused
  (port 5061 when the port is 5060); SIP ALG; MTU; and NAT, how a STUN server sees this machine, when you type one or have
  one in Settings.
- **SIP ALG** (in Network): sends an OPTIONS over UDP to the host and compares what came back. Use a SIP server outside
  your network, on port 5060. A change proves that something on the way, usually the router, rewrites SIP. No change
  does not rule it out.
- **MTU** (in Network): sends OPTIONS of up to 1500 bytes that may not be fragmented, and shows the largest one the server
  answered and the largest SIP message that fits in it over UDP. It measures the way out, not the way back. When nothing
  refuses the larger ones and no answer comes, the network drops them or the server ignores them.
- **Trace** (in Tools): paste a trace from sngrep, ngrep or an Asterisk log, one SIP message or an SDP, or open a `.pcap`
  or `.pcapng` (SIP over UDP or TCP, not TLS), and see the ladder, and what stands out. The **Table** view keeps
  wrapped header lines under their header and shows SDP attributes such as `a=rtpmap` and `a=fmtp`, one per row,
  including multipart SDP. It has the tabs of a call: SDP,
  Dialog, Timing and Log. **RTP** measures the audio of the `.pcap`: packets, loss, jitter and the longest gap. Nothing
  leaves this machine.
- **Check** (under a message in Trace and in the ladder of a call): what is wrong with it and what to do. It looks at the
  headers, `Content-Length`, private addresses, the reason of a refusal, and the SDP answer against its offer. Click a
  problem to see its line. The ladder marks with **!** the messages that have one.
- **Check rules** (the sliders icon beside "Check"): your own checks. A rule says which messages it applies to, where it
  looks (a header, the first line, the SDP or the whole message), the condition, a value (`*` stands for any text), the
  level and an advice. The switch turns a rule off; "…" edits, duplicates and deletes it. To stop seeing a built-in
  finding, use **Do not show this again** on its row. It moves to "Turned off" in Check rules, where you turn it back on.
- **Size** (in the line above a message): its bytes on the network, and how many IP fragments it came in. A `~` means it was
  counted from the text. Over UDP, Check warns above 1300 bytes, where RFC 3261 asks for TCP, and when the message does not fit
  in one packet of 1500. If a fragment after the first is missing from the `.pcap`, the message shows up to the gap and Check says so.
- **SIP-I** (account option): the calls carry ISUP, from the IAM in the INVITE to the RLC.
- **SIP-I** (in Trace): in a `.pcap` with ISUP inside the SIP, the ladder names both, as in "INVITE (SDP, IAM)". The
  message shows the numbers, category, charge and cause of the IAM, ACM, ANM, REL and others, by ITU-T Q.763; of an ANSI
  ISUP, only the name. Check compares the numbers of the IAM with the URI and the `P-Asserted-Identity`, and the cause of the
  REL with the SIP code and the `Reason`. ISUP is binary: pasted text has it only when it is in hexadecimal.
- **Compare** (a button of an ended call in History): choose another call and see a table of what differs (the
  answer, the messages, timings, codecs, media address and headers), then both ladders side by side, each with its
  chosen message below. The tabs show the SDP, Dialog, Timing, RTP or Log of both. In Trace, **Compare** does the same with two traces, pasted or from a `.pcap`.
- **Calculators** (a group in Tools): bandwidth per codec and a table of all codecs, trunks for a load (Erlang B),
  MOS for a given delay, jitter and loss, SIP retransmission timers, the digest response of a 401 or 407, and
  subnets. Fill one and press **Calculate** or Enter.
- **Findings**: the Log tab of a call lists what stands out in it: retransmissions, a private address in the
  SDP sent to a public peer, SIP rewritten on the way (the SIP ALG of a router), repeated authentication, the
  refusal and a slow start of ringing.
- **SDP** (a tab of a call and of a trace): each offer beside its answer, with what changed standing out.
- **Dialog** (a tab of a call and of a trace): who each side is. Address, URI, tag, program, `Contact`, what it accepts,
  the identity it states, who diverted the call and the `X-` headers of the PBX.
- **Timing** (a tab of a call and of a trace): how long the call took to be answered, to ring, to be picked up and to
  get its ACK. Below, each request with its first and final answers and how many times it went again.
- **Export all in a .zip** ("Export", in an ended call): summary, ladder, SIP messages, `.pcap`, report and the
  log lines around the call. Credentials, notes and tags stay out; numbers and addresses stay in. The log is
  there only for calls of this session.
- An ended call also exports as a **SIPp scenario**, a starting point to repeat it outside Sonare.

## Settings

| Section         | What it keeps                                                                                                                                          |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Variables       | `${name}` for numbers, headers, webhooks and scripts; environments; secrets in the keyring                                                             |
| Audio           | Devices, gains, test tone, echo canceller, simulated packet loss, codecs, key tones, early media                                                       |
| Network and NAT | SIP and RTP ports, interface, transport, User-Agent, STUN, public address                                                                              |
| Recording       | When to record, folder, file name, retention (automatic off by default), packet capture                                                                |
| Voice           | Piper `.onnx` voice file (Speak), Whisper model and speech language (Listen)                                                                           |
| Webhooks        | JSON POST signed with HMAC-SHA256 to the registered URLs                                                                                               |
| General         | Language, window (start with the system, minimized, close to tray, always on top), new version, global shortcuts, keep alive, MOS alert, typing notice |
| Appearance      | Theme, base color, accent, radius, scale, page width                                                                                                   |

### Simulate packet loss (Settings › Audio)

Two sliders throw away part of the audio **received** and **sent**, on every call, to hear how a bad network sounds.
Saving reconnects the accounts. While either is above 0, a warning icon stays in the header.

### Variables (Settings › Variables)

The **Environment** card picks the environment in use, or creates one with **New environment**. The table lists each
variable with its name, its value in that environment and its type. Type a value right in the table and it is stored.
In an environment other than Default, an empty value shows the Default one in grey, and that one applies. A secret never shows
its value: the field says "in the keychain" or "not set", and **Set** opens the editor to type it. The row buttons copy
the `${name}` reference, edit (rename, change the value) and delete (asks first). A variable used by an account or a
script says where, and is flagged when it has no value in the environment in use. The search field and the type tabs
narrow the list.

### Window (Settings › General)

These take effect at once, without Save, and are kept on this computer.

- **Start with the system**: on Linux it writes `~/.config/autostart/sonare.desktop` (or under `XDG_CONFIG_HOME`);
  turning it off deletes the file. On Windows it uses the user's Run key. On macOS it does not work yet, and the switch
  stays off.
- **Check for a new version**: on by default. When on, Sonare asks GitHub for the latest version each time it opens.
  A newer one shows a notice on Home with a Download button, which opens the version's page in the browser. Nothing
  installs on its own. **Check now**, beside the switch, asks once even with the switch off, and says in place
  whether you are up to date, a newer version exists or it could not check. Help > Check for updates does the same.
- **Start minimized**: on opening, the window is minimized once.
- **Close to tray**: on by default; closing the window only hides it, and Sonare stays active (calls, registration). It turns on only
  if the tray icon is active. Otherwise the switch stays off and says why. "Open Sonare" in the tray, opening Sonare again, a click on the
  notification, and Answer bring the window back. "Quit" in the tray really closes it.
- **Always on top**: the same item as in the View menu. It is now kept and reapplied on opening.

With "Close to tray" turned off, closing the window quits Sonare. The window closes at once; the SIP engine stops after it.

- **Global shortcuts**: off by default. Ctrl+Alt+A answers, Ctrl+Alt+H hangs up and Ctrl+Alt+S shows the window, from
  any app. Not available on Wayland. On Windows, AltGr counts as Ctrl+Alt: while they are on, AltGr+A, H and S do not
  type a character.

### Export and import the configuration

**Export...** and **Import...** sit at the bottom of the Settings section list. **config.toml** is a section of its own.

**Export...** writes one `.zip` with everything that is configuration:

| File                | Content                                                                                                              |
| ------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `manifest.toml`     | Format, format version, Sonare version, date                                                                         |
| `config.toml`       | Preferences, appearance, language, fixed phone, Home layout, accounts, variables, webhooks                           |
| `contacts.toml`     | Contacts                                                                                                             |
| `scripts/<id>.json` | One script per file, the same JSON as Scripts > Export                                                               |
| `logs.jsonl`        | The redacted log lines of this session, from the export                                                              |

The files are TOML, and you can open and edit them by hand. Account passwords and secret-type variable values stay in
this machine's keyring, and the notice says how many stayed out. To take them, turn on **Take the passwords along** in
the export and type a passphrase of at least 12 characters: they go encrypted in `secrets.enc`. Whoever loses the
passphrase types the passwords again. The recording folder is not exported, since it is a path on this machine.
Logs travel as redacted JSON Lines (`logs.jsonl`): importing adds the lines not already here. History, messages,
recordings and the authorized destinations of scripts are not part of the configuration.

**Import...** reads the `.zip`, validates everything, and shows a summary before writing. You confirm:

- **Merges, does not replace**: items with the same id (account, webhook, script, variable) or the same number
  (contact) are updated. New items come in. Nothing is deleted.
- New accounts, webhooks and scripts come in **off**. An existing one whose server, URL or steps changed also turns
  off, so turn on again the ones you recognize. The on switches and the automatic answer of existing items stay as they
  are here.
- An imported contact does not subscribe to presence or BLF.
- Before writing, Sonare keeps a copy of the current configuration in `backups/` (in the data folder), in the same
  format, and rehearses the write on a copy of the database. A corrupted file, one that is too large, one with a
  suspicious path, one of a newer format, or one with an invalid preference is refused without changing anything. An
  invalid item (an account with a wrong field, for example) is left out and listed in the summary.
- A file with encrypted passwords asks for the passphrase. Empty imports the rest without them. Passwords already on this
  machine stay as they are. If a file of the `.zip` was edited after the export, the passwords do not open.
- `.zip` files of JSON from versions 0.0.x are still accepted.

The imported language takes effect at the next opening.

### Edit config.toml

Settings › **config.toml** (or **Edit config.toml** in the menu under the app name) shows the same `config.toml` as an export, with no passwords and
no secret values. Edit it there and use **Save** or Ctrl+S. A line with an error is marked, and Save waits until it is
fixed. As you type, the editor suggests tables, options and values; Ctrl+Space asks for them.

Saving works like an import: the same checks, the same question and the same backup. What you edited is merged. Deleting
a line deletes nothing, and turning an account on or off happens in Accounts. If a setting changed on another page
meanwhile, **Discard** loads the text again.

**Open in another app** writes the file to the data folder and opens it in your editor. **Reload config.toml** then
reads it back.

## Shortcuts

Ctrl+/ (or Help > Shortcuts) shows this list. Call keys act on the active call: the answered one, otherwise the ringing
one, otherwise the most recent. With no call, they do nothing.

| Shortcut                 | Action                                              |
| ------------------------ | --------------------------------------------------- |
| Ctrl+K                   | Search or call (the command palette)                |
| Ctrl+B                   | Collapse the side bar                               |
| Ctrl+/                   | Show the shortcuts                                  |
| Ctrl+F                   | Search the page (goes to its search field)          |
| Ctrl+N                   | New contact                                         |
| Ctrl+= · Ctrl+- · Ctrl+0 | Zoom in, zoom out and reset the zoom to normal      |
| F11                      | Full screen (app window only)                       |
| Esc                      | Close the window or the search                      |
| Ctrl+Q                   | Quit                                                |
| Ctrl+D                   | Open the phone                                      |
| Ctrl+R, Ctrl+Shift+R     | Repeat the last call                                |
| Ctrl+1…9                 | Choose the outgoing account                         |
| Enter                    | Call the typed number                               |
| Ctrl+Enter               | Answer the ringing call                             |
| Ctrl+E                   | Hang up                                             |
| Ctrl+M                   | Mute                                                |
| Ctrl+H                   | Hold                                                |
| Ctrl+T                   | Transfer (asks for the destination)                 |

The zoom moves through the Appearance panel's scales (90%, 100%, 110%, 125%), and the choice is saved.

## Command palette

Ctrl+K (or the search button in the header) opens the palette. Type to filter, and press Enter to run an item.

- **Go to**: each page and each Settings section (Settings › Audio, Network and NAT, Recording...).
- **Phone**: Call a number..., Open the phone, Redial. During a call, also Answer (if ringing), Hang up, Mute, Hold,
  Keypad and Transfer.
- **Actions**: New account, New contact, New script, import and export, Reconnect accounts, Shortcuts, About Sonare,
  and Quit.

Text typed in the palette that matches no command becomes a "Call <text>" line, the same path as the dialer. You can also
choose **Call a number...**: a dialog asks for the number, extension or SIP URI.

## Menus

- **File**: New account, New contact, New script, Import contacts, import and export of accounts or everything,
  **Reconnect accounts** (restarts the engine with the same preferences; accounts reopen and register again; with a call
  in progress, it asks first because the call drops), Settings, Quit.
- **View**: the pages, side bar, theme, Zoom in, Zoom out, Normal zoom, Full screen, and Always on top (app window only;
  saved).
- **Call**: Open the phone, Repeat the last, See the calls, Answer, Hang up, Mute, Hold, Keypad (opens the dialer on the
  keys) and Transfer. The call items are off with no call. Also the Do not disturb, Auto answer and Record modes (the
  first two apply to the outgoing account).
- **Help**: Shortcuts, **Check for updates** (opens Settings > General and asks once) and **About Sonare**, with the versions of Sonare and simple-phone, Python, the system, and the
  data folder.
