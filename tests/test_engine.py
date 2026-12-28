"""The real engine: two local accounts, no server, one calls the other."""

import asyncio
import contextlib
import queue
import threading
import time
import wave
from collections import defaultdict
from dataclasses import dataclass, field, replace
from types import SimpleNamespace
from typing import TYPE_CHECKING, override

import pytest
from simple_phone import AsyncPhone, Body, Call, PhoneError

from sonare.telephony.engine import SipEngine
from sonare.telephony.models import (
    Account,
    AccountFailed,
    AccountOpened,
    CallChanged,
    CallEnded,
    CallInfo,
    CallRecord,
    CommandFailed,
    DialRule,
    DtmfEnded,
    DtmfSeen,
    EngineConfig,
    EngineStarted,
    Event,
    LevelsSeen,
    LogSeen,
    PresenceChanged,
    RequestResult,
    SipMsg,
    SipSeen,
    TextSeen,
    TransferProgress,
    TypingSeen,
)
from sonare.tools import isup

if TYPE_CHECKING:
    from collections.abc import Callable

pytestmark = pytest.mark.sip


def wait_for[E: Event](engine: SipEngine, kind: type[E], match=lambda e: True, timeout=15.0) -> E:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            event = engine.events.get(timeout=0.2)
        except queue.Empty:
            continue
        assert not isinstance(event, CommandFailed), event
        if isinstance(event, kind) and match(event):
            return event
    raise AssertionError(f'nenhum {kind.__name__} em {timeout:g}s')


@pytest.fixture
def engine():
    engine = SipEngine(audio=False, sip_port=15070)
    alice = Account(id='alice', label='Alice', server='127.0.0.1', user='alice', register=False)
    bob = Account(id='bob', label='Bob', server='127.0.0.1', user='bob', register=False)
    engine.start([(alice, None), (bob, None)])
    wait_for(engine, EngineStarted)
    yield engine
    engine.stop()


def test_recording_has_a_channel_per_side_and_the_levels_come_back(
    engine: SipEngine, tmp_path
) -> None:
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'bob')
    engine.dial('alice', engine._phones['bob'].uri)
    engine.answer(wait_for(engine, CallChanged, lambda e: e.call.incoming).call.ref)
    ref = wait_for(
        engine, CallChanged, lambda e: not e.call.incoming and e.call.state == 'CONFIRMED'
    ).call.ref
    path = tmp_path / 'call.wav'
    engine.record(ref, str(path))
    engine.levels(ref)
    seen = wait_for(engine, LevelsSeen)
    assert seen.ref == ref
    assert 0 <= seen.received <= 100
    time.sleep(0.3)
    engine.hangup(ref)
    wait_for(engine, CallEnded, lambda e: e.record.ref == ref)
    engine.levels(ref)  # the call is gone: no error
    with wave.open(str(path), 'rb') as audio:
        assert audio.getnchannels() == 2


def test_call_between_two_local_accounts_is_answered_and_recorded(engine: SipEngine) -> None:
    deadline = time.monotonic() + 10
    while 'bob' not in engine._phones and time.monotonic() < deadline:
        time.sleep(0.05)
    engine.dial('alice', engine._phones['bob'].uri)

    ringing = wait_for(engine, CallChanged, lambda e: e.call.incoming)
    assert ringing.call.account_id == 'bob'
    engine.answer(ringing.call.ref)
    confirmed = wait_for(
        engine, CallChanged, lambda e: not e.call.incoming and e.call.state == 'CONFIRMED'
    )
    assert confirmed.call.answered_at is not None

    engine.hold(confirmed.call.ref, True)
    wait_for(engine, CallChanged, lambda e: e.call.ref == confirmed.call.ref and e.call.held)
    engine.hangup(confirmed.call.ref)

    records = {
        wait_for(engine, CallEnded).record.account_id,
        wait_for(engine, CallEnded).record.account_id,
    }
    assert records == {'alice', 'bob'}


