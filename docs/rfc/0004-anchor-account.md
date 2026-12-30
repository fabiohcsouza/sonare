# 0004: A local anchor account owns the endpoint

- Status: accepted
- Date: 2026-12-30

## Context

In simple-phone, the first `AsyncPhone` opened owns the PJSIP endpoint. If it were a user account,
deleting or turning off that account would drop the others. And a direct call by IP or URI needs some
account.

## Proposal

The engine first opens a local account with no registration (`direct`). It owns the endpoint and serves
direct calls. The user's accounts are opened afterwards, with `auto_register=False`, and then registered:
an account whose registration fails stays open and can try again.

## Alternatives

- Let the first user account own the endpoint: deleting or disabling it drops the others, and direct
  calls have no account.
- Open accounts only after registration succeeds: a failed account would disappear instead of staying
  available to retry.

## Consequences

- Accounts come and go without affecting the others.
- Sonare calls without any account configured.
- The local SIP port (5070) belongs to the anchor; if it is busy, the engine asks for a free port.
