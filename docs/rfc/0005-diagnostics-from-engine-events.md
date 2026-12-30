# 0005: Diagnostics come from the engine's events, not from network capture

- Status: accepted
- Date: 2026-12-30

## Context

The product requirements ask for a SIP ladder, RTP and PCAP. Capturing packets requires privilege and a native
dependency per platform. simple-phone already delivers every SIP message and one RTP sample per second.

## Proposal

The ladder and the RTP charts use only those events. They are kept in an in-memory journal, with a
ceiling, and are saved to SQLite together with the call when it ends. There is no PCAP, and the exported
report says so.

Since 0.0.34 simple-phone also hands over a copy of the RTP packets of a call, when the user asks for it, and Sonare
writes them to a `.pcapng` beside the SIP. It is still not a network capture.

## Alternatives

- Capture packets on the network: it needs privilege and a native dependency per platform.
- Use only the RTP samples without the SIP ladder: it would hide the signaling context of the call.

## Consequences

- It works without privilege, on any platform.
- Only what the engine saw appears: no packets from other programs, nor anything the system dropped
  before.
- Retransmission is inferred (same direction, line, CSeq and branch).
- Send-side loss and jitter are the ones the other side reports through RTCP; without RTCP, they show as
  "—".
