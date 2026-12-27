"""The sheet "Check rules": the user's rules, their form and the built-in findings turned off."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal, cast

from ardor import (
    Badge,
    Button,
    Column,
    DropdownMenu,
    Empty,
    Input,
    MenuItem,
    MenuSeparator,
    Row,
    Select,
    Switch,
    Text,
    TextArea,
)

from sonare.desk.panes import form_end, side_sheet
from sonare.diagnostics import rules
from sonare.diagnostics.state import DiagState
from sonare.i18n import t
from sonare.literal import Alert, Item

if TYPE_CHECKING:
    from sonare.diagnostics.rules import Rule


def sheet(d: DiagState):
    with side_sheet(t('Check rules'), on_change=DiagState.close_rules, key='rules-sheet'):
        yield from form(d) if d.rule_editing else listing(d)


def words(rule: Rule) -> str:
    """ "INVITE: User-Agent does not contain X"."""
    applies = rules.APPLIES.get(rule.applies, rule.applies)
    where = rules.WHERE.get(rule.where, rule.where)
    condition = rules.CONDITIONS[rule.condition].lower()
    return f'{applies}: {where} {condition} {rule.value}'.strip()


def listing(d: DiagState):
    new = Button(t('New rule'), icon='plus', size='sm', on_click=DiagState.new_rule, key='rule-new')
    if not d.rules:
        yield Empty(
            new,
            icon='list-checks',
            title=t('No rules of your own'),
            description=t('A rule shows your text when a SIP message matches it.'),
        )
    else:
        with Column(gap=1, key='rule-list'):
            for rule in d.rules:
                yield rule_row(rule)
        with Row():
            yield new
    yield from turned_off(d)


def badge_tone(tone: str) -> Literal['outline', 'warning', 'destructive']:
    if tone == 'info':
        return 'outline'
    return cast("Literal['warning', 'destructive']", tone)


def rule_row(rule: Rule):
    tone = rule.tone
    menu = [
        MenuItem(t('Edit'), DiagState.edit_rule, value=rule.id, icon='pencil'),
        MenuItem(t('Duplicate'), DiagState.duplicate_rule, value=rule.id, icon='copy'),
        MenuSeparator(),
        MenuItem(t('Delete'), DiagState.ask_delete_rule, value=rule.id, icon='trash-2'),
    ]
    return Item(
        title=rule.name,
        description=words(rule),
        actions=[
            Badge(rules.TONES[tone], tone=badge_tone(tone)),
            Switch(
                rule.enabled,
                on_change=DiagState.toggle_rule,
                value=rule.id,
                aria_label=t('Use the rule {name}', name=rule.name),
                key=f'rule-on-{rule.id}',
            ),
            DropdownMenu(
                trigger_icon='ellipsis',
                tooltip=t('More'),
                align='end',
                items=menu,
                key=f'rule-menu-{rule.id}',
            ),
        ],
        size='sm',
        key=f'rule-{rule.id}',
    )


def turned_off(d: DiagState):
    if not d.muted:
        return
    yield Text(t('Turned off'), size='sm', weight='medium', key='rules-muted-title')
    with Column(gap=1, key='rules-muted'):
        for key in d.muted:
            yield Item(
                title=rules.BUILTIN[key],
                actions=[
                    Button(
                        icon='rotate-ccw',
                        variant='ghost',
                        size='sm',
                        tooltip=t('Show again'),
                        on_click=DiagState.unmute,
                        value=key,
                        key=f'unmute-{key}',
                    )
                ],
                size='sm',
                key=f'muted-{key}',
            )


def form(d: DiagState):
    with Row(gap=2, align='center'):
        yield Button(
            icon='arrow-left',
            variant='ghost',
            size='sm',
            tooltip=t('Back'),
            on_click=DiagState.cancel_rule,
            key='rule-back',
        )
        yield Text(t('Edit rule') if d.rule_id else t('New rule'), weight='medium')
    yield Input(
        d.rule_name, label=t('Name'), info=t('Shown as the title of the finding.'), key='rule-name'
    )
    yield from match_fields(d)
    yield Select(DiagState.rule_tone, list(rules.TONES.items()), label=t('Level'), key='rule-tone')
    yield TextArea(
        d.rule_detail,
        label=t('Advice'),
        placeholder=t('Optional: what to do about it'),
        rows=2,
        auto_grow=True,
        key='rule-detail',
    )
    if d.rule_error:
        yield Alert(d.rule_error, tone='destructive', key='rule-error')
    save = Button(t('Save'), variant='primary', on_click=DiagState.save_rule, key='rule-save')
    yield form_end(DiagState.cancel_rule, save, cancel_key='rule-cancel')


def match_fields(d: DiagState):
    """What the rule looks at; some choices ask for a text beside them."""
    yield Select(
        DiagState.rule_applies,
        list(rules.APPLIES.items()),
        label=t('Applies to'),
        key='rule-applies',
    )
    if d.rule_applies == 'method':
        yield Input(d.rule_match, label=t('Method'), placeholder='INVITE', key='rule-method')
    elif d.rule_applies == 'code':
        yield Input(
            d.rule_match,
            label=t('Code'),
            placeholder='486',
            info=t('A code, such as 486, or a class, such as 4xx.'),
            key='rule-code',
        )
    yield Select(
        DiagState.rule_where, list(rules.WHERE.items()), label=t('Look at'), key='rule-where'
    )
    if d.rule_where == 'header':
        yield Input(d.rule_header, label=t('Header'), placeholder='User-Agent', key='rule-header')
    yield Select(
        DiagState.rule_condition,
        list(rules.CONDITIONS.items()),
        label=t('Condition'),
        key='rule-condition',
    )
    if d.rule_condition not in rules.NO_VALUE:
        yield Input(
            d.rule_value,
            label=t('Value'),
            info=t('`*` stands for any text. Upper and lower case are the same.'),
            key='rule-value',
        )