def test_srtp_without_tls_refuses_the_call_instead_of_sending_keys_in_clear(
    engine: SipEngine,
) -> None:
    erin = Account(
        id='erin', label='Erin', server='127.0.0.1', user='erin', register=False, srtp='optional'
    )
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'bob')
    engine.open_account(erin, None)
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'erin')

    engine.dial('erin', engine._phones['bob'].uri)

    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        event = engine.events.get(timeout=5)
        assert not (isinstance(event, SipSeen) and event.message.method == 'INVITE')
        if isinstance(event, CommandFailed):
            assert (event.action, 'secure' in event.error) == ('dial', True)
            return
    raise AssertionError('the dial was not refused')


def test_a_contact_followed_before_its_account_is_open_waits_for_it(engine: SipEngine) -> None:
    # the contacts subscribe on EngineStarted, which comes before the accounts are open
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'bob')
    carol = Account(id='carol', label='Carol', server='127.0.0.1', user='carol', register=False)
    engine.subscribe('carol', engine._phones['bob'].uri)
    engine.unsubscribe('carol', 'nobody@127.0.0.1')  # nothing to undo yet, and no error
    engine.open_account(carol, None)
    wait_for(engine, PresenceChanged, lambda e: e.account_id == 'carol')  # no CommandFailed


def test_command_on_a_finished_call_fails_without_raising(engine: SipEngine) -> None:
    engine.hangup('nao-existe')

    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        event = engine.events.get(timeout=5)
        if isinstance(event, CommandFailed):
            assert event.action == 'hang up'
            return
    raise AssertionError('faltou o CommandFailed')


def test_open_account_reports_its_address_and_routes_numbers_by_its_rules() -> None:
    engine = SipEngine(audio=False, sip_port=15080)
    carol = Account(
        id='carol', label='Carol', server='127.0.0.1', user='carol', kind='local',
        prefix='${p}', dial_rules=(DialRule('strip_prefix', '0'),), max_calls=1,
    )  # fmt: skip
    engine.set_variables({'p': '9'})
    engine.start([(carol, None)])
    try:
        opened = wait_for(engine, AccountOpened)
        assert opened.account_id == 'carol'
        assert opened.address.endswith(':15081')
        assert engine.route('carol', '0123') == '9123'
        engine.reconfigure(EngineConfig(sip_port=15090), [(carol, None)])
        assert wait_for(engine, AccountOpened).address.endswith(':15091')
    finally:
        engine.stop()


def test_amd_and_rtt_of_the_account_reach_simple_phone(engine: SipEngine) -> None:
    dave = Account(
        id='dave', label='Dave', server='127.0.0.1', user='dave', register=False,
        amd=True, rtt=True,
    )  # fmt: skip
    engine.open_account(dave, None)
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'dave')

    on, off = engine._phones['dave'].settings, engine._phones['alice'].settings
    assert (on.amd, on.text) == (True, True)
    assert (off.amd, off.text) == (False, False)

    deadline = time.monotonic() + 10
    while 'bob' not in engine._phones and time.monotonic() < deadline:
        time.sleep(0.05)
    engine.dial('dave', engine._phones['bob'].uri)
    engine.answer(wait_for(engine, CallChanged, lambda e: e.call.incoming).call.ref)
    verdict = wait_for(engine, LogSeen, lambda e: e.text.startswith('AMD: '))
    assert 'bob' in verdict.text


def test_call_event_without_a_call_is_ignored_instead_of_raising() -> None:
    engine = SipEngine(audio=False, sip_port=15095)
    event = object.__new__(Call.Stats)  # simple-phone drops this after a transfer
    object.__setattr__(event, 'call', None)
    object.__setattr__(event, 'phone', SimpleNamespace(account_id='alice'))

    engine._on_event(event)

    assert engine.events.empty()


