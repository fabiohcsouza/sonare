"""The check of each message: headers, NAT, what an error means, and the SDP answer."""

from __future__ import annotations

from dataclasses import replace

import pytest

from sonare.diagnostics.check import check, check_sdp, flagged
from sonare.telephony.models import SipMsg

HEADERS = {
    'Via': 'SIP/2.0/UDP 10.0.0.2:5070;branch=z9hG4bK1;rport',
    'Max-Forwards': '70',
    'From': '<sip:1001@pbx.test>;tag=1',
    'To': '<sip:1002@pbx.test>',
    'Call-ID': 'abc',
    'CSeq': '1 INVITE',
    'Contact': '<sip:1001@8.8.4.4>',
}
INVITE, OK = 'INVITE sip:1002@pbx.test SIP/2.0', 'SIP/2.0 200 OK'
SDP = 'v=0\r\nc=IN IP4 {ip}\r\nm=audio 4000 {proto} {codecs}\r\na={way}\r\n{more}'
DTMF = 'a=rtpmap:101 telephone-event/8000\r\n'


def sdp(
    codecs: str = '8 101',
    way: str = 'sendrecv',
    ip: str = '8.8.4.4',
    proto: str = 'RTP/AVP',
    more: str = DTMF,
) -> str:
    return SDP.format(ip=ip, proto=proto, codecs=codecs, way=way, more=more)


def msg(
    first=INVITE, body='', peer='8.8.8.8:5060', transport='udp', **changes: str | None
) -> SipMsg:
    """`changes`: headers with `_` for `-`; `None` takes one out."""
    fields: dict[str, str | None] = {**HEADERS, 'Content-Length': str(len(body))}
    if body:
        fields['Content-Type'] = 'application/sdp'
    fields |= {k.replace('_', '-'): v for k, v in changes.items()}
    head = '\r\n'.join([first, *(f'{k}: {v}' for k, v in fields.items() if v is not None)])
    answer = first.startswith('SIP/2.0')
    return SipMsg(
        1.0, not answer, peer, transport, first, None if answer else first.split()[0],
        int(first.split()[1]) if answer else None, fields['CSeq'] or '', 'abc',
        f'{head}\r\n\r\n{body}',
    )  # fmt: skip


def texts(*messages: SipMsg) -> str:
    return ' | '.join(f'{f.tone}: {f.text} {f.detail}' for f in check(messages, ())[-1])


def test_a_good_call_has_nothing_to_point_out() -> None:
    assert check((msg(body=sdp()), msg(OK, sdp())), ('PCMA/8000/1',)) == ((), ())


@pytest.mark.parametrize(
    ('message', 'expected'),
    [
        (msg(Max_Forwards=None, Contact=None), 'Falta: Max-Forwards, Contact'),
        (msg(CSeq='1 BYE'), 'O CSeq diz BYE'),
        (msg(Via='SIP/2.0/UDP 10.0.0.2;branch=1'), 'z9hG4bK'),
        (msg(Max_Forwards='0'), 'chegou a 0'),
        (msg(body=sdp(), Content_Length='900'), 'O Content-Length diz 900'),
        (msg(transport='tcp', Content_Length=None), 'Sem Content-Length em TCP'),
        (msg(Contact='<sip:1001@10.0.0.2:5070>'), 'endereço privado 10.0.0.2'),
        (msg(body=sdp(ip='10.0.0.2')), 'IP privado 10.0.0.2'),
    ],
)
def test_each_problem_is_named_and_marks_the_ladder(message: SipMsg, expected: str) -> None:
    assert expected in texts(message)
    assert flagged(check((message,), ())[0])


def test_length_ignores_the_line_ends_a_copy_changes() -> None:
    whole = msg(body=sdp())
    pasted = whole.raw.replace('\r\n', '\n').rstrip('\n') + '\n'

    found = check((replace(whole, raw=pasted),), ())

    assert found == ((),)


def test_private_addresses_are_fine_between_private_peers() -> None:
    local = msg(body=sdp(ip='10.0.0.2'), peer='10.0.0.9:5060', Contact='<sip:1@10.0.0.2>')

    assert check((local,), ()) == ((),)


def test_nat_seen_in_the_via_is_a_note_without_a_mark() -> None:
    seen = msg('SIP/2.0 180 Ringing', Via=HEADERS['Via'] + '=40000;received=8.8.4.4')

    assert 'saiu como 10.0.0.2, visto como 8.8.4.4' in texts(seen)
    assert not flagged(check((seen,), ())[0])


def test_error_answer_says_what_it_means_and_the_reason_given() -> None:
    busy = msg(
        'SIP/2.0 503 Service Unavailable',
        Reason='Q.850;cause=34;text="No circuit"', Retry_After='30',
    )  # fmt: skip

    said = texts(busy)
    assert said.startswith('destructive: 503: ')
    assert 'Q.850 34 No circuit' in said
    assert '30 s' in said
    assert texts(msg('SIP/2.0 401 Unauthorized')).startswith('info: 401')


@pytest.mark.parametrize(
    ('offer', 'answer', 'expected'),
    [
        (sdp(), sdp('0 101'), 'Nenhum codec da resposta'),
        (sdp(), sdp('8', more=''), 'telephone-event de fora'),
        (sdp(way='sendonly'), sdp(way='sendonly'), 'sendonly foi respondido com sendonly'),
        (sdp(proto='RTP/SAVP'), sdp(), 'Criptografia só de um lado'),
        (sdp(more=DTMF + 'a=ptime:20\r\n'), sdp(more=DTMF + 'a=ptime:30\r\n'), '20 ms na oferta'),
        (sdp() + 'm=video 5000 RTP/AVP 96\r\n', sdp(), 'A oferta tem 2 mídias, a resposta 1'),
    ],
)
def test_sdp_answer_is_compared_with_its_offer(offer: str, answer: str, expected: str) -> None:
    assert expected in texts(msg(body=offer), msg(OK, answer))


def test_problem_points_to_its_line() -> None:
    message = msg(body=sdp(ip='10.0.0.2'), Contact='<sip:1001@10.0.0.2>')
    lines = message.raw.split('\r\n')

    pointed = [lines[f.line].split('=')[0].split(':')[0] for f in check((message,), ())[0]]

    assert sorted(pointed) == ['Contact', 'c']


def test_a_lone_sdp_only_notes_a_private_address() -> None:
    (found,) = check_sdp(sdp(ip='192.168.0.4'), ())

    assert (found.tone, '192.168.0.4' in found.text) == ('info', True)
