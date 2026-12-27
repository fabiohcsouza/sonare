"""ISUP encoder and the SIP-I bodies built from it: round trips, vectors, error cases."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from sonare.telephony import isup_bodies
from sonare.telephony.models import Account
from sonare.tools import isup, isup_encode

# -- round-trip: every message type through the decoder --


def test_iam_round_trip() -> None:
    msg = isup_encode.iam('5511987654321', '1133334444', hop=20, category=0x0A, medium=0x03)
    decoded = isup.decode(msg)

    assert decoded.name == 'IAM'
    assert not decoded.cut
    assert decoded.called == '5511987654321'
    assert decoded.calling == '1133334444'
    rows = dict(decoded.rows)
    assert any('5511987654321' in v for v in rows.values())
    assert any('1133334444' in v for v in rows.values())
    assert any(v == '20' for v in rows.values())  # hop counter


def test_iam_minimal() -> None:
    """IAM with only the called number, no optional params."""
    msg = isup_encode.iam('1234', nature_called=4)  # international
    decoded = isup.decode(msg)

    assert decoded.name == 'IAM'
    assert not decoded.cut
    assert decoded.called == '1234'
    assert decoded.calling == ''


def test_acm_round_trip() -> None:
    decoded = isup.decode(isup_encode.acm(charge=2, called_status=1))

    assert decoded.name == 'ACM'
    assert not decoded.cut
    rows = dict(decoded.rows)
    assert any('charge' in v.lower() or 'cobrança' in v.lower() for v in rows.values())


def test_anm_round_trip() -> None:
    decoded = isup.decode(isup_encode.anm())

    assert decoded.name == 'ANM'
    assert not decoded.cut


def test_cpg_round_trip() -> None:
    decoded = isup.decode(isup_encode.cpg(event=2))

    assert decoded.name == 'CPG'
    assert not decoded.cut
    rows = dict(decoded.rows)
    assert any('progress' in v.lower() or 'andamento' in v.lower() for v in rows.values())


def test_rel_round_trip() -> None:
    decoded = isup.decode(isup_encode.rel(cause=17, location=4))

    assert decoded.name == 'REL'
    assert not decoded.cut
    assert decoded.cause == 17


def test_rlc_round_trip() -> None:
    decoded = isup.decode(isup_encode.rlc())

    assert decoded.name == 'RLC'
    assert not decoded.cut


# -- known-good hex vector --


def test_iam_matches_known_vector() -> None:
    """The encoder produces an IAM whose decoded fields match the reference."""
    ref = bytes.fromhex(
        '01 10 60 01 0a 03 02 0b 09 83 90 55 11 89 67 45 23 01'
        ' 0a 07 03 13 11 33 33 44 44 3d 01 14 00'
    )
    # The ref uses nature=3, category=0x0A, medium=0x03,
    # presentation=1 (restricted), screening=3 (network), hop=20.
    msg = isup_encode.iam(
        '5511987654321',
        '1133334444',
        category=0x0A,
        medium=0x03,
        nature_called=3,
        nature_calling=3,
        presentation=1,
        screening=3,
        hop=20,
    )
    decoded = isup.decode(msg)
    ref_decoded = isup.decode(ref)

    assert decoded.name == ref_decoded.name
    assert decoded.called == ref_decoded.called
    assert decoded.calling == ref_decoded.calling
    assert decoded.cause == ref_decoded.cause
    assert not decoded.cut
    assert not ref_decoded.cut


# -- invalid digits --


def test_bcd_rejects_non_decimal() -> None:
    with pytest.raises(ValueError, match='decimal'):
        isup_encode._bcd_encode('12A4')


def test_bcd_rejects_empty() -> None:
    with pytest.raises(ValueError, match='decimal'):
        isup_encode._bcd_encode('')


# -- the body as it rides in SIP (RFC 3204, 4) --


class Phone:
    """What isup_bodies reads of a phone: its user, and the SIP-I option of its account."""

    def __init__(self, *, sipi: bool = False) -> None:
        self.settings = SimpleNamespace(user='1133334444')
        isup_bodies.enable(self, Account('a', 'A', 'pbx.test', '1133334444', sipi=sipi))


SIP_I, NO_SIP_I = Phone(sipi=True), Phone()


def test_a_sip_i_account_sends_the_isup_with_its_headers() -> None:
    (body,) = isup_bodies.iam(SIP_I, '+55 (11) 98765-4321')

    assert body.content_type == 'application/ISUP;version=itu-t92+'
    assert body.disposition == 'signal;handling=optional'
    decoded = isup.decode(body.data)
    assert (decoded.name, decoded.called, decoded.calling) == ('IAM', '5511987654321', '1133334444')


def test_an_account_without_sip_i_sends_nothing() -> None:
    assert isup_bodies.iam(NO_SIP_I, '5511987654321') == ()
    assert isup_bodies.anm(NO_SIP_I) == isup_bodies.rel(NO_SIP_I) == ()


@pytest.mark.parametrize('target', ['sip:bob@pbx.test', 'bob@pbx.test', 'support', '123*#'])
def test_a_target_that_is_not_a_number_calls_without_isup_and_says_so(
    target: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level('INFO', logger='sonare.telephony.isup_bodies'):
        assert isup_bodies.iam(SIP_I, target) == ()

    assert [r.getMessage() for r in caplog.records] == [
        f'SIP-I: {target} is not a phone number, the call goes without ISUP'
    ]


def test_the_bodies_of_each_message_of_a_call() -> None:
    answers = [
        isup.decode(b.data).name for code in (200, 180) for b in isup_bodies.answer(SIP_I, code)
    ]
    causes = [
        isup.decode(b.data).cause for code in (486, None) for b in isup_bodies.rel(SIP_I, code)
    ]

    assert answers == ['ANM', 'ACM']
    assert causes == [17, 16]  # 486: user busy; hang up: normal clearing
    assert isup_bodies.answer(SIP_I, 183) == isup_bodies.answer(NO_SIP_I, 486) == ()


# -- SIP to ISUP cause mapping --


@pytest.mark.parametrize(
    ('sip', 'cause'),
    [
        (404, 1),  # not found → unallocated number
        (486, 17),  # busy here → user busy
        (408, 18),  # request timeout → no user responding
        (480, 19),  # temporarily unavailable → no answer
        (403, 21),  # forbidden → call rejected
        (410, 22),  # gone → number changed
        (502, 27),  # bad gateway → destination out of order
        (484, 28),  # address incomplete → invalid number
        (503, 34),  # service unavailable → no circuit
        (488, 65),  # not acceptable here → bearer not implemented
        (504, 102),  # server timeout → timer expired
        (487, 16),  # request terminated → normal clearing
        (400, 41),  # bad request → temporary failure
        (500, 41),  # internal server error → temporary failure
        (999, 31),  # unknown → unspecified
    ],
)
def test_sip_to_isup_cause(sip: int, cause: int) -> None:
    assert isup_encode.sip_to_isup_cause(sip) == cause


# -- BCD encoding --


def test_bcd_even_digits() -> None:
    assert isup_encode._bcd_encode('1234') == bytes.fromhex('21 43')


def test_bcd_odd_digits() -> None:
    assert isup_encode._bcd_encode('12345') == bytes.fromhex('21 43 05')


def test_iam_marks_a_number_with_plus_as_international() -> None:
    def natures(data: bytes) -> tuple[int, int]:
        calling = 9 + data[8]  # the optional calling number follows the called one
        return data[9] & 0x7F, data[calling + 2] & 0x7F

    phone = Phone(sipi=True)
    phone.settings = SimpleNamespace(user='+5511999999999')
    (body,) = isup_bodies.iam(phone, '+1 (212) 555-0100')
    assert natures(body.data) == (4, 4)  # international
    (national,) = isup_bodies.iam(phone, '2125550100')
    assert natures(national.data) == (3, 4)