def test_received_info_becomes_a_log_line_for_its_call() -> None:
    engine = SipEngine(audio=False, sip_port=15096)
    event = Call.Info(
        bodies=[Body('text/plain', b'hello')],
        call=SimpleNamespace(ref='r1'),
        phone=SimpleNamespace(account_id='alice'),
    )

    engine._on_event(event)

    seen = engine.events.get_nowait()
    assert isinstance(seen, LogSeen)
    assert (seen.source, seen.ref) == ('call', 'r1')
    assert 'text/plain' in seen.text
    assert 'hello' in seen.text


def test_saving_an_open_account_reopens_it_on_the_new_port(engine: SipEngine) -> None:
    alice = Account(
        id='alice', label='Alice', server='127.0.0.1', user='alice', register=False,
        local_port=15079,
    )  # fmt: skip
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'bob')  # both already open

    engine.open_account(alice, None)

    opened = wait_for(engine, AccountOpened, lambda e: e.account_id == 'alice')
    assert opened.address.endswith(':15079')


def test_closing_an_account_lets_it_open_again(engine: SipEngine) -> None:
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'bob')  # both already open
    engine.close_account('bob')
    deadline = time.monotonic() + 5
    while 'bob' in engine._phones and time.monotonic() < deadline:
        time.sleep(0.05)
    bob = Account(id='bob', label='Bob', server='127.0.0.1', user='bob', register=False)

    engine.open_account(bob, None)

    wait_for(engine, AccountOpened, lambda e: e.account_id == 'bob')


def test_closing_one_account_keeps_the_calls_of_the_others(engine: SipEngine) -> None:
    carol = Account(id='carol', label='Carol', server='127.0.0.1', user='carol', register=False)
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'bob')  # both already open
    engine.open_account(carol, None)
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'carol')
    ref = incoming_at_bob(engine)
    engine.answer(ref)
    wait_for(engine, CallChanged, lambda e: e.call.ref == ref and e.call.state == 'CONFIRMED')

    engine.close_account('carol')
    deadline = time.monotonic() + 5
    while 'carol' in engine._phones and time.monotonic() < deadline:
        time.sleep(0.05)
    time.sleep(1)

    assert 'carol' not in engine._phones
    assert ref in engine._calls
    seen = []
    while not engine.events.empty():
        seen.append(engine.events.get_nowait())
    assert not any(isinstance(e, CallEnded) for e in seen)


def test_attended_transfer_leaves_the_other_two_in_a_call_they_can_hang_up(
    engine: SipEngine,
) -> None:
    """Alice calls Bob, Bob consults Carol and completes: Bob is out, Alice talks to Carol."""
    carol = Account(id='carol', label='Carol', server='127.0.0.1', user='carol', register=False)
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'bob')
    engine.open_account(carol, None)
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'carol')

    first = incoming_at_bob(engine)
    engine.answer(first)
    wait_for(engine, CallChanged, lambda e: e.call.ref == first and e.call.state == 'CONFIRMED')
    engine.dial('bob', engine._phones['carol'].uri)
    ringing = wait_for(engine, CallChanged, lambda e: e.call.account_id == 'carol')
    engine.answer(ringing.call.ref)
    consult = wait_for(
        engine,
        CallChanged,
        lambda e: (
            e.call.account_id == 'bob' and not e.call.incoming and e.call.state == 'CONFIRMED'
        ),
    ).call.ref

    seen: list[Event] = []

    def until(done: Callable[[], bool]) -> None:
        deadline = time.monotonic() + 15
        while not done() and time.monotonic() < deadline:
            with contextlib.suppress(queue.Empty):
                seen.append(engine.events.get(timeout=0.2))
        assert done()

    def ended() -> dict[str, CallRecord]:
        return {e.record.ref: e.record for e in seen if isinstance(e, CallEnded)}

    def moved() -> dict[str, CallInfo]:
        """The calls the transfer started, answered, by account."""
        return {
            e.call.account_id: e.call
            for e in seen
            if isinstance(e, CallChanged) and e.call.transferred and e.call.state == 'CONFIRMED'
        }

    engine.attended_transfer(first, consult)

    until(lambda: any(isinstance(e, TransferProgress) and e.final for e in seen))
    assert [
        (e.ref, e.success) for e in seen if isinstance(e, TransferProgress) and e.final
    ] == [(first, True)]  # fmt: skip
    engine.hangup(first)  # what the app does on success
    until(lambda: set(moved()) == {'alice', 'carol'} and {first, consult} <= set(ended()))
    assert not [c for c in engine._calls.values() if c.phone.account_id == 'bob']
    calls = moved()
    assert (calls['alice'].incoming, calls['carol'].incoming) == (False, True)
    assert not any(isinstance(e, CallChanged) and e.call.transferred and e.call.ringing
                   for e in seen)  # fmt: skip

    engine.hangup(calls['alice'].ref)

    until(lambda: {calls['alice'].ref, calls['carol'].ref} <= set(ended()))
    assert ended()[calls['carol'].ref].answered_at is not None
    assert not engine._calls
    assert not engine._transferred


