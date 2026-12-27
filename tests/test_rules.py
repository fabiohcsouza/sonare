"""The user's rules for the Check, and turning built-in findings off."""

import ast
import inspect
import tomllib
from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from ardor import Field
from ardor.tree import UNSET, iter_nodes

from sonare.diagnostics import check, rules, sipi, size, trace
from sonare.diagnostics.rules import Rule
from sonare.diagnostics.state import DiagState
from sonare.settings import bundle, restore, sections, suggest
from sonare.settings.state import SettingsState
from sonare.settings.tomlfile import dumps
from sonare.storage import Store
from sonare.telephony.models import DIRECT, CallChanged, SipSeen
from test_diagnostics import CALL, DIALOG

if TYPE_CHECKING:
    from sonare.diagnostics.findings import Finding
    from sonare.telephony.models import SipMsg

SDP = 'v=0\r\no=- 1 1 IN IP4 8.8.8.8\r\ns=-\r\nc=IN IP4 8.8.8.8\r\nt=0 0\r\nm=audio 4000 RTP/AVP 0'
INVITE = (
    'INVITE sip:1002@pbx SIP/2.0\r\n'
    'v: SIP/2.0/TCP 8.8.8.8;branch=z9hG4bK1\r\n'
    'Max-Forwards: 70\r\nFrom: <sip:a@pbx>;tag=1\r\nTo: <sip:1002@pbx>\r\n'
    'Call-ID: x\r\nCSeq: 1 INVITE\r\nContact: <sip:a@8.8.8.8>\r\n'
    'X-Route: alpha\r\nX-Route: beta\r\n'
    'Content-Type: application/sdp\r\n\r\n' + SDP + '\r\n'
)
BUSY = 'SIP/2.0 486 Busy Here\r\nCSeq: 1 INVITE\r\n\r\n'


def msg(raw: str = INVITE) -> SipMsg:
    block = trace.Block(lines=raw.replace('\r\n', '\n').split('\n'))
    return trace.message(block, 0.0, True, '8.8.4.4:5060', 'tcp')


def found(rule: Rule, raw: str = INVITE) -> list[Finding]:
    every = check.check((msg(raw),), (), (rules.check_rule(rule),))[0]
    return [f for f in every if not f.rule]


@pytest.mark.parametrize(
    ('where', 'condition', 'value', 'hit'),
    [
        ('X-Route', 'present', '', True),
        ('X-Route', 'missing', '', False),
        ('X-None', 'missing', '', True),
        ('X-Route', 'contains', 'ET', True),
        ('X-Route', 'not_contains', 'bet', False),
        ('X-Route', 'not_contains', 'gamma', True),
        ('X-Route', 'equals', 'beta', True),
        ('X-Route', 'differs', 'beta', False),
        ('X-Route', 'differs', 'gamma', True),
        ('X-None', 'contains', 'a', False),
        ('X-None', 'equals', 'a', False),
        ('X-None', 'differs', 'a', False),
        ('X-None', 'not_contains', 'a', True),
        ('v', 'contains', '8.8.8.8', True),
        ('From', 'equals', '<sip:*@pbx>*', True),
        ('From', 'equals', 'sip:*', False),
        ('From', 'contains', '.*', False),
        (':first', 'contains', 'sip:10*SIP', True),
        (':sdp', 'contains', 'm=audio*RTP/AVP', True),
        (':sdp', 'missing', '', False),
        (':message', 'contains', 'alpha*beta', True),
    ],
)
def test_condition(where: str, condition: str, value: str, hit: bool) -> None:
    rule = Rule('r', 'Mine', where=where, condition=condition, value=value)
    assert bool(found(rule)) is hit


@pytest.mark.parametrize(
    ('applies', 'request_hit', 'answer_hit'),
    [
        ('any', True, True),
        ('request', True, False),
        ('answer', False, True),
        ('invite', True, False),
        ('486', False, True),
        ('4XX', False, True),
        ('5xx', False, False),
    ],
)
def test_applies(applies: str, request_hit: bool, answer_hit: bool) -> None:
    rule = Rule('r', 'Mine', applies=applies, where='CSeq')
    assert bool(found(rule)) is request_hit
    assert bool(found(rule, BUSY)) is answer_hit


