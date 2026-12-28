"""ISUP bodies for SIP-I (RFC 3204), as simple-phone `Body` objects.

The one place that builds them, for the engine (dialer, hotkeys, answer and reject rules) and
for scripts. Each function takes the account's phone, which the engine hands to `enable` when
the account opens, and gives at most one body; an account without SIP-I, a target that is not
a phone number or a number that does not encode gives nothing, and the call goes on.
"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Any
from weakref import WeakKeyDictionary

from simple_phone import Body

from sonare.telephony.dialplan import has_host
from sonare.tools import isup_encode

if TYPE_CHECKING:
    from sonare.telephony.models import Account

log = logging.getLogger(__name__)
_NATIONAL, _INTERNATIONAL = 3, 4
_DIALLED = re.compile(r'[+().\- ]')  # what the user typed around the digits
_sip_i: WeakKeyDictionary[Any, bool] = WeakKeyDictionary()  # phone -> the account's option


def enable(phone: Any, account: Account) -> None:
    """The engine, when an account opens: its calls carry ISUP while the account has SIP-I on."""
    _sip_i[phone] = account.sipi


def on(phone: Any) -> bool:
    return _sip_i.get(phone, False)  # the direct phone (no account) is not listed


def _body(data: bytes) -> tuple[Body, ...]:
    body = Body(
        content_type=isup_encode.CONTENT_TYPE,
        data=data,
        disposition=isup_encode.CONTENT_DISPOSITION,
    )
    return (body,)


def _nature(number: str) -> int:
    """Nature of address: a leading `+` means the country code is there (Q.763: international)."""
    return _INTERNATIONAL if number.lstrip('( ').startswith('+') else _NATIONAL


def iam(phone: Any, target: str) -> tuple[Body, ...]:
    """IAM for the INVITE: the called number and the account's own number as the caller."""
    if not on(phone):
        return ()
    called = '' if has_host(target) else _DIALLED.sub('', target)
    if not called.isdecimal():
        log.info('SIP-I: %s is not a phone number, the call goes without ISUP', target)
        return ()
    calling = _DIALLED.sub('', phone.settings.user)
    try:
        data = isup_encode.iam(
            called,
            calling if calling.isdecimal() else '',
            nature_called=_nature(target),
            nature_calling=_nature(phone.settings.user),
        )
        return _body(data)
    except ValueError as exc:  # a number the encoder refuses must not keep the call from going
        log.info('SIP-I: no IAM for %s (%s)', called, exc)
        return ()


def anm(phone: Any) -> tuple[Body, ...]:
    """ANM for the 200 OK that answers."""
    return _body(isup_encode.anm()) if on(phone) else ()


def answer(phone: Any, code: int) -> tuple[Body, ...]:
    """The body of the answer a script sends: ANM on 200, REL with the cause on 300+."""
    if code >= 300:
        return rel(phone, code)
    return anm(phone) if code == 200 else ()  # the ACM went in the engine's own 180


def acm(phone: Any) -> tuple[Body, ...]:
    """ACM for a 180 Ringing Sonare sends itself."""
    return _body(isup_encode.acm()) if on(phone) else ()


async def reply(call: Any) -> None:
    """RLC in what the library answers on its own: the 200 to a BYE or CANCEL, and the 487."""
    if on(call.phone):
        await call.reply_bodies(_body(isup_encode.rlc()))


async def ring(call: Any) -> None:
    """The 180 with ACM, for an account with SIP-I: it opens without the library's own 180."""
    if on(call.phone):
        await call.answer(180, bodies=acm(call.phone))


def rel(phone: Any, sip_code: int | None = None) -> tuple[Body, ...]:
    """REL for the BYE or the CANCEL (normal clearing); a refusal passes its `sip_code`."""
    cause = 16 if sip_code is None else isup_encode.sip_to_isup_cause(sip_code)
    return _body(isup_encode.rel(cause)) if on(phone) else ()
