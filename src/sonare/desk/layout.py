"""The Home layout: two columns of cards; a card in neither column is hidden."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from typing import Any

CARDS = (
    'today', 'pinned', 'recent', 'accounts', 'contacts', 'alerts', 'quality', 'mode',
    'rates', 'codes', 'mos_day', 'mos_account', 'mos_target',
)  # fmt: skip
# out of the default, offered by Add: mos_account, mos_target
DEFAULT = (
    ('today', 'rates', 'codes', 'mos_day', 'recent', 'pinned'),
    ('alerts', 'mode', 'accounts', 'quality', 'contacts'),
)
Columns = tuple[tuple[str, ...], tuple[str, ...]]
DOCK_WIDTH, DOCK_MIN, DOCK_MAX = 352, 320, 544  # px: the docked phone (22rem, 20 to 34rem)


def clamp_dock(raw: str | None) -> int:
    """The stored docked-phone width, within limits; a non-number falls back to the default."""
    try:
        return min(DOCK_MAX, max(DOCK_MIN, int(raw or '')))
    except ValueError:
        return DOCK_WIDTH


def fab_place(raw: str | None) -> tuple[float, float] | None:
    """Where the round phone button is, from 0 to 1 of the free width and height; `None` for its
    usual corner."""
    try:
        x, y = (float(n) for n in json.loads(raw or ''))
    except ValueError, TypeError:
        return None
    return (x, y) if 0 <= x <= 1 and 0 <= y <= 1 else None


def load(raw: str | None) -> Columns:
    """Reads what was stored; anything in a bad format falls back to the default."""
    try:
        left, right = json.loads(raw or '')
        seen = [*left, *right]
        if all(c in CARDS for c in seen) and len(set(seen)) == len(seen):
            return tuple(map(str, left)), tuple(map(str, right))
    except ValueError, TypeError:
        pass
    return DEFAULT


def dump(cols: Columns) -> str:
    return json.dumps(cols)


COLUMN_RATIOS = {'2:1': '2fr 1fr', '3:2': '3fr 2fr', '1:1': '1fr 1fr', 'single': '1fr'}
DEFAULT_COLUMNS = '2:1'
SIZES = ('normal', 'compact', 'wide')
HEIGHTS = (144, 1200)  # px a card dragged by its corner stays within


@dataclass(frozen=True)
class View:
    """How Home shows: the column ratio and each card's size (sizes keeps only non-normal ones)
    and the height in px of the cards dragged by the corner."""

    columns: str = DEFAULT_COLUMNS
    sizes: tuple[tuple[str, str], ...] = ()
    heights: tuple[tuple[str, int], ...] = ()

    def size(self, card: str) -> str:
        return dict(self.sizes).get(card, 'normal')

    def height(self, card: str) -> int | None:
        return dict(self.heights).get(card)


def load_view(raw: str | None) -> View:
    """Reads what was stored; bad columns, cards or sizes fall back to the defaults."""
    try:
        saved = json.loads(raw or '')
    except ValueError:
        return View()
    if not isinstance(saved, dict):
        return View()
    columns = saved.get('columns')
    if not (isinstance(columns, str) and columns in COLUMN_RATIOS):
        columns = DEFAULT_COLUMNS
    return View(columns, saved_sizes(saved), saved_heights(saved))


def saved_sizes(saved: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    """The sizes that are not the normal one, in the order of the cards."""
    raw = saved.get('sizes')
    if not isinstance(raw, dict):
        return ()
    found: list[tuple[str, str]] = []
    for card in CARDS:
        size = raw.get(card)
        if isinstance(size, str) and size in SIZES and size != 'normal':
            found.append((card, size))
    return tuple(found)


def saved_heights(saved: dict[str, Any]) -> tuple[tuple[str, int], ...]:
    """The heights in px, within limits; a height that is not an integer is ignored."""
    raw = saved.get('heights')
    if not isinstance(raw, dict):
        return ()
    found: list[tuple[str, int]] = []
    for card in CARDS:
        height = raw.get(card)
        if isinstance(height, int) and not isinstance(height, bool):
            found.append((card, _clamp(height)))
    return tuple(found)


def dump_view(view: View) -> str:
    saved: dict[str, object] = {'columns': view.columns, 'sizes': dict(view.sizes)}
    if view.heights:
        saved['heights'] = dict(view.heights)
    return json.dumps(saved)


def view_columns(view: View, columns: str) -> View:
    return replace(view, columns=columns) if columns in COLUMN_RATIOS else view


def view_size(view: View, card: str, size: str) -> View:
    if card not in CARDS or size not in SIZES:
        return view
    sizes = dict(view.sizes)
    if size == 'normal':
        sizes.pop(card, None)
    else:
        sizes[card] = size
    kept = tuple((c, sizes[c]) for c in CARDS if c in sizes)
    return replace(view, sizes=kept)


def view_height(view: View, card: str, height: int | None) -> View:
    """`None` gives the card back its own height."""
    if card not in CARDS:
        return view
    heights = dict(view.heights)
    if height is None:
        heights.pop(card, None)
    else:
        heights[card] = _clamp(height)
    return replace(view, heights=tuple((c, heights[c]) for c in CARDS if c in heights))


def _clamp(height: int) -> int:
    return min(max(height, HEIGHTS[0]), HEIGHTS[1])


Band = str | tuple[tuple[str, ...], tuple[str, ...]]


def bands(cols: Columns, view: View) -> tuple[Band, ...]:
    """Where each card goes: a wide card takes a full row, splitting both columns at its index."""
    pos = [0, 0]
    found: list[Band] = []
    for index, side, card in wide_cards(cols, view):
        stops = [min(index, len(column)) for column in cols]
        pair = (
            narrow(cols[0], pos[0], stops[0], view),
            narrow(cols[1], pos[1], stops[1], view),
        )
        pos = [max(pos[0], stops[0]), max(pos[1], stops[1])]
        if pair[0] or pair[1]:
            found.append(pair)
        found.append(card)
        pos[side] = max(pos[side], index + 1)
    rest = (
        narrow(cols[0], pos[0], None, view),
        narrow(cols[1], pos[1], None, view),
    )
    if rest[0] or rest[1]:
        found.append(rest)
    return tuple(found)


def wide_cards(cols: Columns, view: View) -> list[tuple[int, int, str]]:
    """The wide cards in order: index, side and card."""
    return sorted(
        (i, side, card)
        for side, column in enumerate(cols)
        for i, card in enumerate(column)
        if view.size(card) == 'wide'
    )


def narrow(column: tuple[str, ...], start: int, stop: int | None, view: View) -> tuple[str, ...]:
    """The cards of a column from `start` to `stop` (`None`: the end), wide ones left out."""
    return tuple(c for c in column[start:stop] if view.size(c) != 'wide')


def hidden(cols: Columns) -> tuple[str, ...]:
    return tuple(c for c in CARDS if c not in cols[0] and c not in cols[1])


def hide(cols: Columns, card: str) -> Columns:
    left, right = cols
    return tuple(c for c in left if c != card), tuple(c for c in right if c != card)


NEW_STATS = ('rates', 'codes', 'mos_day')  # the statistics cards of the default


def add_left(cols: Columns, card: str) -> Columns:
    return cols if card in (*cols[0], *cols[1]) else ((*cols[0], card), cols[1])


def add(cols: Columns, card: str) -> Columns:
    """The card returns to the column with fewer cards (the left one on a tie)."""
    if card in cols[0] or card in cols[1]:
        return cols
    if len(cols[1]) < len(cols[0]):
        return cols[0], (*cols[1], card)
    return (*cols[0], card), cols[1]


# Side-by-side panes with a draggable divider: page -> (default sizes, minimum), in %.
# A list stops at the width its filters need (CSS); the floor here only stops collapse.
_LIST = ((30.0, 70.0), (10.0, 45.0))
PANES = {
    'accounts': ((22.0, 78.0), (10.0, 30.0)),  # a narrow list: the account form needs the room
    'contacts': _LIST,
    'scripts': _LIST,
    'history': _LIST,
    'messages': _LIST,
    'tools': _LIST,
    'settings': ((22.0, 78.0), (10.0, 45.0)),  # short section names, no filters
    'logs': ((56.0, 44.0), (30.0, 30.0)),
    'trace': ((60.0, 40.0), (30.0, 30.0)),
}
Panes = dict[str, tuple[float, ...]]
SUM_SLACK = 0.5  # same tolerance Resizable accepts


def valid_panes(page: str, sizes: Any) -> tuple[float, ...] | None:
    """Sizes are numbers summing to ~100 and respect the page minimum; else None."""
    floor = PANES[page][1]
    try:
        nums = tuple(float(n) for n in sizes)
    except TypeError, ValueError:
        return None
    if len(nums) != len(floor) or abs(sum(nums) - 100) > SUM_SLACK:
        return None
    return nums if all(n >= m for n, m in zip(nums, floor, strict=True)) else None


def load_panes(raw: str | None) -> Panes:
    """What was stored; a missing page or invalid sizes fall back to the default."""
    try:
        saved = json.loads(raw or '')
    except ValueError:
        saved = None
    if not isinstance(saved, dict):
        saved = {}
    return {page: valid_panes(page, saved.get(page)) or PANES[page][0] for page in PANES}
