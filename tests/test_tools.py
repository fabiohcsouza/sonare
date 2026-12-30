"""Engineering tools and panel: parsers, DNS, metrics and the two screens."""

import errno
import json
import socket
import struct
import threading
import time
from dataclasses import replace

import pytest
from ardor.tree import UNSET, Node, iter_nodes

from sonare.telephony.models import (
    DIRECT,
    CallEnded,
    CallRecord,
    CommandFailed,
    EngineStarted,
    RequestResult,
    SipMsg,
    SipSeen,
)
from sonare.tools import alg, calc, codes, formulas, metrics, mtu, net
from sonare.tools.sdp import parse_sdp, problems
from sonare.tools.sip import Address, Via, parse_header, parse_message, parse_uri
from sonare.tools.sipcalc import CALCULATORS
from sonare.tools.state import ToolsState
from sonare.tools.views import SECTIONS

RUNNING = EngineStarted(('PCMA/8000/1', 'PCMU/8000/1'), '0.1.25')
NOW = time.time()
RECORD = CallRecord('c1', 'a', False, 'sip:1002@10.0.0.5', NOW, NOW + 2, NOW + 32, 30.0, 200, 'OK')


def record(**changes) -> CallRecord:
    return replace(RECORD, **changes)


def test_sip_table_folds_wrapped_headers_and_names_sdp_attributes() -> None:
    from sonare.diagnostics import views

    raw = (
        'INVITE sip:1002@pbx.test SIP/2.0\n'
        'Via: SIP/2.0/UDP 10.0.0.2:5070;branch=z9hG4bKabc\n'
        'Identity: eyJhbGciOi; info=<https://pbx.test/cert>;alg=rsa-sha256\n'
        ' lnIjp7InR5cGUiOiJhdHRlc3RhdGlvbiJ9\n'
        'Content-Type: multipart/mixed; boundary=boundary\n\n'
        '--boundary\nContent-Type: application/sdp\n\n'
        'v=0\nm=audio 15010 RTP/AVP 8\n'
        'a=rtpmap:8 PCMA/8000\na=fmtp:8 x=1\n'
        '--boundary--\n'
    )
    html = str(views.table_rows(raw, 'request').props['html'])
    assert '<span>lnIjp7' not in html  # a wrapped line is not a header name
    assert '<span>Identity</span>' in html
    assert 'lnIjp7InR5cGUiOiJhdHRlc3RhdGlvbiJ9' in html
    assert '<span>a=rtpmap</span>' in html
    assert 'PCMA/8000' in html
    parsed = parse_message(raw)
    assert dict(parsed.headers)['Identity'].endswith('lnIjp7InR5cGUiOiJhdHRlc3RhdGlvbiJ9')
    assert parsed.errors == ()


# ---------------------------------------------------------------- URI


def test_uri_is_split_into_parts_and_the_password_never_comes_back() -> None:
    uri = parse_uri('"Ana" <sip:1001:segredo@pbx.test:5061;transport=tcp;lr?Subject=oi%20la>')

    assert (uri.scheme, uri.user, uri.has_password, uri.host, uri.port) == (
        'sip',
        '1001',
        True,
        'pbx.test',
        5061,
    )
    assert uri.params == (('transport', 'tcp'), ('lr', ''))
    assert uri.headers == (('Subject', 'oi la'),)
    assert 'segredo' not in repr(uri)


def test_uri_accepts_sips_with_ipv6_and_tel_numbers() -> None:
    sips = parse_uri('sips:[2001:db8::1]:5061')
    tel = parse_uri('tel:+55-11-4002-8922;ext=12')

    assert (sips.scheme, sips.host, sips.port, sips.user) == ('sips', '2001:db8::1', 5061, '')
    assert (tel.scheme, tel.user, tel.host, tel.params) == (
        'tel',
        '+55-11-4002-8922',
        '',
        (('ext', '12'),),
    )


def test_uri_without_port_leaves_it_unset() -> None:
    assert parse_uri('sip:pbx.test').port is None


