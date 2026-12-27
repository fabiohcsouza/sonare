---
template: home.html
hide:
  - navigation
  - toc
home:
  nav:
    - { name: Install, href: installation/ }
    - { name: Tutorials, href: tutorials/ }
    - { name: Guide, href: user-guide/ }
    - { name: GitHub, href: "https://github.com/fabiohcsouza/sonare" }
  title:
    - Make calls and troubleshoot them in real time.
  lead: An open-source, cross-platform SIP softphone for Windows, macOS and Linux.
  download: Download
  download_for: Download for {os}
  guide: Install guide
  copy: Copy the command
  copied: Copied
  ladder:
    label: >-
      A call from a softphone to a PBX: INVITE, 100 Trying, 180 Ringing, 200 OK, ACK, two-way RTP audio,
      then BYE and 200 OK. MOS 4.38, 2.1 ms of jitter, no loss. Pick a message to read its text.
    calling: Calling
    ringing: Ringing
    live: In call
    ended: Ended
    message: SIP message
    jitter: jitter
    loss: loss
    replay: Replay
  app: The app
  screens:
    - { name: Home, image: home, alt: "Home of Sonare", line: "The day's calls, keep alive and your accounts." }
    - { name: Dialpad, image: dialpad, alt: "Contacts with the dialpad open beside it", line: "The dialpad stays open beside any page, here Contacts with BLF." }
    - { name: Accounts, image: accounts, alt: "The list of accounts", line: "Many accounts at once, each with its state." }
    - { name: Messages, image: messages, alt: "A conversation in Messages", line: "SIP messages, one conversation per contact." }
    - { name: History, image: history, alt: "A call in History, with its SIP ladder", line: "Every call keeps its SIP ladder, log and RTP report." }
    - { name: Tools, image: tools, alt: "The network tests in Tools", line: "Network tests: DNS, TCP, TLS, SIP ALG and NAT." }
    - { name: Scripts, image: scripts, alt: "A script open in the editor", line: "Test calls as flows: drag a step to reorder it." }
    - { name: Logs, image: logs, alt: "The Logs screen", line: "SIP, RTP and DTMF lines, with the likely cause of errors." }
  toolset:
    heading: More than a softphone
    lead: "A SIP toolset too: scripts that call and answer on their own, and tools that show why a call failed."
    tutorials: Tutorials
    ivr: { title: Simulate an IVR, line: "Answer a call, play your menu and follow the digit." }
    steps: { trigger: Incoming call, answer: Answer, menu: Menu (IVR), transfer: Transfer, play: Play audio, goto: Go to, back: the menu }
    uses:
      - { title: Test numbers in bulk, line: "Call each number several times and chart MOS, jitter, PDD and time to answer.", example: "2001, 2002, 2003 · 5 × 15 s" }
      - { title: Watch a route, line: "Call every 15 minutes and get a warning when it fails.", example: "every 15 min → Call → Quality" }
      - { title: Find why it failed, line: "Paste a trace or open a .pcap and check each message.", example: "488 Not Acceptable Here" }
  features: Features
  manual: Read the user guide
  groups:
    - name: Calls
      items:
        - "Hold and mute"
        - "Keypad and DTMF"
        - "Blind transfer"
        - "Attended transfer"
        - "Conference"
        - "Several calls at once"
        - "Call recording"
        - "Play audio into a call"
        - "Real-time text (RTT)"
        - "Early media (183)"
        - "Decline with 486 or 480"
        - "Redial"
    - name: Accounts
      items:
        - "Several accounts at once"
        - "Registration, by IP, local"
        - "Direct call by URI"
        - "UDP, TCP and TLS"
        - "SRTP"
        - "DTMF: RFC 4733, INFO, in-band"
        - "Codec order"
        - "Dial plan rules"
        - "Auto answer"
        - "Do not disturb"
        - "Ringtone per account"
        - "Keep alive by OPTIONS"
        - "Bulk import and edit"
    - name: Contacts and messages
      items:
        - "Favorites and notes"
        - "vCard and CSV import"
        - "Free or busy (BLF)"
        - "SIP MESSAGE conversations"
        - "Delivery state and retry"
        - "Typing notice"
        - "Unread filter and badge"
    - name: Home
      items:
        - "Day summary"
        - "MOS, jitter and loss"
        - "Alerts with fix buttons"
        - "Keep alive latency"
        - "Charts by period"
        - "Pinned scripts"
        - "Movable cards"
    - name: History and diagnostics
      items:
        - "Search and filters"
        - "SIP ladder"
        - "SDP offer and answer"
        - "Dialog and timing"
        - "RTP report"
        - "Logs: SIP, RTP, DTMF"
        - "Probable cause of errors"
        - "Notes and tags"
        - "Compare two calls"
        - "Recording player, two tracks"
        - "Export .pcap, SIPp, .zip"
        - "Call list as CSV"
    - name: Tools
      items:
        - "OPTIONS"
        - "DNS and TCP"
        - "TLS certificate"
        - "STUN, SIP ALG, MTU"
        - "Trace and .pcap reader"
        - "SIP-I (ISUP)"
        - "Message check"
        - "URI inspector"
        - "SIP codes"
        - "Dialing test"
    - name: Calculators
      items:
        - "Bandwidth per codec"
        - "Trunks (Erlang B)"
        - "MOS"
        - "SIP timers"
        - "Digest response"
        - "Subnets"
    - name: Scripts and automation
      items:
        - "Drag-and-drop flow editor"
        - "26 steps, 10 templates"
        - "Manual, interval or cron"
        - "On incoming call"
        - "On account registration"
        - "Speak and Listen (voz extra)"
        - "Inputs and variables"
        - "Summaries, charts and CSV"
        - "Compare runs"
        - "Webhooks and notifications"
        - "Authorized destinations only"
    - name: Desktop and platforms
      items:
        - "Windows, macOS, Linux"
        - "On PyPI: uvx sonare"
        - "English and Portuguese"
        - "Themes and accent colors"
        - "Command palette (Ctrl+K)"
        - "Keyboard shortcuts"
        - "Global shortcuts"
        - "Tray and notifications"
        - "Profiles"
        - "Narrow window layout"
        - "sip: and tel: links"
    - name: Privacy and data
      items:
        - "Passwords in system vault"
        - "No telemetry"
        - "Variables and secrets"
        - "Configuration as .zip"
        - "Encrypted passwords on export"
        - "Edit config.toml"
        - "Version check off by default"
        - "Open source, GPL-2.0-or-later"
  footer: Project links
  links:
    - { name: PyPI, href: "https://pypi.org/project/sonare/" }
    - { name: Releases, href: "https://github.com/fabiohcsouza/sonare/releases" }
    - { name: Changelog, href: "https://github.com/fabiohcsouza/sonare/blob/master/CHANGELOG.md" }
    - { name: GitHub, href: "https://github.com/fabiohcsouza/sonare" }
    - { name: Security, href: security/ }
---
