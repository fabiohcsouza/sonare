"""What the diagnostics screen shows: the open dialog, the chosen message, the filters."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple
from uuid import uuid4

from ardor import Field, State, confirm, copy, navigate, save_file, scroll_to, toast
from simple_phone import redact

from sonare.diagnostics import export, mask, package, pcap, sipp
from sonare.diagnostics import rules as check_rules
from sonare.diagnostics.rules import Rule
from sonare.i18n import t
from sonare.runtime import rt
from sonare.settings import prefs

if TYPE_CHECKING:
    from sonare.journal import LogLine
    from sonare.telephony.models import CallRecord, Event, RtpSample, SipMsg

RECORD = 'record'  # `selected` when the screen shows a call from history
CLOSED = 'closed'  # `selected` after the x: nothing open, not even the call in progress
LOG_TAIL = 500  # log lines drawn; the exported file has all of them


class Export(NamedTuple):
    record: CallRecord | None = None
    sip: tuple[SipMsg, ...] = ()
    rtp: tuple[RtpSample, ...] = ()


class DiagState(State):
    selected: str = ''  # the Call-ID of an in-memory dialog, or RECORD
    record: CallRecord | None = None
    sip: tuple[SipMsg, ...] = ()  # the trace of the open history call
    rtp: tuple[RtpSample, ...] = ()
    other: str = ''  # the history id of the call compared with the open one
    other_record: CallRecord | None = None
    other_sip: tuple[SipMsg, ...] = ()
    other_rtp: tuple[RtpSample, ...] = ()
    comparing: bool = False  # the comparison takes the place of the tabs
    compare_tab: str = 'ladder'  # the tab both sides show
    saving: Export = Export()  # the call being exported
    summary: str = ''  # the call's summary, kept while the package waits for a file name
    message: int = -1  # the message chosen on the ladder
    other_message: int = -1  # the one chosen on the second ladder of a comparison
    mark: str = ''  # "message:line" of the problem clicked in the check
    tab: str = 'ladder'
    note: Field = Field()  # notes and tags of the open history call
    note_tags: Field = Field()
    detail: str = 'table'  # the chosen message: 'table' or 'raw'
    search: Field = Field()
    log_search: Field = Field()
    log_level: str = 'all'
    log_source: str = 'all'
    log_paused: bool = False
    log_frozen: tuple[LogLine, ...] = ()  # what was on screen when paused

    # the Check: the user's rules and the built-in findings turned off
    rules: tuple[Rule, ...] = ()
    muted: tuple[str, ...] = ()  # keys of `rules.BUILTIN`
    rules_open: bool = False  # the rules sheet
    rule_editing: bool = False  # its form
    rule_id: str = ''  # the rule in the form; empty: new
    rule_name: Field = Field()
    rule_applies: str = 'any'  # a key of `rules.APPLIES`
    rule_match: Field = Field()  # the method or the code, when `rule_applies` asks for one
    rule_where: str = 'header'  # a key of `rules.WHERE`
    rule_header: Field = Field()
    rule_condition: str = 'present'
    rule_value: Field = Field()
    rule_tone: str = 'warning'
    rule_detail: Field = Field()
    rule_error: str = ''
    last_muted: str = ''  # what the toast's Undo turns back on

    def boot(self) -> None:
        self.load_rules()

    def on_event(self, event: Event) -> None:
        """Events already went to the journal through the root state."""

    # ------------------------------------------------------------ what to show

    def choose(self, selected: str) -> None:
        self.selected, self.message, self.mark = selected, -1, ''
        self.note, self.note_tags = Field(), Field()
        self.other, self.other_record, self.other_sip, self.other_rtp = '', None, (), ()
        self.other_message = -1
        self.comparing = False

    def compare_with(self, call_id: str) -> None:
        store = rt().store
        record = next((r for r in store.calls(limit=100_000) if str(r.id) == call_id), None)
        self.other, self.other_record = (call_id, record) if record else ('', None)
        self.other_sip, self.other_rtp = store.trace(record.id) if record else ((), ())
        self.other_message = -1

    def toggle_compare(self) -> None:
        self.comparing = not self.comparing

    def open_live(self, call_id: str) -> None:
        """Opens a call by its Call-ID: from Logs it may have ended already."""
        stored = rt().store.calls(limit=100_000) if call_id else ()
        ended = next((r for r in stored if r.call_id == call_id), None)
        if ended is not None:
            self.open_record(ended.id)
            return
        self.choose(call_id)
        navigate('history')

    def ended(self, record: CallRecord, samples: tuple[RtpSample, ...]) -> None:
        """The open call ended: it stays on screen, now as a call from history."""
        if record.call_id and record.call_id == self.selected:
            self.record, self.rtp = record, samples

    def open_record(self, call_id: int) -> None:
        store = rt().store
        record = next((r for r in store.calls(limit=100_000) if r.id == call_id), None)
        if record is None:
            toast(t('This call is no longer in the history'), tone='warning')
            return
        self.record = record
        self.sip, self.rtp = store.trace(call_id)
        # shortcut: the dialog end (486, ACK) arrives after the call is saved and is only in the
        # journal of this session; save late ones to the database when history needs them
        live = tuple(rt().journal.sip.get(record.call_id, ()))
        if len(live) > len(self.sip):
            self.sip = live
        self.choose(RECORD)
        self.note, self.note_tags = Field(record.notes), Field(record.tags)
        navigate('history')

    def close(self) -> None:
        self.choose(CLOSED)

    def select_message(self, index: int) -> None:
        self.message, self.mark = index, ''

    def select_other_message(self, index: int) -> None:
        self.other_message = index

    def mark_line(self, value: str) -> None:
        self.mark = value
        scroll_to(f'sip-line-{value.partition(":")[2]}')

    def copy_text(self, text: str) -> None:
        copy(text)
        toast(t('Copied'))

    def messages(self) -> tuple[SipMsg, ...]:
        """Messages of the open dialog (outside a handler: read only)."""
        if self.selected == RECORD:
            return self.sip
        return tuple(rt().journal.sip.get(self.selected, ()))

    def copy_message(self, raw: str) -> None:
        copy(redact(raw))
        toast(t('Message copied, without credentials'))

    # ------------------------------------------------------------ rules of the check

    def load_rules(self) -> None:
        self.rules = check_rules.load(rt().store)
        self.muted = check_rules.load_muted(rt().store)

    def open_rules(self) -> None:
        self.rules_open, self.rule_editing = True, False

    def close_rules(self) -> None:
        self.rules_open = self.rule_editing = False

    def new_rule(self) -> None:
        if len(self.rules) >= check_rules.MAX_RULES:
            toast(t('Too many rules (at most {n})', n=check_rules.MAX_RULES), tone='warning')
            return
        self._fill_rule(Rule(''))

    def edit_rule(self, rule_id: str) -> None:
        self._fill_rule(next(r for r in self.rules if r.id == rule_id))

    def cancel_rule(self) -> None:
        self.rule_editing = False

    def _fill_rule(self, rule: Rule) -> None:
        self.rules_open = self.rule_editing = True
        self.rule_id, self.rule_error = rule.id, ''
        self.rule_name, self.rule_detail = Field(rule.name), Field(rule.detail)
        applies, match = rule.applies, ''
        if applies not in ('any', 'request', 'answer'):
            applies, match = ('code' if applies[0].isdigit() else 'method'), applies
        self.rule_applies, self.rule_match = applies, Field(match)
        where, header = rule.where, ''
        if where not in check_rules.WHERE:
            where, header = 'header', where
        self.rule_where, self.rule_header = where or 'header', Field(header)
        self.rule_condition, self.rule_value = rule.condition, Field(rule.value)
        self.rule_tone = rule.tone

    def _draft_rule(self) -> Rule:
        """The rule as in the form. Raises `ValueError` with the message."""
        old = next((r for r in self.rules if r.id == self.rule_id), None)
        typed = self.rule_applies in ('method', 'code')
        return check_rules.check_rule(
            Rule(
                self.rule_id or uuid4().hex[:8],
                self.rule_name.value,
                old.enabled if old else True,
                self.rule_match.value if typed else self.rule_applies,
                self.rule_header.value if self.rule_where == 'header' else self.rule_where,
                self.rule_condition,
                self.rule_value.value,
                self.rule_tone,
                self.rule_detail.value,
            )
        )

    def save_rule(self) -> None:
        try:
            rule = self._draft_rule()
        except ValueError as exc:
            self.rule_error = str(exc)
            return
        known = any(r.id == rule.id for r in self.rules)
        self._store_rules(
            tuple(rule if r.id == rule.id else r for r in self.rules)
            if known
            else (*self.rules, rule)
        )
        self.rule_editing = False

    def toggle_rule(self, rule_id: str) -> None:
        self._store_rules(
            tuple(replace(r, enabled=not r.enabled) if r.id == rule_id else r for r in self.rules)
        )

    def duplicate_rule(self, rule_id: str) -> None:
        if len(self.rules) >= check_rules.MAX_RULES:
            toast(t('Too many rules (at most {n})', n=check_rules.MAX_RULES), tone='warning')
            return
        source = next(r for r in self.rules if r.id == rule_id)
        self._store_rules((*self.rules, replace(source, id=uuid4().hex[:8], enabled=False)))

    def ask_delete_rule(self, rule_id: str) -> None:
        name = next(r.name for r in self.rules if r.id == rule_id)
        confirm(
            t('Delete the rule "{name}"?', name=name),
            DiagState.delete_rule,
            value=rule_id,
            title=t('Delete rule?'),
            yes=t('Delete'),
            no=t('Cancel'),
            destructive=True,
        )

    def delete_rule(self, rule_id: str) -> None:
        self._store_rules(tuple(r for r in self.rules if r.id != rule_id))
        if self.rule_id == rule_id:
            self.rule_editing = False

    def _store_rules(self, rules: tuple[Rule, ...]) -> None:
        check_rules.save_all(rt().store, rules)
        self.rules = rules

    def mute(self, key: str) -> None:
        """Turns a built-in finding off."""
        if key in check_rules.BUILTIN:
            self._store_muted((*self.muted, key))
            self.last_muted = key
            toast(
                t('Turned off in the Check'),
                description=t('Turn it back on in "Check rules".'),
                action=(t('Undo'), DiagState.undo_mute),
            )

    def undo_mute(self) -> None:
        self.unmute(self.last_muted)

    def unmute(self, key: str) -> None:
        self._store_muted(tuple(x for x in self.muted if x != key))

    def _store_muted(self, muted: tuple[str, ...]) -> None:
        check_rules.save_muted(rt().store, muted)
        self.muted = check_rules.load_muted(rt().store)

    # ------------------------------------------------------------ export

    def hold(self) -> None:
        """Keeps the call on screen for the file: another one may open while the dialog waits."""
        opened = self.record
        if opened is not None and self.selected in (RECORD, opened.call_id):
            self.saving = Export(opened, self.messages(), self.rtp)
        else:
            self.saving = Export(sip=self.messages())

    def export_ladder(self) -> None:
        self.hold()
        save_file(DiagState.write_ladder, name='escada-sip.txt', types=(t('Text (*.txt)'),))

    def write_ladder(self, path: str) -> None:
        self._write(path, export.ladder_text(self.saving.sip))

    def export_sip(self) -> None:
        self.hold()
        save_file(DiagState.write_sip, name='mensagens-sip.txt', types=(t('Text (*.txt)'),))

    def write_sip(self, path: str) -> None:
        self._write(path, export.sip_text(self.saving.sip))

    def export_pcap(self) -> None:
        self.hold()
        save_file(DiagState.write_pcap, name='sip.pcap', types=('PCAP (*.pcap)',))

    def write_pcap(self, path: str | tuple[str, ...]) -> None:
        self._write(path, pcap.sip_pcap(self.saving.sip))

    def export_capture(self) -> None:
        self.hold()
        save_file(DiagState.write_capture, name='call.pcapng', types=('PCAPNG (*.pcapng)',))

    def write_capture(self, path: str | tuple[str, ...]) -> None:
        record = self.saving.record
        data = rt().engine.captures.pcapng(record.ref) if record else None
        if data is None:  # newer calls took its place while the dialog was open
            toast(t('The packets of this call are no longer in memory'), tone='warning')
            return
        self._write(path, data)

    def export_package(self, summary: str) -> None:
        self.summary = summary
        self.hold()
        save_file(DiagState.write_package, name='sonare-call.zip', types=('ZIP (*.zip)',))

    def write_package(self, path: str | tuple[str, ...]) -> None:
        record, sip, samples = self.saving
        if record is not None:
            logs = rt().journal.logs
            digits = rt().journal.dtmf.get(record.ref, ())
            if prefs.load(rt().store).hide_digits:
                sip, digits, logs = mask.messages(sip), mask.digits(digits), mask.logs(logs)
            data = package.build(record, sip, samples, self.summary, logs, digits)
            self._write(path, data)

    def export_sipp(self) -> None:
        self.hold()
        save_file(DiagState.write_sipp, name='sipp-scenario.xml', types=('XML (*.xml)',))

    def write_sipp(self, path: str) -> None:
        self._write(path, sipp.scenario(self.saving.sip))

    def export_report(self) -> None:
        self.hold()
        save_file(DiagState.write_report, name='relatorio-chamada.json', types=('JSON (*.json)',))

    def write_report(self, path: str) -> None:
        record, sip, samples = self.saving
        digits = rt().journal.dtmf.get(record.ref, ()) if record else ()
        if prefs.load(rt().store).hide_digits:
            sip, digits = mask.messages(sip), mask.digits(digits)
        data = export.report(record, sip, samples, digits)
        self._write(path, json.dumps(data, ensure_ascii=False, indent=2))

    def export_logs(self) -> None:
        save_file(DiagState.write_logs, name='sonare-logs.txt', types=(t('Text (*.txt)'),))

    def write_logs(self, path: str) -> None:
        self._write(path, export.logs_text(rt().journal.logs))

    def _write(self, path: str | tuple[str, ...], content: str | bytes) -> None:
        target = Path(path[0] if isinstance(path, tuple) else path)
        try:
            if isinstance(content, bytes):
                target.write_bytes(content)
            else:
                target.write_text(content, encoding='utf-8')
        except OSError as exc:
            toast(t('Could not save'), description=str(exc), tone='destructive')
            return
        toast(t('Saved to {name}', name=target.name), tone='success')

    # ------------------------------------------------------------ logs

    def pause_logs(self, paused: bool) -> None:
        self.log_paused = paused
        self.log_frozen = tuple(rt().journal.logs) if paused else ()

    def clear_logs(self) -> None:
        rt().journal.logs.clear()
        self.log_frozen = ()
