"""Home cards with the numbers of a period: rates, final codes and MOS."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import Card, Element, Grid, LineChart, PieChart, Progress, Row, Stat, Text

from sonare.fmt import measured, num
from sonare.i18n import t
from sonare.tools import codes
from sonare.tools.state import PERIODS

if TYPE_CHECKING:
    from sonare.state import Sonare
    from sonare.tools.metrics import Summary

MOS_MAX = 5.0
NO_MOS = t('No MOS sample in the period.')
NO_CALLS = t('No calls in the period.')


def _meta(s: Sonare) -> str:
    return PERIODS[s.tools.period]


def rates_card(s: Sonare, action, summary: Summary):
    with Card(title=t('Success and quality'), icon='gauge', meta=_meta(s), key='rates'):
        yield action('rates')
        with Grid(cols=4, gap=2):
            yield Stat(t('Calls in the period'), summary.total, size='sm')
            yield Stat(
                t('Success rate'),
                measured(summary.success_rate, '%', 0),
                delta=t(
                    '{answered} of {total} outgoing answered',
                    answered=summary.answered_outgoing,
                    total=summary.outgoing,
                ),
                size='sm',
            )
            yield Stat(t('Average time to answer'), measured(summary.answer_time, ' s'), size='sm')
            yield Stat(t('Average MOS'), measured(summary.mos, digits=2), size='sm')


# the color of a class of final codes; the others (no answer) are neutral
CLASS_COLORS = {
    '2': 'var(--success)',
    '3': 'var(--info, #2563eb)',
    '4': 'var(--warning)',
    '5': 'var(--destructive)',
    '6': 'var(--destructive)',
}
SHADES = (100, 65, 45, 30)  # percent of the class color: codes of one class stay apart


def slice_colors(codes: list[str]) -> list[str]:
    """One color per code, by class. The codes come sorted."""
    seen: dict[str, int] = {}
    colors = []
    for code in codes:
        base = CLASS_COLORS.get(code[:1], 'var(--muted-foreground)')
        n = seen.get(base, 0)
        seen[base] = n + 1
        colors.append(f'color-mix(in srgb, {base} {SHADES[n % len(SHADES)]}%, var(--card))')
    return colors


def codes_card(s: Sonare, action, summary: Summary):
    with Card(title=t('Final SIP codes'), icon='chart-pie', meta=_meta(s), key='codes'):
        yield action('codes')
        if not summary.codes:
            yield Text(NO_CALLS, size='sm', muted=True)
            return
        found = sorted(summary.codes)
        data = [(f'{c} {codes.describe(int(c))}' if c.isdigit() else c, n) for c, n in found]
        # the chart colors by position; home.css reads these, so slices and legend match the class
        colors = slice_colors([c for c, _ in found])
        yield Element(
            'div',
            PieChart(data, donut=True, legend=True, center=(str(summary.total), t('calls'))),
            classes='class-colors',
            style={f'--code-{n}': color for n, color in enumerate(colors, 1)},
        )


def mos_day_card(s: Sonare, action, summary: Summary):
    with Card(title=t('MOS by day'), icon='chart-line', meta=_meta(s), key='mos_day'):
        yield action('mos_day')
        if not summary.mos_by_day:
            yield Text(NO_MOS, size='sm', muted=True)
            return
        days = [f'{day[8:]}/{day[5:7]}' for day, _ in summary.mos_by_day]
        yield LineChart({'MOS': [round(v, 2) for _, v in summary.mos_by_day]}, labels=days)


def _mos_rows(s: Sonare, action, name: str, title: str, items: tuple[tuple[str, float], ...]):
    with Card(title=title, icon='chart-bar', meta=_meta(s), key=name):
        yield action(name)
        if not items:
            yield Text(NO_MOS, size='sm', muted=True)
            return
        for label, v in items:  # rows, not a chart: one horizontal bar collapses to no height
            with Row(gap=3, align='center', key=f'{name}-{label}'):
                yield Text(label, size='sm', truncate=True, width='40%')
                yield Progress(v / MOS_MAX * 100, grow=True)
                yield Text(num(v), size='sm', weight='medium')


def mos_account_card(s: Sonare, action, summary: Summary):
    yield from _mos_rows(s, action, 'mos_account', t('MOS by account'), summary.mos_by_account)


def mos_target_card(s: Sonare, action, summary: Summary):
    yield from _mos_rows(s, action, 'mos_target', t('MOS by destination'), summary.mos_by_target)


STATS = {
    'rates': rates_card,
    'codes': codes_card,
    'mos_day': mos_day_card,
    'mos_account': mos_account_card,
    'mos_target': mos_target_card,
}
