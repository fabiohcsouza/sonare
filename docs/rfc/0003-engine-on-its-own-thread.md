# 0003: The SIP engine runs on its own thread and talks by events

- Status: accepted
- Date: 2026-12-30

## Context

Ardor processes one interface event at a time, on its own thread. simple-phone is asynchronous and owns
the PJSIP endpoint. The interface must not block waiting for the network, and the engine must not know
about the interface.

## Proposal

- `SipEngine` has its own thread (`sonare-sip`) with an asyncio loop.
- Interface commands are queued on that loop and return at once. A failure becomes the `CommandFailed`
  event.
- The engine publishes immutable domain events on a `queue.SimpleQueue`.
- An Ardor timer (`every(0.1, Sonare.pump)`) empties the queue and applies the events to the state, in
  batches.

## Alternatives

- Run the engine on the Ardor thread: network waits would block rendering.
- Use an endless `background()` task to drain the queue: it stops `Tester.settle()` from finishing.

## Consequences

- No SIP call happens during rendering.
- No event is lost: the queue has no limit and only `pump` consumes it.
- There is up to 100 ms between the event and the screen. Acceptable for telephony.