# ---------------------------------------------------------------- DTMF, ring, 183, 480, delay


def incoming_at_bob(engine: SipEngine) -> str:
    """Alice calls Bob; returns the call on Bob's side, ringing."""
    deadline = time.monotonic() + 10
    while 'bob' not in engine._phones and time.monotonic() < deadline:
        time.sleep(0.05)
    engine.dial('alice', engine._phones['bob'].uri)
    return wait_for(engine, CallChanged, lambda e: e.call.incoming).call.ref


def leg(engine: SipEngine, account_id: str) -> str:
    return next(r for r, c in engine._calls.items() if c.phone.account_id == account_id)


def test_without_a_sound_card_the_accounts_still_open(monkeypatch: pytest.MonkeyPatch) -> None:
    whole = SipEngine._anchor_phone

    def no_card(self: SipEngine, port: int, card: bool):
        if card:
            raise PhoneError('Unable to find default audio device')
        return whole(self, port, card)

    monkeypatch.setattr(SipEngine, '_anchor_phone', no_card)
    engine = SipEngine(sip_port=15125)
    alice = Account(id='alice', label='Alice', server='127.0.0.1', user='alice', register=False)
    engine.start([(alice, None)])
    try:
        failed = engine.events.get(timeout=15)
        assert isinstance(failed, CommandFailed)
        assert 'without sound' in failed.error
        wait_for(engine, EngineStarted)
        assert wait_for(engine, AccountOpened).account_id == 'alice'
        assert not engine._audible
    finally:
        engine.stop()


def test_a_server_name_that_does_not_exist_is_a_state_of_the_account() -> None:
    engine = SipEngine(audio=False, sip_port=15135)
    lost = Account(id='lost', label='Lost', server='pbx.invalid', user='1001')
    engine.start([(lost, 'x')])
    try:
        # `wait_for` refuses a CommandFailed, which is what opens the notice
        failed = wait_for(engine, AccountFailed, timeout=30)
        assert (failed.account_id, failed.error) == (
            'lost', 'Nome do servidor não encontrado no DNS',
        )  # fmt: skip
        engine.options('lost', 'sip:pbx.invalid', 'ping')  # the keep-alive of the account
        result = wait_for(engine, RequestResult, timeout=30)
        assert (result.code, result.reason) == (None, 'Nome do servidor não encontrado no DNS')
    finally:
        engine.stop()


def test_dtmf_goes_out_by_the_method_of_the_account() -> None:
    engine = SipEngine(audio=False, sip_port=15110)
    alice = Account(
        id='alice', label='Alice', server='127.0.0.1', user='alice', register=False, dtmf='info'
    )
    bob = Account(id='bob', label='Bob', server='127.0.0.1', user='bob', register=False)
    engine.start([(alice, None), (bob, None)])
    try:
        wait_for(engine, EngineStarted)
        engine.answer(incoming_at_bob(engine))
        wait_for(engine, CallChanged, lambda e: not e.call.incoming and e.call.state == 'CONFIRMED')

        engine.dtmf(leg(engine, 'alice'), '5')

        sent = wait_for(engine, SipSeen, lambda e: e.message.method == 'INFO')
        assert sent.account_id == 'alice'
        got = wait_for(engine, DtmfSeen, lambda e: not e.digit.sent).digit
        assert (got.digit, got.method) == ('5', 'info')
    finally:
        engine.stop()


