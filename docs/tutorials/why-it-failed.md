# Why a call failed

You end up knowing where to look when a call does not complete: History, the likely cause, a trace someone sent you and a `.pcap`. You need the [practice lab](lab.md) and the account from [First call](first-call.md).

## Make two calls that fail

Call `486`, then `999`.

## History

1. Open **History** and choose **Failures**.
2. Open the `486` call. The top shows **Failed 486**, the **SIP** card shows `486 Busy Here`, and **Ended by** says the other side rejected it.
3. The `999` call shows `404 Not Found`: the PBX has no such number.

## Likely cause

1. Open **Logs** and click the line with the error.
2. **Likely cause** explains the code in plain words. For `486` it says the destination is busy.
3. **View the call** takes you back to the call in History.

## A trace someone sent you

Sonare also reads calls it did not make. Open **Tools** > **Trace** and paste this into **Trace, message or SDP** (made-up data):

```text
2026/12/20 10:15:02.000000 192.168.1.20:5070 -> 198.51.100.10:5060
INVITE sip:+15550100123@pbx.example.com SIP/2.0
Via: SIP/2.0/UDP 192.168.1.20:5070;rport;branch=z9hG4bK1a2b3c
From: <sip:1001@pbx.example.com>;tag=8f2a
To: <sip:+15550100123@pbx.example.com>
Call-ID: 7d1c4e9a@192.168.1.20
CSeq: 1 INVITE
Contact: <sip:1001@192.168.1.20:5070>
Content-Type: application/sdp

v=0
o=- 1 1 IN IP4 192.168.1.20
s=-
c=IN IP4 192.168.1.20
t=0 0
m=audio 4000 RTP/AVP 8 0
a=rtpmap:8 PCMA/8000
a=rtpmap:0 PCMU/8000

2026/12/20 10:15:02.040000 198.51.100.10:5060 -> 192.168.1.20:5070
SIP/2.0 488 Not Acceptable Here
Via: SIP/2.0/UDP 192.168.1.20:5070;received=203.0.113.7;rport=40112;branch=z9hG4bK1a2b3c
From: <sip:1001@pbx.example.com>;tag=8f2a
To: <sip:+15550100123@pbx.example.com>;tag=b7
Call-ID: 7d1c4e9a@192.168.1.20
CSeq: 1 INVITE
Content-Length: 0

2026/12/20 10:15:02.060000 192.168.1.20:5070 -> 198.51.100.10:5060
ACK sip:+15550100123@pbx.example.com SIP/2.0
Via: SIP/2.0/UDP 192.168.1.20:5070;rport;branch=z9hG4bK1a2b3c
From: <sip:1001@pbx.example.com>;tag=8f2a
To: <sip:+15550100123@pbx.example.com>;tag=b7
Call-ID: 7d1c4e9a@192.168.1.20
CSeq: 1 ACK
Content-Length: 0
```

![The pasted trace, the finding and its ladder](../assets/images/tutorials/trace-refused.png)

The box above the ladder says **The call was refused with 488 Not Acceptable Here.** A `488` is usually about media: the two sides have no codec or encryption in common. Open **SDP** to see what was offered (`PCMA` and `PCMU`) and compare it with what the other side accepts. Messages with a `!` have a note: click them.

## A .pcap

1. In History, open the call, click **Export** and choose **Export as PCAP (SIP only)**.
2. To read a capture, yours or one you received, open **Tools** > **Trace** and click **Open a .pcap...**.

To send someone everything about one call, choose **Export all in a .zip**.

Next: [Check the network](check-network.md).
