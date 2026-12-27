"""What a run records about a call that fails, in its Summary and CSV."""

from typing import Any, override

from simple_phone import CallFailed

from sonare.automation.catalog import new_step
from sonare.automation.summary import CallRow
from test_automation import ANY, FakeCall, FakePhone, call, run, script


class Rejected(FakeCall):
    """As simple-phone does it: the refusal arrives before the final report."""

    @override
    async def answered(self, timeout: float | None = None) -> None:
        self.code, self.reason = 486, 'Busy Here'
        raise CallFailed(486, 'Busy Here', 'answered')


class Busy(FakePhone):
    @override
    async def dial(self, target: str, headers: Any = None, *, bodies: Any = ()) -> FakeCall:
        return Rejected(self, target)


def last_row(notes: list[Any]) -> CallRow:
    return [n for n in notes if isinstance(n, CallRow)][-1]


def test_rejected_call_keeps_its_code_and_reason() -> None:
    ok, notes = run(script(*call()), Busy(), ANY)
    row = last_row(notes)
    assert not ok
    assert (row.status, row.code, row.reason) == ('failed', 486, 'Busy Here')


def test_call_that_fails_at_a_later_step_keeps_what_was_measured() -> None:
    ok, notes = run(script(*call(new_step('expect_dtmf', digits='9'))), FakePhone(), ANY)
    row = last_row(notes)
    assert not ok
    assert (row.status, row.code, row.reason, row.seconds) == ('failed', 200, 'OK', 1.5)


def test_call_of_a_script_without_hang_up_is_closed_as_passed() -> None:
    steps = (new_step('number', value='1002'), new_step('dial'))
    ok, notes = run(script(*steps), FakePhone(), ANY)
    row = last_row(notes)
    assert ok
    assert (row.status, row.code, row.seconds) == ('passed', 200, 1.5)