def test_digits_come_with_direction_method_and_duration() -> None:
    engine = SipEngine(audio=False, sip_port=15115)
    engine.start(
        [
            (Account(id=n, label=n, server='127.0.0.1', user=n, register=False), None)
            for n in ('alice', 'bob')
        ]
    )
    try:
        wait_for(engine, EngineStarted)
        engine.answer(incoming_at_bob(engine))
        wait_for(engine, CallChanged, lambda e: not e.call.incoming and e.call.state == 'CONFIRMED')

        engine.dtmf(leg(engine, 'alice'), '7')

        # the two legs report in any order: read until the last of the three
        seen: list[DtmfSeen] = []
        ended = None
        deadline = time.monotonic() + 10
        while (ended is None or len(seen) < 2) and time.monotonic() < deadline:
            event = engine.events.get(timeout=10)
            if isinstance(event, DtmfSeen):
                seen.append(event)
            elif isinstance(event, DtmfEnded):
                ended = event
        sent, got = sorted((e.digit for e in seen), key=lambda d: not d.sent)
        assert (sent.digit, sent.sent, sent.method) == ('7', True, 'rfc4733')
        assert (sent.duration_ms or 0) > 0
        assert (got.digit, got.sent, got.method) == ('7', False, 'rfc4733')
        assert ended is not None
        assert (ended.duration_ms or 0) > 0
    finally:
        engine.stop()


@dataclass
class Speaker:
    started: threading.Event = field(default_factory=threading.Event)
    stopped: threading.Event = field(default_factory=threading.Event)
    plays: list[tuple[str, bool]] = field(default_factory=list)


@pytest.fixture
def audible(monkeypatch: pytest.MonkeyPatch) -> Speaker:
    """Pretends there is a speaker and swaps simple-phone's `play` for one that waits."""
    seen = Speaker()

    async def play(self, path, loop=False):
        seen.plays.append((path, loop))
        if not loop:
            return
        seen.started.set()
        try:
            await asyncio.Event().wait()
        finally:
            seen.stopped.set()

    monkeypatch.setattr(SipEngine, '_audible', property(lambda self: True))
    monkeypatch.setattr(AsyncPhone, 'play', play)
    return seen


@pytest.mark.parametrize('ending', ['answer', 'reject', 'caller hangs up'])
def test_ring_loops_until_the_call_is_answered_rejected_or_ended(
    engine: SipEngine, audible, ending
) -> None:
    ref = incoming_at_bob(engine)

    engine.ring(ref, 'toque.wav')

    assert audible.started.wait(5)
    assert not audible.stopped.is_set()
    match ending:
        case 'answer':
            engine.answer(ref)
        case 'reject':
            engine.reject(ref)
        case _:
            engine.hangup(leg(engine, 'alice'))
    assert audible.stopped.wait(5)
    assert not engine._tasks


