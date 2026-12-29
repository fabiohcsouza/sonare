---
description: An open-source SIP softphone for Windows, macOS and Linux. Make calls and troubleshoot them in real time.
template: home.html
home:
  buttons:
    - { label: Get started, href: installation/, icon: lucide/rocket }
    - { label: Download, href: download/, icon: lucide/download }
    - { label: GitHub, href: "https://github.com/fabiohcsouza/sonare", icon: fontawesome/brands/github }
  highlights:
    - { icon: lucide/phone, title: "Softphone", text: "Calls on several accounts at once: hold, transfer, conference and recording." }
    - { icon: lucide/activity, title: "Why a call failed", text: "Each call keeps its SIP ladder, logs and RTP report, with the likely cause of an error." }
    - { icon: lucide/workflow, title: "Scripts and IVR", text: "Scripts that call and answer on their own, built as a flow you drag and drop." }
    - { icon: lucide/network, title: "Network tools", text: "OPTIONS, DNS, TCP, TLS, STUN, SIP ALG and MTU checks, a trace and a .pcap reader." }
    - { icon: lucide/shield-check, title: "Private by default", text: "Passwords in the system vault, no telemetry." }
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
  demo_title: Sonare, a clickable demo
  demo_note: "Click around: menu, calls, tools. This is the app with made-up data: nothing is saved and no call is made."
---

<!-- rumdl-disable MD041 -->
The [examples](examples.md) show the scripts at work: an IVR, a list of numbers, a watched route, a failed call.
The full list of what Sonare does is in [features](features.md).