def test_finding_points_at_the_line_and_is_flagged_even_on_the_first_one() -> None:
    header = found(Rule('r', 'Mine', where='x-route', detail='why', tone='destructive'))[0]
    assert (header.text, header.detail, header.tone, header.line) == (
        'Mine',
        'why',
        'destructive',
        8,
    )
    first = found(Rule('r', 'Mine', where=':first'))[0]
    assert first.line == 0
    assert check.flagged([first])


def test_sdp_conditions_skip_messages_without_sdp() -> None:
    assert not found(Rule('r', 'Mine', where=':sdp', condition='not_contains', value='x'), BUSY)
    assert found(Rule('r', 'Mine', where=':sdp', condition='missing'), BUSY)


def test_disabled_rule_says_nothing() -> None:
    assert not found(Rule('r', 'Mine', enabled=False, where='From'))


def test_muted_findings_leave_and_the_unreadable_message_stays() -> None:
    assert check.check((msg(BUSY),), ())[0][0].rule == 'error-answer'
    muted = frozenset(rules.BUILTIN)
    assert check.check((msg(BUSY),), (), (), muted)[0] == ()
    assert check.check((msg('nonsense'),), (), (), muted)[0]


@pytest.mark.parametrize('module', [check, sipi, size])
def test_every_built_in_finding_has_a_key_that_can_be_turned_back_on(module) -> None:
    unkeyed = []
    for node in ast.walk(ast.parse(inspect.getsource(module))):
        if not (isinstance(node, ast.Call) and getattr(node.func, 'id', '') == 'Finding'):
            continue
        keys = [k.value for k in node.keywords if k.arg == 'rule'] + node.args[4:5]
        if not keys:
            unkeyed.append(ast.unparse(node))
        elif isinstance(keys[0], ast.Constant):
            assert keys[0].value in rules.BUILTIN
        else:  # the SDP problems choose between these
            assert {'sdp-address', 'sdp-codec', 'sdp-port-zero'} <= set(rules.BUILTIN)
    # only the message that cannot be parsed at all
    assert unkeyed == (["Finding('destructive', str(exc))"] if module is check else [])


@pytest.mark.parametrize(
    'bad',
    [
        Rule('r', '  '),
        Rule('r', 'n', where='two words'),
        Rule('r', 'n', where='From', condition='contains'),
        Rule('r', 'n', where='From', applies='no such'),
        Rule('r', 'n' * 81, where='From'),
        Rule('r', 'n', where='From', tone='loud'),
    ],
)
def test_bad_rule_is_refused(bad: Rule) -> None:
    with pytest.raises(ValueError, match=r'.'):
        rules.check_rule(bad)


def filled() -> Store:
    store = Store()
    rules.save_all(store, (Rule('a1', 'Mine', False, 'INVITE', 'From'),))
    rules.save_muted(store, ('via-nat', 'unknown'))
    return store


def test_rules_and_muted_travel_in_the_configuration() -> None:
    source, target = filled(), Store()
    text = dumps(
        {
            'app': {'muted_checks': list(rules.load_muted(source))},
            'check_rules': [vars(r) for r in rules.load(source)],
        }
    )
    assert '[[check_rules]]' in bundle.config_text(source)
    assert 'muted_checks = ["via-nat"]' in bundle.config_text(source)
    found_in_file = sections.parse(tomllib.loads(text), {}, {})
    merged = restore.merge(found_in_file, target)
    assert merged.counts['rules'].new == 1
    assert 'Regras do Verificar' in restore.summary(merged, found_in_file)
    restore.apply(merged, target)
    assert rules.load(target) == rules.load(source)  # stays off, as in the file
    assert rules.load_muted(target) == ('via-nat',)


def test_invalid_imported_rule_is_left_out() -> None:
    rows = [{'id': 'a', 'name': 'x', 'where': 'a b'}, {'id': 'b', 'name': 1, 'where': 'To'}]
    got = sections.parse({'check_rules': rows}, {}, {})
    assert (got.rules, len(got.skipped), got.muted) == ((), 2, None)


def test_editor_suggests_the_rule_keys() -> None:
    offered = [c.label for c in suggest.complete('[[check_rules]]\n', 2, 1, '')]
    assert {'name', 'where', 'condition'} <= set(offered)


