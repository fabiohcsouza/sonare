# Changelog

## Unreleased

- Tooling: tach (module boundaries), vulture (dead code), xenon (complexity) and semgrep join the checks;
  functions over complexity 10 were simplified, and Windows helper subprocess calls pass the executable
  explicitly. CI actions use their current major versions.
- Layout: icons and the desktop entry moved to `assets/icons/` and `assets/desktop/`; tutorial scripts and
  lab files to `docs/assets/tutorials/`; the design system is in `DESIGN.md`, and ADRs were unified into
  RFC 0003–0006. Product constraints moved to `docs/architecture.md`, and `docs/specification.md` was
  removed.
- Windows Firewall: the check and **Allow** use the packaged app's real executable (`sys.orig_argv[0]`
  when `sys.executable` is empty), so the alert, UAC prompt and rule target the launcher; **Allow** also
  removes a block rule left for Sonare, and the alert clears when Windows changes the rule.

## 0.0.53

- Scripts: numbers in the run dialog's number fields are authorized for that run, without adding
  them to **Authorized destinations**; automatic runs still dial only the list. The run dialog has
  an **Account** select that starts with the dialpad account.
- Scripts: **Summary** updates live while a run is going (MOS, RTP and AMD as they arrive), and starting
  a manual run opens the run panel on **Summary** (the script opens unless another one has unsaved
  edits); automatic runs do not change the page. **Calls**, **Summary** and the CSV show AMD; a run
  that dials turns AMD on for the account and restores it when it ends.
- Scripts: **Validate RTP** replaces **Validate MOS** and checks loss too, **Validate AMD** is new,
  and **Measure numbers** now measures quality; 11 templates in all.
- Dialer: **Call** stays available while a script runs, so other calls work on the same account; a
  separate **Hang up** button ends the active call, and the keypad no longer sends DTMF to a call
  while a script runs.
- History: the script badge sits inline with the row actions instead of below the call.
- Diagnostics: the RTP report warns when audio goes out and nothing arrives, with firewall and NAT
  advice.
- Windows: Home shows an alert when Windows Firewall may block call audio, with **Allow** (asks for
  administrator permission) when the rule is missing or **Open firewall** when a rule blocks Sonare;
  installation mentions firewall and microphone permissions and troubleshooting the firewall. The
  check uses the real interpreter behind a Python environment and looks only at the active network
  profiles; **Allow** creates the rule for that same interpreter.
- Tools: the SIP ladder **Table** folds wrapped headers under their header and splits multipart SDP
  attributes (`a=rtpmap`, `a=fmtp`).

## 0.0.52

- Accounts: **Import accounts...** opens a side panel with **JSON file...**, **TOML file...** and **From MicroSIP...**,
  plus a JSON example and a TOML example to download; the file picker now opens for accounts, MicroSIP settings and PCAP files.
- Contacts, messages, history and scripts: import and export open side panels with the available formats, a
  downloadable example of each, duplicate skipping and validation; contacts also export CSV and JSON and import JSON,
  messages and history use JSON or JSON Lines, history also exports CSV and scripts export JSON from the open script.
- Accounts: **Export accounts...** opens a side panel and can take the saved passwords encrypted with a passphrase of
  at least 12 characters; off, it writes plain JSON without passwords. Importing an encrypted file asks for the
  passphrase, or brings the accounts without passwords.
- Accounts: the editor keeps Monitor with OPTIONS, Do not disturb, Detect who answered (AMD), Busy if on a call,
  SIP-I and the account ID outside Advanced; the password vault switch sits under the password field.
- Accounts: the side list starts narrower, and the divider of every side list stops at the narrowest width that keeps its
  filters whole; the switch and the menu of a row have more space between them.
- Home: in Customize, every edge and corner resizes the card live as you drag; widening or narrowing pushes the cards
  below in place, keeps a chosen height, and double-clicking an edge resets it. The Wide badge is gone.
- Home: card lists align with their search field and keep the same side margin.
- Logs: the download button opens a side panel that exports the filtered lines as JSON, JSON Lines or CSV, always
  without credentials; the redacted lines of the session also travel in the configuration `.zip` (`logs.jsonl`).
- Fixed: the file picker filters for PCAP files and MicroSIP settings use the right syntax.

## 0.0.51

- Accounts: the editor keeps type, name, server, port, user, password, domain, outbound proxy, authentication user,
  display name, description, active and the transport note outside Advanced.
- Accounts: **Import accounts...** accepts TOML too: partial accounts get the default fields and a new id, a written
  password goes into its own secret variable and an empty one creates an empty secret variable; a name already in use
  gets a suffix (`_2`, `_3`...) instead of sharing or overwriting it. `[accounts.<name>]` uses the table name as
  label, and `config.toml` accepts an account without id too.