def test_stop_play_cuts_a_recording_and_a_new_play_replaces_the_old_one(
    engine: SipEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    started, stopped = defaultdict(threading.Event), defaultdict(threading.Event)

    async def play(self, path, loop=False):
        started[path].set()
        try:
            await asyncio.Event().wait()
        finally:
            stopped[path].set()

    monkeypatch.setattr(AsyncPhone, 'play', play)
    engine.play('um.wav')
    assert started['um.wav'].wait(5)
    engine.play('dois.wav')
    assert started['dois.wav'].wait(5)
    assert stopped['um.wav'].wait(5)
    engine.stop_play()
    assert stopped['dois.wav'].wait(5)


def test_ring_plays_nothing_without_a_speaker(
    engine: SipEngine, monkeypatch: pytest.MonkeyPatch
) -> None:
    played = []

    async def play(self, path, loop=False):
        played.append(path)

    monkeypatch.setattr(AsyncPhone, 'play', play)
    ref = incoming_at_bob(engine)

    engine.ring(ref, 'toque.wav')
    engine.answer(ref)

    wait_for(engine, CallChanged, lambda e: e.call.state == 'CONFIRMED')
    assert played == []
    assert not engine._tasks


def test_early_media_sends_183_and_the_call_can_still_be_answered(engine: SipEngine) -> None:
    ref = incoming_at_bob(engine)

    engine.early_media(ref)

    early = wait_for(engine, SipSeen, lambda e: e.message.code == 183 and e.message.outgoing)
    assert early.account_id == 'bob'
    engine.answer(ref)
    assert wait_for(engine, CallChanged, lambda e: e.call.state == 'CONFIRMED')


def test_reject_with_480_reaches_the_caller_as_480(engine: SipEngine) -> None:
    engine.reject(incoming_at_bob(engine), 480)

    ended = wait_for(engine, CallEnded, lambda e: e.record.account_id == 'alice')
    assert ended.record.code == 480


def test_delayed_answer_waits_for_the_delay(engine: SipEngine) -> None:
    ref = incoming_at_bob(engine)
    started = time.monotonic()

    engine.answer(ref, 1.0)

    wait_for(engine, CallChanged, lambda e: e.call.state == 'CONFIRMED')
    assert time.monotonic() - started >= 1.0


def test_wav_plays_into_the_call_until_stopped_or_over(engine: SipEngine, tmp_path) -> None:
    ref = incoming_at_bob(engine)
    engine.answer(ref)
    wait_for(engine, CallChanged, lambda e: e.call.ref == ref and e.call.state == 'CONFIRMED')
    tone = tmp_path / 'tone.wav'
    with wave.open(str(tone), 'wb') as audio:
        audio.setparams((1, 2, 8000, 0, 'NONE', ''))
        audio.writeframes(b'\x00\x10' * 8000 * 4)  # 4 s

    engine.send_file(ref, str(tone))
    wait_for(engine, CallChanged, lambda e: e.call.ref == ref and e.call.playing == str(tone))
    engine.send_file(ref, None)
    wait_for(engine, CallChanged, lambda e: e.call.ref == ref and not e.call.playing, timeout=3)

    engine.send_file(ref, str(tone))
    wait_for(engine, CallChanged, lambda e: e.call.ref == ref and e.call.playing == str(tone))
    wait_for(engine, CallChanged, lambda e: e.call.ref == ref and not e.call.playing)


def test_real_time_text_and_the_typing_notice_reach_the_other_side(engine: SipEngine) -> None:
    for name in ('carol', 'dave'):
        engine.open_account(
            Account(id=name, label=name, server='127.0.0.1', user=name, register=False, rtt=True),
            None,
        )
        wait_for(engine, AccountOpened, lambda e, name=name: e.account_id == name)
    dave = engine._phones['dave'].uri
    engine.dial('carol', dave)
    engine.answer(wait_for(engine, CallChanged, lambda e: e.call.incoming).call.ref)
    ref = wait_for(
        engine, CallChanged, lambda e: not e.call.incoming and e.call.state == 'CONFIRMED'
    ).call.ref

    engine.send_text(ref, 'hi\n')
    received = ''
    while 'hi' not in received:
        event = wait_for(engine, TextSeen, lambda e: not e.sent)
        assert event.ref != ref
        received += event.text

    engine.typing('carol', dave, True)
    assert wait_for(engine, TypingSeen).typing
    engine.typing('carol', dave, False)
    assert not wait_for(engine, TypingSeen).typing


def test_delayed_answer_is_cancelled_when_the_call_ends_first(engine: SipEngine) -> None:
    ref = incoming_at_bob(engine)
    engine.answer(ref, 1.5)
    deadline = time.monotonic() + 5
    while (ref, 'auto') not in engine._tasks and time.monotonic() < deadline:
        time.sleep(0.02)

    engine.hangup(leg(engine, 'alice'))

    wait_for(engine, CallEnded, lambda e: e.record.account_id == 'bob')
    time.sleep(1.8)  # past the delay: no answering, no error
    assert not engine._tasks
    while not engine.events.empty():
        event = engine.events.get_nowait()
        assert not isinstance(event, CommandFailed), event
        assert not (isinstance(event, CallChanged) and event.call.state == 'CONFIRMED')


class Seen(queue.SimpleQueue[Event]):
    """The engine's queue, keeping every SIP message that passed through it."""

    def __init__(self) -> None:
        super().__init__()
        self.sip: list[tuple[str, SipMsg]] = []

    @override
    def put(self, item: Event, block: bool = True, timeout: float | None = None) -> None:
        if isinstance(item, SipSeen):
            self.sip.append((item.account_id, item.message))
        super().put(item, block, timeout)


def sip_i_engine(pip_sipi: bool = True) -> tuple[SipEngine, Seen]:
    """Pip, with SIP-I, dials Eve's number through Eve herself as the proxy; Eve has SIP-I too."""
    engine = SipEngine(audio=False, sip_port=15150)
    engine.events = seen = Seen()
    eve = Account(
        id='eve', label='Eve', server='127.0.0.1', user='552198877', register=False, sipi=True,
        local_port=15199,
    )  # fmt: skip
    pip = Account(
        id='pip', label='Pip', server='127.0.0.1', user='55119999', register=False, sipi=True,
        domain='127.0.0.1', proxy='sip:127.0.0.1:15199',
    )  # fmt: skip
    pip = replace(pip, sipi=pip_sipi)
    engine.start([(pip, None), (eve, None)])
    wait_for(engine, EngineStarted)
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'pip')
    wait_for(engine, AccountOpened, lambda e: e.account_id == 'eve')
    return engine, seen


