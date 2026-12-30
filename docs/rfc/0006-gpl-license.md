# 0006: GPL-2.0-or-later license

- Status: accepted
- Date: 2026-12-30

## Context

simple-phone is GPL-2.0-or-later because it embeds PJSIP. Sonare imports it and is distributed with it.

## Proposal

Sonare is GPL-2.0-or-later.

## Alternatives

- Use a permissive license: it would be incompatible with simple-phone and PJSIP.

## Consequences

- Whoever distributes Sonare distributes the source code under the same terms.
- Dependencies with a license incompatible with the GPL do not come in.