- Accounts: **Import from MicroSIP...** reads `microsip.ini`; its encrypted password is left behind and the account
  waits for its secret variable.
- Fixed: **Register now** while the account is still connecting waits for the REGISTER in flight instead of showing
  `PJSIP_EBUSY`.
- Home: in Customize, the corner grip is larger, shows the resize pointer and has a wider hit area for the height
  and wide card sizes.
- Scripts: a CSV exported on Windows stays one row per line.
- Site: the download page uses the new theme template: install cards per system, verify tabs and the version filled from the latest release.

## 0.0.50

- Dialer: press and hold the delete key to erase the number faster.
- Site: the download page shows uvx, uv tool and cloning the repository as separate ways, with `@latest` on the uv commands.

## 0.0.49

- Sidebar: the support link is named "Sponsor" and opens the GitHub Sponsors page.
- README and About page: a Sponsor link to the GitHub Sponsors page.
- Site: the home has a Download button with an icon next to Get started, the header links to Get started before Download, and the download page shows the commands to run and install Sonare with `uv`, from the source and with the Arch `PKGBUILD`.
- Home: in Customize, a wide card takes a full row while you edit, the columns fill the height so any card can be dragged to the other side, and dropping on a wide card puts the card before or after it.

## 0.0.48

- The demo on the site: the phone button opens the keypad over any screen, with tabs, dock and digits; the phone stays open as you move around, and typed text is kept.
- Home: in Customize, drag a card's corner to set its height, or sideways to make it wide; double-click the corner to undo.
- Sidebar: the simple-phone version links to its repository.
- Settings: a narrower section list.
- Settings and `config.toml`: the save bar is the same as in Accounts, and the editor reaches it.
- The help bubble of an **i** is no longer cut at the edge of a panel.
- The header's palette button has a tooltip, and a code block without a language no longer has an empty band above the text.
- Hints and settings no longer name the engine, and the **i** buttons show the normal pointer.
- The side lists open wider, a long name no longer runs under the row's buttons, and Scripts shows the letters of each name.
- Accounts: each row of the list is shorter, with the switch and the menu on the name's line; the hover of Advanced has rounded corners.
- Messages: an info side panel about the peer of the conversation, with numbers, notes and recent calls.
- Accounts: clicking an account shows its registration state, last result, server, codecs and keep alive beside the list; the pencil edits it.
- Logs: view options in a side panel: columns, wrapping and how many lines are drawn.
- Home: view options in a side panel: column widths, and each card normal, compact or wide.
- With the sidebar closed, the hover on the logo button is centered on the logo.
- History and Scripts: in the closed list, a contact shows their avatar, and a script the letters of its name.
- Contacts: the Monitored card has its own options in a side panel: rows in view, a compact size and busy first.
- Accounts: the save bar stays at the bottom of the form, whatever its height.
- Messages: pin a conversation to the top, mark its contact as favorite from it and filter by favorites.
- Contacts: a star at the top of the open contact marks and unmarks it as favorite.
- Accounts has the same search, Filters button and tabs as History, and the side lists open wide enough for the filters to show whole. The account rows no longer push the list sideways.
- The sidebar has links to GitHub and to support the project.
- Settings > Voice shows the command that installs the voice extra.
- Tools: every tool sits on the same background.
- Fixed: the mouse now highlights the entry under it in Ctrl+K.
- Fixed (Windows, `uv tool install`): pinning Sonare to the taskbar keeps its icon. An icon pinned before has to be
  unpinned and pinned again.
- Pages with a side list (History, Contacts, Messages, Accounts, Scripts, Tools and Settings) share one layout: the
  list in a card at the left, narrow at first. The button at its top collapses it to icons and avatars, with the names
  in tooltips.
- Accounts: Test and Do not disturb are in the row's "…" menu.
- Scripts: pinning to Home moved to the row's "…" menu.
- Fixed: leaving a new account where only the type or the port changed now asks before discarding.
- Fixed: opening Sonare again while it is running (hidden in the tray or minimized) now brings the window back.
- Fixed: opening another script no longer drops unsaved changes without asking.
- The home of the site has a clickable demo of the app, in place of the pictures.
- "Close to tray" and "Check for a new version" are now on by default. Closing the window keeps
  Sonare in the tray; turn either off in Settings > General.
- The logo inside the app is the one of the site, and the site is at <https://sonare.fabiohcsouza.dev/>.
- Ardor 0.0.70: Appearance has a page width option (compact, default or large).
- Windows: a Sonare installed with `uv tool install` adds a Start menu entry, and the new `sonarew`
  command opens it without a console window.