def isup_at(seen: Seen, account_id: str, first_line: str) -> list[isup.Isup]:
    """The ISUP of the messages `account_id` saw start with `first_line`."""
    return [
        found.isup
        for owner, message in seen.sip
        if owner == account_id and message.first_line.startswith(first_line)
        for found in isup.of(message.raw)
        if found.isup is not None
    ]


def test_sip_i_call_carries_isup_from_invite_to_bye() -> None:
    """IAM in the INVITE, ACM in the 180, ANM in the 200, REL in the BYE; the
    log keeps the bytes, and the ladder and the Check read them."""
    from sonare.diagnostics import check, views

    engine, seen = sip_i_engine()
    try:
        time.sleep(0.2)
        engine.dial('pip', '552198877')
        incoming = wait_for(engine, CallChanged, lambda e: e.call.incoming).call
        engine.answer(incoming.ref)
        mine = wait_for(
            engine,
            CallChanged,
            lambda e: e.call.ref != incoming.ref and e.call.state == 'CONFIRMED',
        )
        engine.hangup(mine.call.ref)
        wait_for(engine, CallEnded, lambda e: e.record.account_id == 'pip')
        time.sleep(0.3)

        (iam,) = isup_at(seen, 'eve', 'INVITE')
        assert (iam.name, iam.called, iam.calling) == ('IAM', '552198877', '55119999')
        assert not iam.cut
        (anm,) = isup_at(seen, 'pip', 'SIP/2.0 200 OK')
        assert anm.name == 'ANM'
        (rel,) = isup_at(seen, 'eve', 'BYE')
        assert (rel.name, rel.cause) == ('REL', 16)
        (acm,) = isup_at(seen, 'pip', 'SIP/2.0 180')
        assert acm.name == 'ACM'
        assert [m.name for m in isup_at(seen, 'pip', 'SIP/2.0 200 OK')] == ['ANM']

        invite = next(m for owner, m in seen.sip if owner == 'eve' and m.method == 'INVITE')
        html = str(views.table_rows(invite.raw.replace('\r\n', '\n'), 'request').props['html'])
        assert 'ISUP IAM' in html
        assert '552198877' in html
        bye = next(m for owner, m in seen.sip if owner == 'eve' and m.method == 'BYE')
        assert not check.flagged(check.check((invite, bye), ())[0])  # nothing wrong with the ISUP
        other = replace(invite, raw=invite.raw.replace('INVITE sip:552198877@', 'INVITE sip:2000@'))
        assert 'O IAM chama 552198877, a URI 2000' in str(check.check((other,), ())[0])
    finally:
        engine.stop()


