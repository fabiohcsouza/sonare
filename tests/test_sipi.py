"""SIP-I: the ISUP inside a SIP message, read from a capture and checked against the SIP."""

from __future__ import annotations

import struct
from typing import TYPE_CHECKING

import pytest

from sonare.diagnostics import capture, check, compare, export, negotiation, pcap, trace, views
from sonare.tools import isup
from sonare.tools.body import from_hex, parts, readable

if TYPE_CHECKING:
    from sonare.telephony.models import SipMsg

# called 5511987654321 and calling 1133334444, both national, 3.1 kHz, ordinary subscriber; the
# optional part has a hop counter, which Sonare only shows in hexadecimal
IAM = bytes.fromhex(
    '01 10 60 01 0a 03 02 0b 09 83 90 55 11 89 67 45 23 01 0a 07 03 13 11 33 33 44 44 3d 01 14 00'
)
ACM = bytes.fromhex('06 16 14 00')
ANM = bytes.fromhex('09 00')
REL_BUSY = bytes.fromhex('0c 02 00 02 84 91')
BOUNDARY = 'unique-boundary-1'
SDP = (
    'v=0\r\nc=IN IP4 10.0.0.2\r\nm=audio 4000 RTP/AVP 8 101\r\n'
    'a=rtpmap:101 telephone-event/8000\r\n'
)
HEAD = (
    'Via: SIP/2.0/UDP 10.0.0.1:5060;branch=z9hG4bK1\r\nMax-Forwards: 70\r\n'
    'From: <sip:1133334444@10.0.0.1>;tag=a\r\nTo: <sip:5511987654321@10.0.0.2>\r\n'
    'Call-ID: sipi-1\r\nCSeq: 1 INVITE\r\nContact: <sip:10.0.0.1>\r\n'
)
INVITE = 'INVITE sip:+5511987654321@10.0.0.2 SIP/2.0'


def sipi(first: str, data: bytes, *, sdp: bool = False, more: str = '', kind: str = '') -> bytes:
    """A message as it goes on the wire, with the ISUP in bytes."""
    kind = kind or 'application/ISUP;version=itu-t92+;base=itu-t92+'
    body = data
    if sdp:
        body = (
            f'--{BOUNDARY}\r\nContent-Type: application/sdp\r\n\r\n{SDP}\r\n'
            f'--{BOUNDARY}\r\nContent-Type: {kind}\r\n'
            'Content-Disposition: signal;handling=optional\r\n\r\n'
        ).encode() + data
        body += f'\r\n--{BOUNDARY}--\r\n'.encode()
        kind = f'multipart/mixed;boundary="{BOUNDARY}"'
    head = f'{first}\r\n{HEAD}{more}Content-Type: {kind}\r\nContent-Length: {len(body)}\r\n\r\n'
    return head.encode() + body


def captured(*messages: tuple[bytes, bool]) -> bytes:
    """A .pcap with each message; `True`: from the left side."""
    out = struct.pack('<IHHiIII', 0xA1B2C3D4, 2, 4, 0, 0, 65535, 101)
    for n, (payload, left) in enumerate(messages):
        ends = [('10.0.0.1', 5060), ('10.0.0.2', 5060)][:: 1 if left else -1]
        packet = pcap._packet(*ends, payload)
        out += struct.pack('<IIII', 1_700_000_000 + n, 0, len(packet), len(packet)) + packet
    return out


def read(*messages: tuple[bytes, bool]) -> tuple[SipMsg, ...]:
    return capture.parse_pcap(captured(*messages))[0]


def call() -> tuple[SipMsg, ...]:
    return read(
        (sipi(INVITE, IAM, sdp=True), True),
        (sipi('SIP/2.0 183 Session Progress', ACM), False),
        (sipi('SIP/2.0 200 OK', ANM, sdp=True), False),
    )


def found(message: bytes) -> str:
    (m,) = read((message, True))
    return ' | '.join(f'{f.tone}: {f.text} {f.detail}' for f in check.check((m,), ())[0])


def test_a_capture_keeps_the_isup_and_the_ladder_names_it() -> None:
    messages = call()

    assert [x.label for x in views.trace_lines(messages)] == [
        'INVITE (SDP, IAM)', '183 Session Progress (ACM)', '200 OK (SDP, ANM)',
    ]  # fmt: skip
    assert '(SDP, IAM)' in export.ladder_text(messages)
    (iam,) = isup.of(messages[0].raw)
    assert iam.isup is not None
    assert (iam.isup.called, iam.isup.calling) == ('5511987654321', '1133334444')
    assert not iam.isup.cut
    rows = dict(iam.isup.rows)
    assert 'assinante comum' in rows.values()
    assert rows['Contador de saltos'] == '20'


def test_the_sdp_is_read_beside_the_isup() -> None:
    messages = call()

    (exchange,) = negotiation.exchanges(messages)
    assert '10.0.0.2' in str(negotiation.rows(exchange))
    assert '10.0.0.2' in str(compare.rows(messages, messages))