## 0.0.47

- SIP-I: an incoming call rings with ACM in the 180, and the 200 to a BYE or CANCEL and the 487 carry RLC.
- simple-phone 0.1.45.

## 0.0.46

- Ardor 0.0.69: tooltips follow the theme.

## 0.0.45

- Ardor 0.0.68: the outline button is easier to see in the dark theme.

## 0.0.44

- Ardor 0.0.67: cards, tables, lists, menus, dialogs, buttons and fields have no outline.
- The logo in the app is the same bars as the site and the app icon.
- Long account lists come in pages: 5 in the Home card, 10 on the Accounts page.
- New documentation site, with About, Examples, Features and Changelog pages.

## 0.0.43

- Ardor 0.0.65.
- simple-phone 0.1.43: longer SIP messages, audio back after SRTP hold, and no crash on opening with PipeWire.
- A SIP INFO received in a call appears in Logs, with the type and text of its body.
- Account option "SIP-I (ISUP)": calls to a phone number carry ISUP (IAM, ANM, REL) inside SIP.

## 0.0.42

- Check rules: write your own checks for SIP messages, and turn off built-in findings you do not want.
- What you create, edit or read beside the page (variables, webhooks, scripts, run questions, bulk edit,
  export and import, shortcuts) opens in a side panel; short questions and confirmations stay centred.
- History counts the calls in progress, and opening the app no longer warns about contacts followed before their account
  was open.
- Bar charts draw their bars again. Alignment and spacing fixed in the SIP message table and ladder, the Check rules,
  the History filter tabs, Variables and Logs.
- Live call controls are one row of icons, and what is on (mute, hold, recording) is filled.
- Ladder requests are neutral and answers follow their class; the home chart colors SIP codes by class. Small layout
  fixes: the "i" sits beside its title, call numbers fit, and the phone button no longer covers the last row.
- Lighter interface: buttons with a clear icon show only the icon, with its name on hover; explanations moved to an "i"; SIP messages no longer wrap, they scroll sideways.
- The sound of a call in progress is a moving wave: what you send goes up, what you receive goes down, with the codec and
  the time. It stands still when the system asks for less motion.
- The webhook events **Test finished** and **Test failed** are sent when a script ends. They could be chosen, but nothing
  sent them.
- Windows: the notification of an incoming call stays on screen until you answer, decline or the call ends.
- The notification of an incoming call shows who calls as the app does, without `<sip:…>`.
- Tools > Network says in plain words that nothing answers on the port, or that the port does not speak TLS.
- Script templates name their variables in English. Your saved scripts do not change.
- Ardor 0.0.63.

## 0.0.41

- The project moved to <https://github.com/fabiohcsouza/sonare>. The new-version notice asks there.
- Documentation website, in English and Portuguese: <https://sonare.fabiohcsouza.dev/>.

## 0.0.40

- The active tab shows its focus when you move with the keyboard. Ardor 0.0.61 and simple-phone 0.1.39.
- Tools > Trace also takes one SIP message or an SDP, in place of the SDP and Message tools. The ladder and the message
  show as in a call.
- A new Check box, under the message in Trace and in History, points out what is wrong with it and what to do: missing
  or wrong headers, private addresses, what a refusal means, and an SDP answer that does not match its offer. Click a
  problem to see its line; the ladder marks the messages that have one.
- Tools > OPTIONS: click a result to see what was sent and received.
- Tools > Network: one **Test** button runs every test together. Two are new: SIP ALG tells if something on the way
  rewrites SIP, and MTU finds the largest packet that reaches the server without being fragmented.
- Logs is the last page of the menu.
- Tools > URI also takes a whole From, To, Contact or Via, and shows the name, the tag, the branch and what each
  parameter is for.
- A call in History and a trace in Tools have two new tabs. **Dialog** shows who each side is: address, tag, program, what
  it accepts. **Timing** shows how long each step took and which request got no answer. Log is the last tab.
- Tools > Trace also has the SDP and Log tabs, and **RTP**, with the loss, jitter and longest gap of the audio in a
  `.pcap`.
- Tools > Trace reads SIP-I: the ISUP inside the SIP of a `.pcap`, with its numbers, category, charge and cause. The ladder
  shows "INVITE (SDP, IAM)", and Check compares the ISUP with the SIP.
- Each message shows its size in bytes, and Check warns when it is too big for one UDP packet. Trace joins the IP fragments
  of a `.pcap` and says when one is missing.
- **Compare** is now a button of the ended call, and Tools > Trace compares two traces. The table of what
  differs comes first, then both ladders, each with its chosen message below, and
  tabs for the SDP, Dialog, Timing, RTP and Log of both sides.