def act(desk, handler, value=UNSET) -> None:
    desk.ui.session.submit(desk.ui.session.apply_handler, handler, UNSET, value).result()
    desk.ui.settle()


def fill(s) -> None:
    s.diag.rule_name, s.diag.rule_header = Field('Mine'), Field('user-agent')
    s.diag.rule_applies, s.diag.rule_match = 'code', Field('4xx')


def test_rules_are_created_edited_toggled_and_deleted(desk) -> None:
    act(desk, DiagState.new_rule)
    act(desk, DiagState.save_rule)
    assert desk.state.diag.rule_editing
    assert desk.state.diag.rule_error
    act(desk, fill)
    act(desk, DiagState.save_rule)
    (rule,) = rules.load(desk.store)
    assert (rule.name, rule.where, rule.applies) == ('Mine', 'user-agent', '4xx')
    act(desk, DiagState.edit_rule, rule.id)
    assert (desk.state.diag.rule_applies, desk.state.diag.rule_match.value) == ('code', '4xx')
    act(desk, DiagState.toggle_rule, rule.id)
    act(desk, DiagState.duplicate_rule, rule.id)
    assert [r.enabled for r in desk.state.diag.rules] == [False, False]
    act(desk, DiagState.ask_delete_rule, rule.id)
    desk.ui.answer('yes')
    assert len(rules.load(desk.store)) == 1
    act(desk, DiagState.mute, 'via-nat')
    act(desk, DiagState.mute, 'not-a-key')
    assert desk.state.diag.muted == ('via-nat',)
    act(desk, DiagState.unmute, 'via-nat')
    assert rules.load_muted(desk.store) == ()


def test_saving_settings_keeps_what_is_muted(desk) -> None:
    act(desk, DiagState.mute, 'ptime')
    act(desk, SettingsState.save)
    assert rules.load_muted(desk.store) == ('ptime',)


def shown(desk, key: str) -> bool:
    try:
        desk.ui.find(key)
    except LookupError:
        return False
    return True


def titles(desk) -> list[str]:
    """The findings under the ladder."""
    found = []
    while shown(desk, f'problem-{len(found)}'):
        nodes = list(iter_nodes(desk.ui.find(f'problem-{len(found)}')))
        found.append(' '.join(str(n.props.get('text', '')) for n in nodes))
    return found


def test_a_rule_is_made_in_the_sheet_and_its_finding_shows_in_the_trace(desk) -> None:
    desk.emit(*(SipSeen(DIRECT, m) for m in DIALOG))
    desk.emit(CallChanged(replace(CALL, call_id='dlg-1')))
    desk.ui.navigate('history')
    desk.ui.click('check-rules')
    desk.ui.click('rule-new')
    desk.ui.click('rule-save')
    assert shown(desk, 'rule-error')
    desk.ui.type('rule-name', 'No agent')
    desk.ui.change('rule-where', 'header')
    desk.ui.type('rule-header', 'User-Agent')
    desk.ui.change('rule-condition', 'missing')
    assert not shown(desk, 'rule-value')
    desk.ui.click('rule-save')
    (rule,) = rules.load(desk.store)
    assert 'No agent' in str(titles(desk))
    desk.ui.change(f'rule-on-{rule.id}', False)
    assert 'No agent' not in str(titles(desk))
    desk.ui.send(f'rule-menu-{rule.id}', 'item:3')  # Delete
    desk.ui.answer('yes')
    assert rules.load(desk.store) == ()


def test_a_finding_is_turned_off_from_its_row_and_back(desk) -> None:
    desk.emit(*(SipSeen(DIRECT, m) for m in DIALOG))
    desk.emit(CallChanged(replace(CALL, call_id='dlg-1')))
    desk.ui.navigate('history')
    before = len(titles(desk))
    desk.ui.click('mute-0')
    assert len(titles(desk)) < before
    key = desk.state.diag.muted[0]
    act(desk, DiagState.undo_mute)
    assert desk.state.diag.muted == ()
    act(desk, DiagState.mute, key)
    desk.ui.click('check-rules')
    desk.ui.click(f'unmute-{key}')
    assert desk.state.diag.muted == ()
