---
template: home.html
hide:
  - navigation
  - toc
home:
  nav:
    - { name: Install, href: installation/ }
    - { name: Guide, href: user-guide/ }
    - { name: GitHub, href: "https://github.com/fabiohcsouza/sonare" }
  title:
    - See every call,
    - message by message.
  lead: An open-source SIP softphone for Windows, macOS and Linux.
  download: Download
  download_for: Download for {os}
  guide: Install guide
  copy: Copy the command
  copied: Copied
  ladder:
    label: >-
      A call from a softphone to a PBX: INVITE, 100 Trying, 180 Ringing, 200 OK and ACK, then RTP audio
      with MOS 4.38, 2.1 ms of jitter and no loss.
    calling: Calling
    ringing: Ringing
    live: In call
    jitter: jitter
    loss: loss
    replay: Replay
  app: The app
  screens:
    - { name: Home, image: home, alt: Home screen of Sonare, line: "The day's calls, their quality and your accounts." }
    - { name: History, image: history, alt: "A call in History, with its SIP ladder", line: "Every call keeps its SIP ladder, log and RTP report." }
    - { name: Tools, image: tools, alt: "The trace reader showing why a call failed", line: "Paste a trace or open a .pcap, and see what failed." }
    - { name: Scripts, image: scripts, alt: The Scripts screen, line: "Test calls written as flows, with a summary in charts." }
  more: What else it does
  facts:
    - { name: Accounts, text: "Several at once: registered, by IP or local. Bulk import." }
    - { name: Calls, text: "Hold, DTMF, recording, blind and attended transfer, conference." }
    - { name: Contacts, text: "CSV and vCard import, BLF and SIP messages." }
    - { name: Network tests, text: "OPTIONS, DNS, TLS certificate, STUN, SIP ALG and MTU." }
    - { name: Calculators, text: "Bandwidth, trunks (Erlang B), MOS, SIP timers, digest, subnet." }
    - { name: Export, text: "A call as .pcap, SIPp scenario or .zip." }
    - { name: Automation, text: "Script templates, triggers and inputs; webhooks." }
    - { name: Privacy, text: "Passwords stay in the system vault. No telemetry." }
    - { name: Desktop, text: "Themes, command palette, tray and global shortcuts." }
  footer: Project links
  links:
    - { name: Changelog, href: "https://github.com/fabiohcsouza/sonare/blob/master/CHANGELOG.md" }
    - { name: GitHub, href: "https://github.com/fabiohcsouza/sonare" }
    - { name: Security, href: security/ }
---