- **Export** is a button of the ended call, with every format in its menu. They left the "…".
- Exporting a call that has just ended works without picking it in the list again. The `.zip`, the report and the PCAP with audio
  came out empty, or from the call opened before.
- The SIP ladder shows the IP and port each side wants the audio at, and the codecs, under the messages with an SDP and under
  the RTP. The two sides also show the transport.
- History: a button beside the timer of the open call hides the list, to give the call the whole page. Compare hides it by itself.
- Every button with a name that opens a menu has an arrow.
- A received call shows this machine's address on the ladder and in the `.pcap`, no longer the caller's. Compare shows
  the final answer of a call, not the 401 before it.
- DND, Auto and Record on the phone show when they are on.
- Drag the round phone button anywhere. It stays there, and the phone opens beside it.
- A server name that does not exist shows as a failure of the account, no longer as a notice each time Sonare opens.
- Copying a SIP message works before you choose one. An OPTIONS without a body no longer shows "(SDP)" on the ladder.

## 0.0.39

- Without a sound card Sonare still starts: the accounts register and the calls go on without sound. Before, the SIP
  engine stopped.
- Linux: the AppImage also opens on small systems, without the `libxcb-shape` and `libxcb-xkb` libraries.
- Home in a small window: the numbers of Today and the buttons of the alerts fit their cards.
- macOS: an app to download, the `.dmg`, for Apple silicon (M1 or newer). It asks for the microphone, and the log
  says so when macOS denies it. Not signed by Apple: [how to open it](https://sonare.fabiohcsouza.dev/installation/#first-run).
- Linux: with the `gdbus` program missing, the log names the package that brings the buttons of the notifications.
  Ardor 0.0.60.
- Names, numbers and folders show as they are, also with `*`, `[` or `\` in them: `*97*` turned italic.

## 0.0.38

- In a call, in-band and RFC 4733 digits sent close together all arrive. Some were lost before. simple-phone 0.1.38.
- **Call again** in History, the call button of a contact in Home and the contacts of the dialer dial that number. They
  dialed the last number you had called.
- Settings > General > Language shows the language you chose while the old one is still in use.
- Ardor 0.0.58.

## 0.0.37

- Contacts, Messages, Logs, Accounts, Scripts and Settings > Variables: with nothing to show, the message sits on the
  page background, without the gray card, as in History. In Accounts and Scripts it takes the whole page.
- Tools: every tool is in one menu at the left, with the calculators as a group of it. The tabs on top are gone.
- History opens faster: the list draws 60 calls and adds more as it scrolls.
- Enter answers the dialogs that ask for a text, such as New conversation. It used to cancel them.
- Ardor 0.0.55.

## 0.0.36

- Export the configuration: **Take the passwords along** puts the passwords in the `.zip`, encrypted with a passphrase.
  The import asks for the passphrase and fills in the passwords this machine does not have. Off by default.
- Windows: the tray icon is Ardor's.
- Ardor 0.0.53.

## 0.0.35

- Settings > Recording: **Hide the digits typed in the call** replaces each DTMF digit with "x" in the report and the
  `.zip`. It is off by default.
- Narrow window: the Sonare icon is at the top and opens the app menu, and the bottom menu has more room around the
  items.
- History: in a medium window the list or the open call takes the whole page. They used to share it, and the list
  was cut.
- AppImage: it opens on an X11 desktop that lacks the `libxcb-cursor` family of libraries. They now come inside it.
- AppImage: starting with the system and changing the profile open the `.AppImage` file. They used to point at the
  temporary folder it runs from.
- Windows: with "Close to tray" on, closing the window froze Sonare. It now goes to the tray.
- Windows: the global shortcuts work, also with Sonare in the tray or minimized, and the app in focus no longer
  receives those keys. When another app already uses one of them, the notice says so.
- Windows: "Start with the system" now opens the installed app and the portable `.zip`.
- Windows: File > Quit and changing the profile froze Sonare. Both work, with Ardor 0.0.52.
- An account on a port other than 5060, or on TCP or TLS, calls through its own server, port and transport. Calls used
  to go to port 5060 over UDP. An outbound proxy filled in only for this can be removed. simple-phone 0.1.37.

## 0.0.34

- History: the ladder shows every DTMF digit, sent and received, with its method (RFC 4733, SIP INFO or in-band) and
  how long it lasted. Digits sent by a script show too.
- The report and the `.zip` of a call list those digits. A PIN typed during the call goes in them.
- History: **Export as PCAP (with audio)** writes the SIP and the RTP of a call in one file, and Wireshark plays it. Turn
  on "Keep the audio packets of each call" in Settings > Recording first. It is off by default and keeps the last 5
  calls in memory until Sonare quits.
- simple-phone 0.1.36. A sound playing in a call goes on after a hold, and the audio comes back when both sides had
  held the call.
- Ardor 0.0.51. On Linux the notifications are Ardor's too, with Answer and Decline.
- History: clearing old calls also drops their audio packets from memory.

## 0.0.33

- Narrow window: Sonare works down to 360 px wide. Below 768 px the menu goes to the bottom: Home, History, Phone,
  Contacts and More, which has the profile and the other pages.
- Narrow window: the phone takes the whole screen. A ringing call or another page shows in front of it.
- Phone: during a call it shows who the call is with and its state. A click opens the call.
- Narrow window: History shows the list or the open call, one at a time.
- Ardor 0.0.50. On Linux the tray is Ardor's, and installing no longer needs the cairo and GObject libraries.
- The notification of a ringing call leaves the screen when Sonare quits.
- Linux: Do not disturb in the tray is disabled while no account is active.
- The card of a ringing call stays in sight when the page is scrolled, also with more than one ringing.
- History: a long name in the row of the current call no longer runs under its state.

## 0.0.32

- Scripts: the CSV of a run follows the interface language, columns and number format. In English it now has
  commas between columns and a decimal point; in Portuguese it stays with `;` and a decimal comma.
- Scripts: that file is now named `sonare-run-N.csv`, and its result column says Answered or Not answered.
- Scripts: the sample text of the Speak step follows the interface language.
- Scripts: text that comes from the network no longer becomes a formula in that CSV.
- Settings: the message for a STUN server that does not respond shows in English when the interface is in
  English.

## 0.0.31

- Ardor 0.0.48. Menus longer than the window scroll, so their last items can be reached. Text longer than its
  table column ends in "…".
- Windows: the installer and the portable zip no longer carry Qt, which Sonare does not use there.
- Tools > Codes: "Probable cause" shows in English when the interface is in English.
- README: a Tools section.

## 0.0.30

- Sonare is on PyPI: `uvx sonare` runs it, `uv tool install sonare` installs it.
- Tools > Calculators: one calculator at a time, picked from a list at the left. Each has a **Calculate**
  button, and Enter works too.
- Notifications show the Sonare icon, not the Python one. The tray uses the same icon.
- New pictures in the README and the docs.

## 0.0.29

- Ardor 0.0.46. The menu bar, the sidebar with the Sonare menu, the content panel and the status bar are now
  Ardor's own. Everything stays in the same place.

## 0.0.28

- Calls: **Play audio** sends a WAV to the other side during a call, and **Stop audio** ends it.
- Calls: new **Text** tab for real-time text (RTT). What the other side types shows as it is typed, and
  you can answer. Turn on Real-time text in the account.
- Messages: a conversation shows "typing…" while the other side writes, and tells the other side when you
  write. Turn yours off in Settings > General.
- Scripts: new **Compare** tab on a run. Choose another run of the script and see what changed in the
  result, the quality and the steps.
- Settings > Audio: **Simulate packet loss** throws away part of the audio received or sent, to hear a bad
  network. A warning stays in the header while it is on.
- Settings > config.toml: the editor colours the text and suggests tables, options and their values as you
  type, or with Ctrl+Space.
- Home: the button of the "Do not disturb is on" alert said "Hang up". It now says "Turn off".
- Security: the SIP trace, its copies and exports, and the logs now also hide SRTP keys, the ICE password
  and an authentication answer inside a log line. Before, they kept them. If you shared a report, a .zip
  or a .pcap of a call, check it for `a=crypto` and `a=ice-pwd`.
- Measured values (MOS, jitter, loss, times) follow the language of the app: 4.20 in English, 4,20 in
  Portuguese.
- Ardor 0.0.45.

## 0.0.27

- Every page has a title at the top, with its actions beside it. Table rows answer to the mouse, and the
  keypad digits show their letters.
- Accounts: a new account asks for server, user and password. The rest is under **Advanced**, which says
  how many options you changed.
- Recordings keep each side on its own channel. In History, the player draws one track per side: click to
  jump, mute the side you want.
- History: during a call, bars show how loud each side is, and **Volume** is beside them. Account, period
  and direction moved into **Filters**. The list can be saved as a CSV.
- Settings: edit **config.toml** inside Sonare. Errors are marked on the line, and saving asks first and
  keeps a copy.
- Attended transfer: the call a transfer starts now shows in Sonare, on both sides, with its ladder
  and Hang up. It does not ring, because it arrives already answered.
- Accounts: a TLS connection that is refused shows the reason in the account, like an invalid
  certificate, instead of only 503.
- simple-phone 0.1.35.

## 0.0.26

- History: new **Compare** tab on an ended call. Choose another call and see both ladders side by
  side, with a table of what differs.
- History: new **SDP** tab. Each offer beside its answer: codecs, packet time, direction, address,
  port and protocol, with what changed standing out.
- History: **Export all in a .zip** puts the summary, ladder, SIP messages, `.pcap`, log and report of
  a call in one file, without credentials.
- History: the Log tab of a call warns when something on the way rewrites SIP, like the SIP ALG of a
  router.
- Tools > Trace: opens `.pcapng` too, and reads SIP over TCP and over IPv6.

## 0.0.25

- History: an ended call exports its SIP messages as a `.pcap` that Wireshark opens. It holds what
  Sonare saw, without credentials; it is not a network capture.
- History: the Log tab of a call lists what stands out: retransmissions, a private address in the SDP
  sent to a public peer, repeated authentication, the refusal, a slow start of ringing.
- History: an ended call exports as a SIPp scenario.
- Tools: new **Trace** tab. Paste SIP messages from sngrep, ngrep or an Asterisk log, or open a
  `.pcap`, and see the ladder.
- Tools > Network: **Test TLS** (the certificate, or why it was refused) and **Test NAT** (how a STUN
  server sees this machine).
- Tools > Calculators: MOS for a delay, jitter and loss; SIP timers; digest response; subnet; a
  table of all codecs.
- Accounts: the SRTP help says it needs TLS transport. Without TLS the call is refused.
- Ardor 0.0.43.
- `packaging/aur/PKGBUILD` for an AUR package that installs the AppImage.

## 0.0.24

- Accounts: two new options, off by default. **Detect who answered (AMD)** writes the verdict of a
  made call to Logs; **Real-time text (RTT)** offers a text stream and shows what arrived in Logs
  when the call ends.
- The Windows installer's last page offers to open Sonare.

## 0.0.23

- Scripts: drag a step card onto another to reorder the flow.
- Fixed: on a Linux without a display Sonare ends with a message that points to `--web`, instead
  of crashing; with `QT_QPA_PLATFORM=offscreen` the window no longer traps.
- The tray turns off quietly when there is no display.
- Fixed: quitting printed a traceback from the tray library on Linux.

## 0.0.22

- Fixed: switching profile reopens Sonare with the same command-line options (`--web`, `--port`).
- Fixed: giving a value to a secret variable registers again the accounts whose password is it.
- Accounts: each row checkbox has a name for screen readers.

## 0.0.21

- Ardor 0.0.42 and simple-phone 0.1.34.

## 0.0.20

- Ardor 0.0.41. The "MOS by day" chart on Home shows the values on the Y axis.

## 0.0.19

- The app name in the sidebar shows a small arrows icon: it opens the menu.
- Docs: notes about what was not tested are gone; open tasks are in the issues.

## 0.0.18

- The dependency audit ignores CVE-2026-137940 (Pillow `ImageMath`): no fixed Pillow exists and
  Sonare does not use that function. It stopped the 0.0.17 release.

## 0.0.17 · tagged, no release (the audit failed)

- Fixed: hovering the app name in the sidebar highlighted only part of it.
- simple-phone 0.1.33, the version the 0.0.16 packages already carried.
- The AppImage and the Windows packages install the locked versions, the ones the tests ran on.

## 0.0.16

- Profiles: separate sets of accounts, contacts, settings, history and recordings, switched from
  the app-name menu. Passwords in the system vault are kept apart per profile.
- History: a long address is cut instead of running over the time.
- README pictures with accounts and data, dark first.
- Ardor 0.0.40: the window and the taskbar show the Sonare icon; numbers follow the interface
  language; closing the window no longer hangs when a message was on its way to the page.

## 0.0.15

- Home: the statistics are cards like the others (success and quality, final SIP codes, MOS by
  day), in the same drag and drop; MOS by account and by destination come in through Add. One
  period switch at the top applies to all of them.
- Fixed: dragging a Home card could leave it duplicated or in the wrong column.
- The app name in the sidebar opens a menu with the everyday commands. Quit is red.
- Fixed: a test that depended on the Python version stopped the 0.0.14 release.
- simple-phone 0.1.32.

## 0.0.14 · tagged, no release (a test failed on Python 3.14)

- Phone keypad: flat keys without borders, larger; keys and the round button grow under the pointer.
- Home and Dashboard are one page: the statistics sit under the Home cards.
- Accounts: import files with no id or no password (a `${NAME_PASSWORD}` secret variable is created
  to fill later); edit several accounts at once.
- Settings: Export, Import and Open config.toml at the bottom of the section list; a new Variables
  page; "Check now" for a new version.
- Tools › Calculators: bandwidth per codec and trunks for a load (Erlang B).
- Global shortcuts (off by default): answer, hang up and show the window from any app.
- Linux AppImage and a portable Windows zip in each release.
- Quit no longer freezes the window while the SIP engine stops.
- Rows, tabs and menu entries underline under the pointer and dip when pressed.
- Fixed: "Accounts ready" counted only registered accounts; MOS by account and by destination
  showed an empty card; Settings › Voice asked to install an extra that was already installed.

## 0.0.13

The first release with files: Windows installer (.msi), wheel and sdist.

- Documentation in English first, with screenshots in the README; the Portuguese one lives in
  `docs/pt-BR/`.
- The direct account's label follows the interface language (it showed in Portuguese under English).
- An accounts file nested too deep is refused on any Python build.
- The `publish` workflow builds on GitHub: system libraries for the check, the license file and
  one source-only dependency for the installer.

## 0.0.12 · tagged, no release (the workflow failed)

- New version notice, off by default (Settings › General): shows on Home and opens the release page.
- Windows installer (.msi) and a GitHub release for each `vX.Y.Z` tag (`publish` workflow).
- Dashboard in the side menu (success rate, MOS, charts by period).
- Logs shows the PJSIP errors and warnings; a refused TLS certificate shows with its cause.
- Settings › Network only offers the transports the installed simple-phone supports.
- pt-BR: right gender and number ("Todas as chamadas", "Todos os scripts", account "Desligada").
- simple-phone 0.1.31: new SIP engine (PJSIP 2.18, since 0.1.30); nothing changes in how Sonare is used.
- The `voz` extra installs on any Python; on 3.15 it comes without the voice engines, until ONNX Runtime
  publishes the wheel.
- Tools › Engine shows the transports in the build. The documentation said there was no TLS; there is.
- simple-phone 0.1.29: closing and reopening the same account quickly works directly; the Sonare
  workaround is gone.

## 0.0.11

- English code: interface texts, comments, docstrings, logs and technical errors. Portuguese became the
  `locale/pt-BR` catalog.
- `t(text, ctx=...)`: the same English with different translations ("Missed" on a badge, "Missed" in the
  total; "Call" as a noun and as a verb).
- Logs, technical errors and engine command names always in English, whatever the screen language
  (origins: account, call, register, command, ringtone, recording).
- Scripts: Notify steps (system notification) and Webhook (POST with JSON, signed with HMAC when there is
  a secret; the step fails if the response is not 2xx).
- Home: in Customize, cards are dragged between columns, in place of the arrows.
- Narrow SIP ladder: the arrow shows only the method (the address stays in the message), no cut text.
- Scripts: the Registration trigger shows the account name, not the id.
- Contacts: the Monitored card shows a dot with the state, without repeating the number and without
  breaking the line.
- History in a narrow window: the SIP ladder and the message, one under the other, have their own height
  and the detail scrolls, instead of both being squeezed into the same height.
- simple-phone 0.1.28: changing codecs takes effect from the next call, without reconnecting or dropping
  calls; PDD and "Ended by" come from simple-phone (correct even between two accounts of the same app) and
  are kept in the history; each account's RTP range is the one from simple-phone.

## 0.0.10 · unreleased

- Ardor 0.0.36: unread count in Messages in the side bar, Close to tray, recording playing on its own page,
  SIP messages as plain text, full name on hover.
- simple-phone 0.1.26: saving, hanging up or removing an account closes only that one; the calls of the
  other accounts continue.

## 0.0.9 · unreleased

- Ardor 0.0.32 (`pyardor`): Ctrl+K calls what was typed, menu items with keys, Open folder (recordings and
  data), alerts at the bottom center, dividers that stack on their own, fixed phone with saved width, Logs
  pause when scrolling up, Appearance panel translated.
- English is the default language; Portuguese stays in Settings.
- Old calls through the direct account show the label in the current language.

## 0.0.8 · unreleased

- Contacts and Messages: same list header, search and Unread filter in Messages, unread count, bubbles on
  both sides with day and time, undelivered message with its reason and Try again, links between contact,
  conversation and History.
- Fixes: wrong sending account, unread counted in the open conversation, deleted conversation that stayed
  open, contact with a number without a host treated as unknown.
- Narrow window: the open panel fills the height, no double frame in the conversation.

## 0.0.7 · unreleased

- Scripts: Speak (TTS) and Listen (STT, with "must contain") steps, Registration and After triggers.
- Settings › Voice: Piper voice, Whisper model and language; nothing is downloaded on its own.
- Optional `voz` extra (`simple-phone[stt,tts]`).
- Tray on Linux only with AppIndicator.

## 0.0.6 · unreleased

- Recording: player with play, pause, stop and position.
- Call: PDD and "Ended by" in the strip, in the report and in the summary.
- Home: Alerts, Quality and Mode cards.
- Settings › General: start with the system (Linux and Windows), start minimized, always on top saved.
- History: direction filter with "Both", no cut text.

## 0.0.5 · unreleased

- History: notes and tags per call (they enter the search), Scripts filter, period (Today, Yesterday, 7 and
  30 days, dates), clear by age and Copy summary.
- Call shortcuts (Ctrl+Enter, Ctrl+E, Ctrl+M, Ctrl+H, Ctrl+T, Ctrl+Shift+R, Ctrl+N, Ctrl+F), Shortcuts list
  taken from the real keys.
- Ctrl+K: Call a number, live call commands and Settings sections.
- Menus: New contact and script, Import contacts, Reconnect accounts, zoom, full screen, always on top,
  complete Call menu and About Sonare.
- Tray on Wayland through PyGObject (needs the system AppIndicator).

## 0.0.4 · unreleased

- Header: Do not disturb bell on all accounts (shows how many are on), light/dark and theme in separate
  buttons.
- Call: when calling or answering, History opens on the call with the ladder; Call becomes Hang up.
- Dividers that can be dragged in Contacts, History, Messages, Logs and between the ladder and the SIP
  message; the size is kept. The fixed phone on the side widens by dragging the corner.
- History: SIP message with highlighting (start line, headers, SDP), aligned avatar and margins, ended call
  with only the buttons that work.
- Accounts: codecs in the editor, DTMF method (RFC 4733, SIP INFO, in-band), call ringtone (default, silent
  or WAV), answer after N seconds. Saving an open account no longer fails.
- Incoming call: decline with 486 or 480, early media (183), key tones, system notification with Answer and
  Decline, tray icon (Open, Do not disturb, Quit).
- Export and import everything in a single file, with `config.toml`, contacts and scripts; validates first,
  makes a safety copy and carries no passwords. Also in the File menu.
- Scripts: templates only in New script. Messages, Logs and Tools with the same header as the other pages.
  Alerts at the bottom, in the center, without covering buttons.
- Language: the one chosen in Settings wins over `SONARE_LANG`; when changed, the app offers to close.

## 0.0.3 · unreleased

- History: ladder and SIP message side by side (one under the other in a narrow card), message in Table or
  Raw with copy, RTP and DTMF lines, call buttons always visible, record in sight and an RTP report that does
  not squeeze in a narrow window.
- Phone: DND, Auto and Record below Call, message button, fixed mode on the side and timer in the header.
- Appearance: the theme button opens the panel with mode, base color, accent, radius, scale and animations.
- Home: Customize (order, column and hidden cards), contact name in recents, state and outgoing account on
  the accounts card, Ctrl+1…9 switches the outgoing account.
- Quit in the File menu, in search and in Ctrl+Q; asks first if there is a call.
- Settings, account editor and script editor: save bar always visible.
- Contacts, Accounts, Scripts and Logs: screens that do not break in a narrow window; denser logs, with copy
  and "See the call"; zoom in the script editor.
- Flat buttons and fields across the whole app.

## 0.0.2 · unreleased

- Home: Keep alive tab with state, latency, OPTIONS history, OPTIONS now button and per-account monitor
  switch.

## 0.0.1 · unreleased

First version.

- SIP accounts: Registration, By IP and Local, several at the same time; direct call by IP or URI; dial plan,
  dialing rules, extra headers, keep alive, OPTIONS test, duplicate, import and export without passwords.
- Calls: floating phone, answer, decline, hold, mute, DTMF, blind and assisted transfer, conference,
  recording, gain and device choice.
- History in SQLite with the signaling and RTP statistics of each call: SIP ladder, log and RTP report next
  to the list.
- Contacts (CSV and vCard) with BLF, SIP messages and calls per contact; Messages page.
- Test scripts with a flow editor, templates, triggers, inputs and summary.
- Logs with likely cause, tools and dashboard.
- Settings by section: variables, audio, network and NAT, recording, webhooks (HMAC-SHA256), appearance;
  configuration exported as .zip without passwords.
- Languages: Portuguese in the code and translation catalogs per folder.
- Passwords in the system keyring; nothing leaves the computer without the user asking.
- Only one window per user; `sonare sip:...` and `tel:...` fill in the dialer.