def test_sip_i_refusal_and_cancel_carry_a_rel() -> None:
    """A refused call answers 486 with REL 17; cancelled while ringing, the CANCEL has REL 16."""
    engine, seen = sip_i_engine()
    try:
        time.sleep(0.2)
        engine.dial('pip', '552198877')
        engine.reject(wait_for(engine, CallChanged, lambda e: e.call.incoming).call.ref)
        wait_for(engine, CallEnded, lambda e: e.record.account_id == 'pip')

        engine.dial('pip', '552198877')
        wait_for(engine, CallChanged, lambda e: e.call.incoming)
        time.sleep(0.2)
        mine = next(c for c in engine._calls.values() if c.phone.account_id == 'pip')
        engine.hangup(mine.ref)
        wait_for(engine, CallEnded, lambda e: e.record.account_id == 'pip')
        time.sleep(0.3)

        (busy,) = isup_at(seen, 'pip', 'SIP/2.0 486')
        assert (busy.name, busy.cause) == ('REL', 17)
        (cancelled,) = isup_at(seen, 'eve', 'CANCEL')
        assert (cancelled.name, cancelled.cause) == ('REL', 16)
    finally:
        engine.stop()


def test_sip_i_answers_the_bye_with_rlc() -> None:
    """The caller has no SIP-I here: two legs of one process share the Call-ID, and the one that
    ends first would take the other's reply bodies with it."""
    engine, seen = sip_i_engine(pip_sipi=False)
    try:
        time.sleep(0.2)
        engine.dial('pip', '552198877')
        incoming = wait_for(engine, CallChanged, lambda e: e.call.incoming).call
        engine.answer(incoming.ref)
        mine = wait_for(
            engine,
            CallChanged,
            lambda e: e.call.ref != incoming.ref and e.call.state == 'CONFIRMED',
        )
        engine.hangup(mine.call.ref)
        wait_for(engine, CallEnded, lambda e: e.record.account_id == 'pip')
        time.sleep(0.3)

        (rlc,) = [m for m in isup_at(seen, 'eve', 'SIP/2.0 200 OK') if m.name == 'RLC']
        assert not rlc.cut
    finally:
        engine.stop()


def test_sip_i_answers_the_cancel_with_rlc() -> None:
    engine, seen = sip_i_engine(pip_sipi=False)
    try:
        time.sleep(0.2)
        engine.dial('pip', '552198877')
        wait_for(engine, SipSeen, lambda e: e.account_id == 'pip' and e.message.code == 180)
        engine.hangup(leg(engine, 'pip'))
        wait_for(
            engine,
            SipSeen,
            lambda e: (
                e.account_id == 'eve'
                and e.message.code == 200
                and e.message.cseq.endswith(' CANCEL')
            ),
        )
        wait_for(engine, SipSeen, lambda e: e.account_id == 'eve' and e.message.code == 487)

        (cancel,) = isup_at(seen, 'eve', 'SIP/2.0 200 OK')
        (invite,) = isup_at(seen, 'eve', 'SIP/2.0 487')
        assert (cancel.name, cancel.cut) == ('RLC', False)
        assert (invite.name, invite.cut) == ('RLC', False)
    finally:
        engine.stop()
