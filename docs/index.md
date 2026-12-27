---
description: An open-source SIP softphone for Windows, macOS and Linux. Make calls and troubleshoot them in real time.
template: home.html
home:
  buttons:
    - { label: Get started, href: installation/, icon: lucide/rocket }
    - { label: GitHub, href: "https://github.com/fabiohcsouza/sonare", icon: fontawesome/brands/github }
  highlights:
    - { icon: lucide/phone, title: "Softphone", text: "Calls on several accounts at once: hold, transfer, conference and recording." }
    - { icon: lucide/activity, title: "Why a call failed", text: "Each call keeps its SIP ladder, logs and RTP report, with the likely cause of an error." }
    - { icon: lucide/workflow, title: "Scripts and IVR", text: "Scripts that call and answer on their own, built as a flow you drag and drop." }
    - { icon: lucide/network, title: "Network tools", text: "OPTIONS, DNS, TCP, TLS, STUN, SIP ALG and MTU checks, a trace and a .pcap reader." }
    - { icon: lucide/shield-check, title: "Private by default", text: "Passwords in the system vault, no telemetry, version check off." }
    - { icon: lucide/monitor, title: "Windows, macOS and Linux", text: "The same app on the three systems, in English and Portuguese." }
  install: uvx sonare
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
---

<!-- rumdl-disable MD041 -->
The [examples](examples.md) show the scripts at work: an IVR, a list of numbers, a watched route, a failed call.
The full list of what Sonare does is in [features](features.md).