def test_an_exported_capture_has_the_same_bytes_again() -> None:
    messages = call()

    back, _ = capture.parse_pcap(pcap.sip_pcap(messages))
    assert IAM in pcap.sip_pcap(messages)
    assert [isup.of(m.raw)[0].isup for m in back] == [isup.of(m.raw)[0].isup for m in messages]


def test_a_good_sipi_call_has_no_warning() -> None:
    assert not any(check.flagged(x) for x in check.check(call(), ()))


@pytest.mark.parametrize(
    ('answer', 'more', 'said'),
    [
        ('SIP/2.0 486 Busy Here', '', ''),
        ('SIP/2.0 404 Not Found', '', 'O REL tem a causa 17'),
        ('SIP/2.0 486 Busy Here', 'Reason: Q.850;cause=17;text="busy"\r\n', ''),
        ('SIP/2.0 486 Busy Here', 'Reason: Q.850;cause=16\r\n', 'O Reason diz causa 16'),
    ],
)
def test_the_cause_of_the_rel_against_the_answer(answer: str, more: str, said: str) -> None:
    text = found(sipi(answer, REL_BUSY, more=more))

    assert said in text
    assert ('warning' in text) == bool(said)


def test_the_numbers_of_the_iam_against_the_uri_and_the_caller() -> None:
    other = sipi(
        'INVITE sip:2001@10.0.0.2 SIP/2.0', IAM, sdp=True,
        more='P-Asserted-Identity: <sip:+551155556666@10.0.0.1>\r\n',
    )  # fmt: skip
    text = found(other)

    assert 'O IAM chama 5511987654321, a URI 2001' in text
    assert '1133334444 no IAM e 551155556666 no P-Asserted-Identity' in text
    national = '<sip:+551133334444@10.0.0.1>'
    assert 'warning' not in found(
        sipi(INVITE, IAM, sdp=True, more=f'P-Asserted-Identity: {national}\r\n')
    )


def test_cut_isup_is_read_as_far_as_it_goes() -> None:
    for size in range(1, len(IAM)):
        assert isup.decode(IAM[:size]).cut
    assert 'acaba antes do que devia' in found(sipi(INVITE, IAM[:-5], sdp=True))


def test_other_versions_and_other_messages_are_only_named() -> None:
    assert isup.decode(IAM, ansi=True) == isup.Isup('IAM')
    assert isup.decode(b'\x33\x00') == isup.Isup('FAC')
    assert isup.decode(b'\xe9') == isup.Isup('ISUP 0xE9')


def test_text_that_lost_the_bytes_says_so_and_hexadecimal_text_is_read() -> None:
    lost = sipi(INVITE, IAM, sdp=True).decode('utf-8', 'replace').replace('\r\n', '\n')
    (m,) = trace.parse(lost)
    assert export.carried(m) == ' (SDP, ISUP)'
    assert 'O ISUP não pode ser lido aqui' in str(check.check((m,), ()))

    (m,) = trace.parse(readable(sipi(INVITE, IAM, sdp=True)))
    assert export.carried(m) == ' (SDP, IAM)'


def test_a_boundary_made_of_dashes_does_not_end_the_message() -> None:
    text = readable(sipi(INVITE, IAM, sdp=True)).replace(BOUNDARY, '----=_Part_1')

    (m,) = trace.parse(text)
    assert export.carried(m) == ' (SDP, IAM)'


def test_parts_say_the_line_they_start_at() -> None:
    raw = readable(sipi(INVITE, IAM, sdp=True))
    lines = raw.replace('\r\n', '\n').split('\n')

    sdp, iam = parts(raw)
    assert lines[sdp.line] == 'v=0'
    assert from_hex(lines[iam.line]) == IAM
    assert parts('OPTIONS sip:a SIP/2.0\r\nVia: x\r\n\r\n') == []


def test_the_table_shows_the_isup_in_words() -> None:
    m = call()[0]
    html = str(views.table_rows(m.raw.replace('\r\n', '\n'), 'request').props['html'])

    assert 'ISUP IAM' in html
    assert 'nacional' in html
    assert 'm=audio' not in html


def test_a_number_that_diverted_the_call_says_nothing_of_its_screening() -> None:
    number = bytes.fromhex('03 14 11 33 33 44 44')
    rows = dict(isup.decode(IAM[:-1] + b'\x0b\x07' + number + b'\x28\x07' + number + b'\0').rows)

    said = '1133334444 · nacional · apresentação restrita'
    assert (rows['Número que desviou'], rows['Número chamado original']) == (said, said)


def test_a_status_code_followed_by_a_colon_is_read() -> None:
    (answer,) = trace.parse(f'SIP/2.0 404: Not Found\r\n{HEAD}\r\n')

    assert answer.code == 404
