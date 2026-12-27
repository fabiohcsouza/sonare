---
description: "What Sonare does besides calling: scripts that call and answer on their own, and the tools that show why a call failed."
---

# Examples

Each example is a task from the [tutorials](tutorials/index.md), with the script to import and what you get at the end. They need the [practice lab](tutorials/lab.md).

## Simulate an IVR

A script answers an incoming call, plays a menu and follows the digit: `1` goes to sales, `2` plays the opening hours, `9` returns to the menu. A second script calls it and checks the answer.

| Digit | Step         | Result               |
| ----- | ------------ | -------------------- |
| `1`   | Transfer     | to `2001` (sales)    |
| `2`   | Play audio   | `hours.wav`          |
| `9`   | Go to        | the menu             |

Import `ivr-answer.json` and `ivr-check.json` from [Simulate an IVR](tutorials/ivr.md).

## Test a list of numbers

One run calls every number of a list, says which failed and why, and gives you a CSV with MOS, jitter, PDD and the time to answer.

```text
2001, 2002, 2003 · 5 calls of 15 s each
```

See [Test a list of numbers](tutorials/test-numbers.md).

## Watch a route

A script calls the same number every 15 minutes, checks the quality and posts to your system when the test fails.

```text
every 15 min → Call → Quality
```

See [Monitor a route](tutorials/monitor-route.md).

## Find why a call failed

Open the call in History, or paste a trace or open a `.pcap`: Sonare reads each message and names the likely cause.

```text
488 Not Acceptable Here
```

See [Why a call failed](tutorials/why-it-failed.md).