@pytest.mark.parametrize(
    ('text', 'error'),
    [
        ('', 'Digite uma URI'),
        ('http://x', 'Esquema desconhecido'),
        ('sip:', 'Falta o host'),
        ('sip:@pbx', 'Usuário vazio'),
        ('sip:a@pbx:99999', 'Porta inválida'),
        ('sip:a@pbx:', 'Porta inválida'),
        ('sip:[::1', 'IPv6 sem o "]"'),
        ('sip:[zz]', 'IPv6 inválido'),
        ('sip:a@ho st', 'espaços'),
        ('sip:a@1.2.3.4.5', 'Host inválido'),
        ('sip:a@pbx;;lr', 'Parâmetro vazio'),
        ('tel:1234', 'phone-context'),
        ('tel:abc!', 'Número inválido'),
        ('<sip:a@pbx', 'Falta o ">"'),
    ],
)
def test_malformed_uri_says_what_is_wrong(text: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        parse_uri(text)


# ---------------------------------------------------------------- SDP

SDP = """v=0
o=- 4711 2 IN IP4 192.168.1.10
s=Sonare
c=IN IP4 192.168.1.10
t=0 0
m=audio 4000 RTP/SAVP 0 8 101
a=rtpmap:101 telephone-event/8000
a=fmtp:101 0-16
a=ptime:20
a=sendonly
a=crypto:1 AES_CM_128_HMAC_SHA1_80 inline:x
a=candidate:1 1 UDP 2130706431 192.168.1.10 4000 typ host
m=video 0 RTP/AVP 96
"""


def test_sdp_is_structured_by_session_and_media() -> None:
    sdp = parse_sdp(SDP)

    assert sdp.origin is not None
    assert (sdp.origin.session_id, sdp.origin.address) == ('4711', '192.168.1.10')
    assert (sdp.session, sdp.connection, sdp.errors) == ('Sonare', '192.168.1.10', ())
    audio, video = sdp.media
    assert (audio.kind, audio.port, audio.proto, audio.direction, audio.ptime) == (
        'audio',
        4000,
        'RTP/SAVP',
        'sendonly',
        '20',
    )
    assert [(f.payload, f.name, f.fmtp) for f in audio.formats] == [
        ('0', 'PCMU/8000', ''),
        ('8', 'PCMA/8000', ''),
        ('101', 'telephone-event/8000', '0-16'),
    ]
    assert audio.crypto
    assert audio.candidates == ('1 1 UDP 2130706431 192.168.1.10 4000 typ host',)
    assert (video.port, video.formats[0].name) == (0, '')


def test_text_without_v_line_is_not_sdp() -> None:
    with pytest.raises(ValueError, match='Não parece SDP'):
        parse_sdp('o=- 1 1 IN IP4 1.2.3.4')


def test_malformed_sdp_lines_become_errors_instead_of_exceptions() -> None:
    sdp = parse_sdp('v=0\nlixo\no=curto\nc=IN IP4\nm=audio x RTP/AVP 0\nm=audio\n')

    assert len(sdp.errors) == 5
    assert sdp.media == ()


def test_common_sdp_problems_are_pointed_out() -> None:
    sdp = parse_sdp('v=0\nc=IN IP4 0.0.0.0\nm=audio 4000 RTP/AVP 18\nm=video 0 RTP/AVP 96\n')

    found = problems(sdp, codecs=('PCMA/8000/1',))

    assert any('c=0.0.0.0' in p for p in found)
    assert any('porta 0' in p for p in found)
    assert any('sem codec em comum' in p and 'g729' in p for p in found)


def test_private_address_is_a_problem_only_behind_nat() -> None:
    sdp = parse_sdp(SDP)

    assert not any('IP privado' in p for p in problems(sdp, codecs=('PCMA/8000/1',)))
    assert any('IP privado 192.168.1.10' in p for p in problems(sdp, behind_nat=True))


def test_media_without_any_connection_is_a_problem() -> None:
    sdp = parse_sdp('v=0\nm=audio 4000 RTP/AVP 0\n')

    assert problems(sdp) == ('Mídia audio sem endereço (c=) nem na sessão nem na mídia',)


# ---------------------------------------------------------------- message

INVITE = (
    'INVITE sip:1002@10.0.0.5 SIP/2.0\r\n'
    'Via: SIP/2.0/UDP 192.168.1.10:5070;branch=z9hG4bK1\r\n'
    ' ;rport\r\n'
    'f: <sip:1001@pbx>;tag=1\r\n'
    'i: abc@host\r\n'
    'c: application/sdp\r\n'
    'sem dois pontos\r\n'
    '\r\n' + SDP.replace('\n', '\r\n')
)


def test_request_is_split_into_first_line_headers_and_sdp_body() -> None:
    msg = parse_message(INVITE)

    assert (msg.method, msg.uri, msg.code) == ('INVITE', 'sip:1002@10.0.0.5', None)
    assert [name for name, _ in msg.headers] == ['Via', 'From', 'Call-ID', 'Content-Type']
    assert msg.header('via') == 'SIP/2.0/UDP 192.168.1.10:5070;branch=z9hG4bK1 ;rport'
    assert msg.header('call-id') == 'abc@host'
    assert msg.errors == ('Linha 7 não é um header: sem dois pontos',)
    assert msg.sdp is not None
    assert msg.sdp.media[0].port == 4000


def test_response_without_body_has_no_sdp() -> None:
    msg = parse_message('SIP/2.0 486 Busy Here\nCSeq: 1 INVITE\nContent-Length: 0\n\n')

    assert (msg.code, msg.reason, msg.method, msg.sdp, msg.body) == (
        486,
        'Busy Here',
        None,
        None,
        '',
    )


@pytest.mark.parametrize('text', ['', 'HELLO world', 'SIP/2.0 99 Curto', 'invite sip:a SIP/2.0'])
def test_message_with_an_invalid_first_line_is_refused(text: str) -> None:
    with pytest.raises(ValueError, match=r'Cole uma mensagem SIP|primeira linha'):
        parse_message(text)


def test_broken_sdp_body_is_reported_with_the_message() -> None:
    msg = parse_message('SIP/2.0 200 OK\nContent-Type: application/sdp\n\no=sem v\n')

    assert msg.sdp is None
    assert msg.errors[0].startswith('Corpo SDP: Não parece SDP')


# ---------------------------------------------------------------- DNS


def srv_response(ident: int, *, rcode: int = 0, answers: int = 1) -> bytes:
    query = net.build_query('_sip._udp.ex.com', net.TYPE_SRV, ident)
    header = struct.pack('!HHHHHH', ident, 0x8180 | rcode, 1, answers, 0, 0)
    # response with compression: c00c points to the question; c016 to "ex.com" inside it
    rdata = struct.pack('!HHH', 10, 100, 5060) + b'\x03sip\xc0\x16'
    answer = b'\xc0\x0c' + struct.pack('!HHIH', 33, 1, 300, len(rdata)) + rdata
    return header + query[12:] + answer * answers


def test_query_packet_has_the_header_and_the_question() -> None:
    packet = net.build_query('_sip._udp.ex.com', net.TYPE_SRV, 0x1234)

    assert packet == (
        b'\x12\x34\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00'
        b'\x04_sip\x04_udp\x02ex\x03com\x00\x00\x21\x00\x01'
    )


def test_invalid_name_does_not_become_a_query() -> None:
    with pytest.raises(net.DnsError):
        net.build_query('a..b', net.TYPE_SRV, 1)


def test_srv_records_are_read_with_compressed_names() -> None:
    assert net.parse_srv(srv_response(7), 7) == (net.Srv(10, 100, 5060, 'sip.ex.com'),)


def test_nonexistent_name_has_no_srv_records() -> None:
    assert net.parse_srv(srv_response(7, rcode=3, answers=0), 7) == ()


@pytest.mark.parametrize(
    ('data', 'error'),
    [
        (b'\x00\x07', 'curta demais'),
        (srv_response(8), 'does not match'),
        (srv_response(7, rcode=2, answers=0), 'RCODE 2'),
        (srv_response(7)[:-4], 'cortad'),
        (srv_response(7)[:40], 'cortad'),
    ],
)
def test_malformed_dns_answer_raises_dns_error(data: bytes, error: str) -> None:
    with pytest.raises(net.DnsError, match=error):
        net.parse_srv(data, 7)


def test_compression_loop_is_caught() -> None:
    with pytest.raises(net.DnsError, match='Compression loop'):
        net.read_name(b'\xc0\x00', 0)


def test_nameserver_comes_from_resolv_conf(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr('sys.platform', 'linux')
    conf = tmp_path / 'resolv.conf'
    conf.write_text('# comentário\nsearch lan\nnameserver 10.0.0.53\nnameserver 1.1.1.1\n')

    assert net.nameserver(conf) == '10.0.0.53'
    assert net.nameserver(tmp_path / 'nada') is None


def test_srv_query_goes_over_udp_to_the_resolver() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.bind(('127.0.0.1', 0))
        port = server.getsockname()[1]

        def answer() -> None:
            data, peer = server.recvfrom(512)
            ident = struct.unpack('!H', data[:2])[0]
            server.sendto(srv_response(ident), peer)

        thread = threading.Thread(target=answer)
        thread.start()
        original = net.DNS_PORT
        net.DNS_PORT = port
        try:
            result = net.query_srv('_sip._udp.ex.com', '127.0.0.1', timeout=2)
        finally:
            net.DNS_PORT = original
            thread.join()

    assert result == net.SrvAnswer('_sip._udp.ex.com', (net.Srv(10, 100, 5060, 'sip.ex.com'),))


def test_silent_resolver_becomes_a_timeout_message() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.bind(('127.0.0.1', 0))
        original = net.DNS_PORT
        net.DNS_PORT = server.getsockname()[1]
        try:
            result = net.query_srv('_sip._udp.ex.com', '127.0.0.1', timeout=0.1)
        finally:
            net.DNS_PORT = original

    assert result.records == ()
    assert 'não respondeu' in result.error


@pytest.mark.parametrize(
    ('host', 'port', 'error'),
    [('', '5060', 'Digite um host'), ('a b', '5060', 'Host inválido'), ('pbx', '0', 'porta')],
)
def test_typed_target_is_validated(host: str, port: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        net.parse_target(host, port)


def test_a_closed_port_is_explained_without_the_error_number(monkeypatch) -> None:
    def refused(*_: object, **__: object) -> float:
        raise ConnectionRefusedError(111, 'Connection refused')

    monkeypatch.setattr(net, 'tcp_connect', refused)  # macOS times out instead of refusing
    report = net.check('127.0.0.1', 5060)
    assert report.tcp_ms is None
    assert 'Errno' not in report.tcp_error
    assert 'porta' in report.tcp_error


def test_an_open_port_without_tls_is_explained() -> None:
    with socket.create_server(('127.0.0.1', 0)) as server:  # accepts and stays silent
        report = net.tls_check('127.0.0.1', server.getsockname()[1], timeout=0.3)
    assert 'não respondeu em TLS' in report.error


def test_a_plain_text_reply_to_the_tls_handshake_is_explained() -> None:
    with socket.create_server(('127.0.0.1', 0)) as server:
        server.settimeout(2)

        def answer() -> None:
            with server.accept()[0] as connection:
                connection.settimeout(2)
                connection.recv(4096)
                connection.sendall(b'HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\n\r\n')

        thread = threading.Thread(target=answer)
        thread.start()
        try:
            report = net.tls_check('127.0.0.1', server.getsockname()[1], timeout=2)
        finally:
            thread.join()

    assert report.error == (
        'A porta está aberta, mas não respondeu em TLS. O SIP com TLS costuma ficar na porta 5061.'
    )


def test_check_measures_tcp_and_skips_srv_for_an_ip() -> None:
    with socket.create_server(('127.0.0.1', 0)) as server:
        report = net.check('127.0.0.1', server.getsockname()[1])

    assert report.addresses == ('127.0.0.1',)
    assert report.tcp_ms is not None
    assert report.srv == ()
    assert report.srv_note == 'SRV não se aplica a um endereço IP'


# ---------------------------------------------------------------- codes


def test_code_search_by_prefix_and_by_word_without_accents() -> None:
    assert [c.code for c in codes.search('48')] == [
        480,
        481,
        482,
        483,
        484,
        485,
        486,
        487,
        488,
        489,
    ]
    assert {401, 407} <= {c.code for c in codes.search('autenticacao')}
    assert codes.search('') == codes.CODES


def test_unknown_code_is_described_by_its_class() -> None:
    assert codes.describe(486) == 'Busy Here'
    assert codes.describe(499) == 'Erro do cliente'


# ---------------------------------------------------------------- metrics


def test_mean_ignores_missing_values_and_has_no_value_without_samples() -> None:
    assert metrics.mean([4.0, None, 3.0]) == 3.5
    assert metrics.mean([None, None]) is None


def test_summary_of_no_calls_has_no_rates_instead_of_zero() -> None:
    summary = metrics.summarize(())

    assert summary.total == 0
    assert (summary.success_rate, summary.answer_time, summary.mos) == (None, None, None)
    assert summary.codes == summary.mos_by_day == summary.mos_by_account == ()


def test_summary_counts_success_codes_and_mos_by_group() -> None:
    records = (
        record(mos=4.0, answer_time=2.0, account_label='Conta A'),
        record(remote='sip:1003@pbx', mos=3.0, answer_time=None, account_label='Conta A'),
        record(answered_at=None, code=486, reason='Busy Here', mos=None),
        record(incoming=True, answered_at=None, code=None, reason='', mos=None),
    )

    summary = metrics.summarize(records)

    assert (summary.total, summary.outgoing, summary.answered_outgoing) == (4, 3, 2)
    assert summary.success_rate == pytest.approx(200 / 3)
    assert summary.answer_time == 2.0
    assert summary.mos == 3.5
    assert summary.codes == (('200', 2), ('486', 1), ('sem resposta', 1))
    assert summary.mos_by_account == (('Conta A', 3.5),)
    assert dict(summary.mos_by_target) == {'1002@10.0.0.5': 4.0, '1003@pbx': 3.0}
    assert [v for _, v in summary.mos_by_day] == [3.5]


def test_period_keeps_only_calls_since_its_start() -> None:
    old = record(started_at=NOW - 10 * metrics.DAY_S)
    history = (record(), old)

    assert metrics.in_period(history, '7d', NOW) == (record(),)
    assert metrics.in_period(history, '30d', NOW) == history
    assert metrics.in_period(history, 'all', NOW) == history
    assert metrics.since('today', NOW) <= NOW < metrics.since('today', NOW) + metrics.DAY_S


# ---------------------------------------------------------------- screens


def open_tab(desk, tab: str) -> None:
    desk.ui.navigate('tools')
    desk.ui.click(f'tool-{tab}')


def test_one_side_menu_opens_every_tool(desk) -> None:
    desk.ui.navigate('tools')
    for name in (*SECTIONS, *CALCULATORS):
        desk.ui.click(f'tool-{name}')
        assert desk.ui.find(f'tool-{name}-pane')
        entries = [n for n in _nodes(desk, 'item') if str(n.key).startswith('tool-')]
        chosen = [n.key for n in entries if n.props['variant'] == 'muted']
        assert chosen == [f'tool-{name}']


def test_options_goes_to_the_engine_and_the_answer_shows_up(desk) -> None:
    desk.emit(RUNNING)
    open_tab(desk, 'options')
    desk.ui.type('options-target', 'sip:pbx.test')
    desk.ui.click('options-send')

    action, account, method, target, body, key = desk.engine.commands[-1]
    assert (action, account, method, target, body) == (
        'OPTIONS',
        DIRECT,
        'OPTIONS',
        'sip:pbx.test',
        '',
    )
    assert 'aguardando' in desk.ui.texts()

    desk.emit(RequestResult(key, 'OPTIONS', 'sip:pbx.test', 401, 'Unauthorized', 12.0))

    probe = desk.state.tools.probes[0]
    assert (probe.done, probe.code, probe.elapsed_ms) == (True, 401, 12.0)
    assert {'401', 'Unauthorized'} <= set(desk.ui.texts())


def test_a_click_on_an_options_result_opens_what_was_sent_and_received(desk) -> None:
    desk.emit(RUNNING)
    open_tab(desk, 'options')
    keys = []
    for _ in range(2):
        desk.ui.type('options-target', 'sip:pbx.test')
        desk.ui.click('options-send')
        keys.append(desk.engine.commands[-1][-1])
    for n, key in enumerate(keys):
        sent = options_msg(f'dlg-{n}', 'OPTIONS sip:pbx.test SIP/2.0', 'OPTIONS', None)
        desk.emit(
            SipSeen(DIRECT, sent),
            SipSeen(DIRECT, options_msg(f'dlg-{n}', 'SIP/2.0 200 OK', None, 200)),
            RequestResult(key, 'OPTIONS', 'sip:pbx.test', 200, 'OK', 12.0),
        )

    desk.ui.click(f'probe-{keys[0]}')
    assert [p.sip[0].call_id for p in desk.state.tools.probes] == ['dlg-1', 'dlg-0']
    assert 'dlg-0' in str(desk.ui.find('sip-table').props['html'])

    desk.ui.click(f'probe-{keys[0]}')
    with pytest.raises(LookupError):
        desk.ui.find('sip-detail')


def options_msg(call_id: str, first_line: str, method: str | None, code: int | None) -> SipMsg:
    raw = f'{first_line}\r\nVia: SIP/2.0/UDP 10.0.0.2:5060\r\nCall-ID: {call_id}\r\n\r\n'
    return SipMsg(
        time.time(), method is not None, 'pbx.test:5060', 'UDP', first_line, method, code,
        '1 OPTIONS', call_id, raw,
    )  # fmt: skip


def test_options_without_answer_says_so(desk) -> None:
    desk.emit(RUNNING)
    open_tab(desk, 'options')
    desk.ui.type('options-target', '10.9.9.9')
    desk.ui.click('options-send')
    key = desk.engine.commands[-1][-1]

    desk.emit(RequestResult(key, 'OPTIONS', 'sip:10.9.9.9', None, 'Sem resposta', None))

    assert 'sem resposta' in desk.ui.texts()


def test_failed_options_command_closes_the_pending_probe(desk) -> None:
    desk.emit(RUNNING)
    open_tab(desk, 'options')
    desk.ui.type('options-target', '1001')
    desk.ui.click('options-send')

    desk.emit(CommandFailed('OPTIONS', 'conta desconhecida'))

    assert desk.state.tools.probes[0].error == 'conta desconhecida'
    assert 'erro' in desk.ui.texts()


def test_uri_inspector_shows_the_error_for_an_invalid_uri(desk) -> None:
    open_tab(desk, 'uri')
    desk.ui.type('uri-input', 'http://pbx.test')

    alert = desk.ui.find('uri-error')
    assert alert.props['title'] == 'URI inválida'
    assert 'Esquema desconhecido' in alert.props['text']


def test_uri_inspector_shows_a_valid_uri_without_the_password(desk) -> None:
    open_tab(desk, 'uri')
    desk.ui.type('uri-input', 'sip:1001:segredo@pbx.test')

    items = dict(desk.ui.find('uri-result').children[0].props['items'])
    assert (items['Host'], items['Senha']) == ('pbx.test', 'presente (não exibida)')
    assert 'segredo' not in str(desk.ui.find('uri-result').children[0].props)


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('"Support" <sip:2001@sip.example.com>;tag=a1b2c3', ('', 'Support', {'tag': 'a1b2c3'})),
        ('f: <sip:1@pbx;lr>;tag=x;+sip.instance="<u:1>"',
         ('From', '', {'tag': 'x', '+sip.instance': '"<u:1>"'})),
        ('To: sip:1@pbx;tag=9', ('To', '', {'tag': '9'})),
        ('"A; <b> \\"c\\"" <sip:1@pbx>', ('', 'A; <b> "c"', {})),
        ('Ana Maria <sip:1@pbx>', ('', 'Ana Maria', {})),
        ('sip:1@pbx;transport=tcp', ('', '', {})),
    ],
)  # fmt: skip
def test_header_gives_the_name_and_the_parameters(text: str, expected) -> None:
    found = parse_header(text)

    assert isinstance(found, Address)
    assert (found.header, found.name, dict(found.params)) == expected


def test_via_line_gives_the_branch() -> None:
    found = parse_header('Via: SIP/2.0/UDP 192.0.2.10:5070;branch=z9hG4bK1;rport')

    assert isinstance(found, Via)
    assert (found.transport, found.host, found.port) == ('UDP', '192.0.2.10', 5070)
    assert dict(found.params) == {'branch': 'z9hG4bK1', 'rport': ''}


def test_uri_tool_shows_the_name_and_the_tag(desk) -> None:
    open_tab(desk, 'uri')
    desk.ui.type('uri-input', '"Support" <sip:2001@sip.example.com;transport=tcp>;tag=a1b2c3')

    assert 'Support' in str(desk.ui.find('uri-result').children[0].props['items'])
    assert 'tcp' in str(desk.ui.find('uri-params').children[0].props['items'])
    assert 'a1b2c3' in str(desk.ui.find('header-params').children[0].props['items'])


def test_sdp_inspector_points_out_problems(desk) -> None:
    open_tab(desk, 'trace')
    desk.ui.type('trace-input', 'v=0\nc=IN IP4 0.0.0.0\nm=audio 4000 RTP/AVP 0\n')

    assert 'c=0.0.0.0' in ' '.join(desk.ui.texts())


def test_message_inspector_shows_the_first_line(desk) -> None:
    open_tab(desk, 'trace')
    desk.ui.type('trace-input', INVITE)
    assert 'sip:1002@10.0.0.5' in str(desk.ui.find('sip-table').props['html'])

    with pytest.raises(LookupError):
        desk.ui.find('trace-finding-0')  # not a call without an answer

    assert desk.ui.find('sdp-media-0')


def test_text_that_is_not_sip_says_so(desk) -> None:
    open_tab(desk, 'trace')
    desk.ui.type('trace-input', 'hello')

    assert desk.ui.find('trace-none')


def test_dialplan_tester_shows_the_error(desk) -> None:
    open_tab(desk, 'dialplan')
    desk.ui.type('dial-input', 'tel:')

    assert desk.ui.find('dial-error').props['text'] == 'Digite um número ou uma URI SIP'


def test_one_button_runs_every_network_test(desk, monkeypatch) -> None:
    asked = {}

    def fake(name, report):
        def run(host, *port):
            asked[name] = (host, *port)
            return report

        return run

    monkeypatch.setattr(
        net, 'check', fake('dns', net.Report('pbx.test', 5060, (), '', (), '', 1.0, ''))
    )
    monkeypatch.setattr(net, 'tls_check', fake('tls', net.TlsReport('pbx.test', 5061, error='x')))
    monkeypatch.setattr(net, 'stun', fake('nat', net.NatReport('stun.test', '', '', error='x')))
    monkeypatch.setattr('sonare.tools.state.sip_alg', fake('alg', alg.AlgReport('pbx.test:5060')))
    monkeypatch.setattr('sonare.tools.state.path_mtu', fake('mtu', mtu.MtuReport('pbx.test:5060')))
    open_tab(desk, 'net')
    desk.ui.type('net-host', 'pbx.test')
    desk.ui.click('net-check')
    desk.ui.settle()

    # the usual pair of ports, and no NAT test without a STUN server
    ports = {'dns': 5060, 'tls': 5061, 'alg': 5060, 'mtu': 5060}
    assert asked == {name: ('pbx.test', port) for name, port in ports.items()}

    desk.ui.type('stun-server', 'stun.test')
    desk.ui.click('net-check')
    desk.ui.settle()

    assert asked['nat'] == ('stun.test',)
    assert desk.state.tools.net_left == 0
    for key in ('net-report', 'tls-report', 'alg-report', 'mtu-report', 'nat-report'):
        assert desk.ui.find(key)


def test_net_check_runs_in_the_background_and_shows_the_report(desk, monkeypatch) -> None:
    # the port that answers is a plain one: TLS and SIP on it would only wait
    monkeypatch.setattr(net, 'tls_check', lambda *_: net.TlsReport('x', 1, error='x'))
    monkeypatch.setattr('sonare.tools.state.sip_alg', lambda *_: alg.AlgReport('x', error='x'))
    monkeypatch.setattr('sonare.tools.state.path_mtu', lambda *_: mtu.MtuReport('x', error='x'))
    open_tab(desk, 'net')
    desk.ui.type('net-host', 'pbx.test')
    desk.ui.type('net-port', '70000')
    desk.ui.click('net-check')
    assert desk.state.tools.net_error == 'A porta deve estar entre 1 e 65535'

    with socket.create_server(('127.0.0.1', 0)) as server:
        desk.ui.type('net-host', '127.0.0.1')
        desk.ui.type('net-port', str(server.getsockname()[1]))
        desk.ui.click('net-check')

    report = desk.state.tools.report
    assert report is not None
    assert report.tcp_ms is not None
    assert desk.state.tools.net_left == 0
    for each in ('net-report', 'tls-error', 'alg-error', 'mtu-error'):  # one button runs them all
        assert desk.ui.find(each)
    with pytest.raises(LookupError):
        desk.ui.find('nat-report')  # no STUN server was given


def test_engine_tab_asks_for_devices(desk) -> None:
    desk.emit(RUNNING)
    open_tab(desk, 'engine')
    desk.ui.click('devices-list')

    assert desk.engine.commands[-1] == ('list devices',)
    assert '1. PCMA/8000/1' in desk.ui.texts()


def test_dashboard_without_calls_shows_dashes_not_zeros(desk) -> None:
    desk.ui.navigate('home')

    texts = desk.ui.texts()
    assert 'Nenhuma chamada no período.' in texts
    assert 'Sem amostra de MOS no período.' in texts
    stats = {n.props['label']: n.props['value'] for n in _nodes(desk, 'stat')}
    assert stats['Taxa de sucesso'] == stats['MOS médio'] == stats['Tempo médio até atender'] == '—'


def test_dashboard_with_calls_shows_rates_and_charts(desk) -> None:
    desk.emit(
        CallEnded(record(ref='c1', mos=4.2, answer_time=2.0)),
        CallEnded(record(ref='c2', answered_at=None, code=486, reason='Busy Here')),
    )
    desk.ui.navigate('home')

    stats = {n.props['label']: n.props['value'] for n in _nodes(desk, 'stat')}
    assert stats['Taxa de sucesso'] == '50%'
    assert stats['MOS médio'] == '4,20'
    assert stats['Chamadas no período'] == '2'
    assert len(_nodes(desk, 'chart')) == 2


def test_statistics_period_is_remembered_and_shown_on_the_cards(desk) -> None:
    desk.ui.navigate('home')
    desk.ui.change('period', 'all')

    assert desk.store.get('dashboard.period') == 'all'
    assert desk.ui.find('codes').props['meta'] == 'Tudo'


def _nodes(desk, kind: str) -> list[Node]:
    return [n for n in iter_nodes(desk.ui.tree) if n.kind == kind]


def test_bandwidth_of_g711_at_20_ms_is_the_known_figure() -> None:
    ip, ethernet = calc.packet_kbps(64.0, 20)

    assert (round(ip, 1), round(ethernet, 1)) == (80.0, 87.2)


def test_g729_with_srtp_carries_the_authentication_tag() -> None:
    assert round(calc.packet_kbps(8.0, 20, srtp=True)[0], 1) == 28.0


def test_erlang_b_matches_the_published_table() -> None:
    assert calc.erlangs(100, 180) == 5.0
    assert calc.trunks_for(5.0, 0.01) == 11  # 5 Erl at 1% blocking
    assert calc.blocking(5.0, 11) < 0.01 < calc.blocking(5.0, 10)
    assert calc.trunks_for(0, 0.01) is None


def calculate(desk, name: str) -> dict[str, str]:
    """Opens one calculator, presses Calculate and gives the numbers it shows."""
    desk.ui.navigate('tools')
    desk.ui.click(f'tool-{name}')
    assert not _nodes(desk, 'stat')  # nothing before the button
    desk.ui.click('calc-run')
    return {n.props['label']: n.props['value'] for n in _nodes(desk, 'stat')}


def test_each_calculator_is_apart_and_answers_on_calculate(desk) -> None:
    band = calculate(desk, 'bandwidth')
    assert band['Por chamada, cada sentido (IP)'] == '80,0 kbit/s'
    assert 'Troncos necessários' not in band
    assert calculate(desk, 'traffic')['Troncos necessários'] == '11'
    assert 4.0 < float(calculate(desk, 'mos')['MOS'].replace(',', '.')) < 4.5


def test_an_edit_hides_the_result_until_calculate_again(desk) -> None:
    calculate(desk, 'traffic')

    desk.ui.type('erl-calls', '0')
    assert not _nodes(desk, 'stat')
    desk.ui.click('calc-run')
    assert desk.ui.find('calc-error')

    desk.ui.type('erl-calls', '200')
    desk.ui.click('calc-run')
    assert _nodes(desk, 'stat')


# ---------------------------------------------------------------- MOS, timers, digest, subnet, STUN


def test_mos_falls_with_loss_delay_and_a_weaker_codec() -> None:
    _r, clean = formulas.mos('G.711', 20, 0, 0)

    assert 4.3 < clean < 4.5
    assert formulas.mos('G.711', 20, 0, 5)[1] < clean
    assert formulas.mos('G.711', 400, 0, 0)[1] < clean
    assert formulas.mos('G.729A', 20, 0, 0)[1] < clean
    assert formulas.mos('G.711', 20, 0, 100)[1] >= 1.0


def test_sip_timers_double_until_timer_b_and_stop_at_t2_for_other_requests() -> None:
    assert formulas.retransmissions(500, invite=True) == [
        500, 1500, 3500, 7500, 15500, 31500, 32000,
    ]  # fmt: skip
    other = formulas.retransmissions(500, invite=False)
    assert other[:5] == [500, 1500, 3500, 7500, 11500]
    assert other[-1] == 32000


def test_digest_matches_the_example_of_rfc_2617() -> None:
    response = formulas.digest(
        'Mufasa', 'testrealm@host.com', 'Circle Of Life', 'GET', '/dir/index.html',
        'dcd98b7102dd2f0e8b11d0f600bfb0c093', qop='auth', nc='00000001', cnonce='0a4f113b',
    )  # fmt: skip

    assert response == '6629fae49393a05397450978507c4ef1'


def test_subnet_gives_the_range_and_refuses_what_is_not_an_address() -> None:
    net24 = formulas.subnet('192.168.1.10/24')

    assert (net24.network, net24.mask, net24.broadcast) == (
        '192.168.1.0/24', '255.255.255.0', '192.168.1.255',
    )  # fmt: skip
    assert (net24.first, net24.last, net24.hosts, net24.private) == (
        '192.168.1.1', '192.168.1.254', 254, True,
    )  # fmt: skip
    assert formulas.subnet('8.8.8.8 255.255.255.255').hosts == 1
    with pytest.raises(ValueError, match='pbx'):
        formulas.subnet('pbx.test')


@pytest.mark.parametrize('rewrite', [False, True])
def test_sip_alg_shows_only_what_was_rewritten(rewrite: bool) -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind(('127.0.0.1', 0))
    port = server.getsockname()[1]

    def answer() -> None:
        data, sender = server.recvfrom(4096)
        back = data.decode().replace(data.decode().split('\r\n')[0], 'SIP/2.0 200 OK', 1)
        back = back.replace(';rport', f';received=203.0.113.7;rport={sender[1]}')
        if rewrite:
            back = back.replace(f'127.0.0.1:{sender[1]}', '203.0.113.7:61000')
        server.sendto(back.encode(), sender)

    thread = threading.Thread(target=answer)
    thread.start()
    try:
        report = alg.sip_alg('127.0.0.1', port)
        thread.join(2)
        silent = alg.sip_alg('127.0.0.1', port, timeout=0.1)
    finally:
        server.close()

    assert (report.answer, report.error, report.near) == ('SIP/2.0 200 OK', '', True)
    assert [name for name, _, _ in report.changed] == (['Via'] if rewrite else [])
    assert silent.error


@pytest.mark.parametrize(
    ('report', 'key'),
    [
        (alg.AlgReport('pbx.test:5060', error='no answer'), 'alg-error'),
        (alg.AlgReport('pbx.test:5060', changed=(('Via', 'a', 'b'),), near=True), 'alg-found'),
        (alg.AlgReport('pbx.test:5060', near=True), 'alg-near'),
        (alg.AlgReport('pbx.test:5060'), 'alg-clean'),
    ],
)
def test_sip_alg_result_on_screen(desk, report: alg.AlgReport, key: str) -> None:
    open_tab(desk, 'net')
    session = desk.ui.session
    session.submit(session.apply_handler, ToolsState.alg_done, UNSET, report).result()
    desk.ui.settle()

    assert desk.ui.find(key)


@pytest.mark.parametrize(('limit', 'found'), [(9000, 1500), (1200, 1228)])
def test_mtu_is_the_largest_packet_answered(monkeypatch, limit: int, found: int) -> None:
    monkeypatch.setattr(mtu, 'MIN_WAIT_S', 0.05)
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind(('127.0.0.1', 0))
    port = server.getsockname()[1]

    def answer() -> None:
        while (got := server.recvfrom(9000))[0]:
            if len(got[0]) <= limit:
                server.sendto(b'SIP/2.0 200 OK\r\n\r\n', got[1])

    thread = threading.Thread(target=answer)
    thread.start()
    try:
        report = mtu.path_mtu('127.0.0.1', port)
    finally:
        server.sendto(b'', ('127.0.0.1', port))
        thread.join(2)
        server.close()

    assert report == mtu.MtuReport(f'127.0.0.1:{port}', found, found - 28)


def test_mtu_says_when_the_network_refused_the_size(monkeypatch) -> None:
    def ask(path: mtu.Path, packet: int, wait: float) -> int:
        if packet > 1400:
            raise OSError(errno.EMSGSIZE, 'Message too long')
        return packet or 400

    monkeypatch.setattr(mtu.Path, 'ask', ask)

    assert mtu.path_mtu('127.0.0.1', 5060) == mtu.MtuReport('127.0.0.1:5060', 1400, 1372, told=True)


@pytest.mark.parametrize('size', [500, 1099, 1100, 1472])
def test_an_options_is_padded_to_the_exact_size(size: int) -> None:
    sent = mtu.padded(alg.request('pbx.test', 5060, '10.0.0.2:5062')[0].encode(), size)
    head, _, body = sent.partition(b'\r\n\r\n')

    assert len(sent) == size
    assert int(head.rpartition(b':')[2]) == len(body)


@pytest.mark.parametrize(
    ('report', 'key'),
    [
        (mtu.MtuReport('pbx.test:5060', error='no answer'), 'mtu-error'),
        (mtu.MtuReport('pbx.test:5060', 1500, 1472), 'mtu-full'),
        (mtu.MtuReport('pbx.test:5060', 1400, 1372, told=True), 'mtu-small'),
        (mtu.MtuReport('pbx.test:5060', 1400, 1372), 'mtu-silent'),
    ],
)
def test_mtu_result_on_screen(desk, report: mtu.MtuReport, key: str) -> None:
    open_tab(desk, 'net')
    session = desk.ui.session
    session.submit(session.apply_handler, ToolsState.mtu_done, UNSET, report).result()
    desk.ui.settle()

    assert desk.ui.find(key)


def test_stun_reports_the_address_seen_from_outside_and_a_silent_server() -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind(('127.0.0.1', 0))
    port = server.getsockname()[1]

    def answer() -> None:
        data, sender = server.recvfrom(2048)
        mapped = struct.pack(
            '!BBHI', 0, 1, 40000 ^ (net.STUN_MAGIC >> 16),
            int.from_bytes(socket.inet_aton('198.51.100.4')) ^ net.STUN_MAGIC,
        )  # fmt: skip
        attribute = struct.pack('!HH', net.XOR_MAPPED, len(mapped)) + mapped
        head = struct.pack('!HHI', net.STUN_SUCCESS, len(attribute), net.STUN_MAGIC)
        server.sendto(head + data[8:20] + attribute, sender)

    thread = threading.Thread(target=answer)
    thread.start()
    try:
        report = net.stun(f'127.0.0.1:{port}')
        thread.join(2)
        silent = net.stun(f'127.0.0.1:{port}', timeout=0.2)
    finally:
        server.close()

    assert (report.public, report.behind_nat, report.error) == ('198.51.100.4:40000', True, '')
    assert report.local.startswith('127.0.0.1:')
    assert silent.public == ''
    assert silent.error


def test_tls_test_reports_a_port_that_refuses_instead_of_raising() -> None:
    closed = socket.socket()
    closed.bind(('127.0.0.1', 0))
    port = closed.getsockname()[1]
    closed.close()

    report = net.tls_check('127.0.0.1', port, timeout=0.5)

    assert report.error
    assert not report.subject


def test_timers_subnet_and_digest_answer_on_calculate(desk) -> None:
    calculate(desk, 'timers')
    assert any('0,5 · 1,5 · 3,5' in str(n.props) for n in _nodes(desk, 'description-list'))
    calculate(desk, 'subnet')
    assert any('192.168.1.255' in str(n.props) for n in _nodes(desk, 'description-list'))
    calculate(desk, 'digest')
    assert desk.ui.find('calc-error')  # the fields start empty


def test_enter_calculates_in_every_text_field(desk) -> None:
    desk.ui.navigate('tools')
    for name in CALCULATORS:
        desk.ui.click(f'tool-{name}')
        fields = _nodes(desk, 'input')
        assert fields
        assert all('submit' in field.events for field in fields), name


def test_the_trace_tab_draws_a_pasted_trace(desk) -> None:
    desk.ui.navigate('tools')
    desk.ui.click('tool-trace')
    desk.ui.type(
        'trace-input',
        '2026/12/22 10:00:00.1 10.0.0.2:5070 -> 93.184.216.34:5060\n'
        'INVITE sip:1002@pbx.test SIP/2.0\nCSeq: 1 INVITE\n\n'
        '2026/12/22 10:00:00.3 93.184.216.34:5060 -> 10.0.0.2:5070\n'
        'SIP/2.0 486 Busy Here\nCSeq: 1 INVITE\n',
    )
    assert desk.ui.find('ladder')
    assert '486' in desk.ui.find('trace-finding-0').props['title']
    assert desk.ui.find('trace-input')
    desk.ui.click('sip-copy')  # the first message, without choosing one
    copied = [str(patch[1]) for patch in desk.ui.patches if patch[0] == 'copy']
    assert copied[-1].startswith('INVITE sip:1002@pbx.test')
    desk.ui.click('trace-clear')
    with pytest.raises(LookupError):
        desk.ui.find('ladder')

    desk.ui.click('tool-net')
    assert desk.ui.find('net-check')
    assert desk.ui.find('stun-server')


BUSY_TRACE = (
    '2026/12/22 10:00:00.1 10.0.0.2:5070 -> 93.184.216.34:5060\n'
    'INVITE sip:1002@pbx.test SIP/2.0\nCall-ID: a\nCSeq: 1 INVITE\n\n'
    '2026/12/22 10:00:00.3 93.184.216.34:5060 -> 10.0.0.2:5070\n'
    'SIP/2.0 {answer}\nCall-ID: a\nCSeq: 1 INVITE\n'
)


TWO_ANSWERS = BUSY_TRACE.format(answer='401 Unauthorized') + (
    '2026/12/22 10:00:00.900000 93.184.216.34:5060 -> 10.0.0.2:5060\n'
    'SIP/2.0 503 Service Unavailable\nCall-ID: a\nCSeq: 2 INVITE\n'
)


def test_a_trace_has_the_tabs_of_a_call(desk) -> None:
    open_tab(desk, 'trace')
    desk.ui.type('trace-input', BUSY_TRACE.format(answer='486 Busy Here'))

    desk.ui.change('tool-trace-tab', 'timing')
    assert '486 Busy Here · 200 ms' in str(desk.ui.find('timing-rows').props['html'])
    desk.ui.change('tool-trace-tab', 'dialog')
    assert '93.184.216.34:5060' in str(desk.ui.find('dialog-rows').props['html'])
    desk.ui.change('tool-trace-tab', 'log')
    assert len(desk.ui.find('call-log').props['lines']) == 2
    desk.ui.change('tool-trace-tab', 'rtp')
    assert 'Sem RTP aqui' in json.dumps(desk.ui.tree.to_json(), ensure_ascii=False)


def test_two_traces_are_compared(desk) -> None:
    open_tab(desk, 'trace')
    desk.ui.type('trace-input', BUSY_TRACE.format(answer='486 Busy Here'))
    desk.ui.click('trace-compare')
    with pytest.raises(LookupError):
        desk.ui.find('compare-rows')

    desk.ui.type('other-input', BUSY_TRACE.format(answer='404 Not Found'))

    html = str(desk.ui.find('compare-rows').props['html'])
    assert '486 Busy Here' in html
    assert '404 Not Found' in html
    desk.ui.type('other-input', TWO_ANSWERS)
    html = str(desk.ui.find('compare-rows').props['html'])
    assert '503 Service Unavailable' in html  # the 401 before it is not the answer
    assert desk.ui.find('there-ladder')
    desk.ui.change('compare-tab', 'timing')
    assert desk.ui.find('here-timing-rows')
    assert desk.ui.find('there-timing-rows')
    desk.ui.click('trace-compare')
    assert desk.ui.find('ladder')
