"""The sound of the open call: the last measures as bars, sent above the line, received below."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import Html

from sonare.i18n import t
from sonare.telephony.models import LEVELS_KEPT

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sonare.telephony.models import LevelsSeen

BARS = LEVELS_KEPT - 1  # one more is kept: the bar that is sliding out on the left
HEIGHT = 52  # of the drawing, in CSS pixels
MIDDLE = HEIGHT / 2
GAP = 2  # between the middle line and a bar
CAPS = 2  # room for the round end of the longest bar
DOT = 0.01  # silence: a bar this short shows as a dot, by its round caps


def wave(seen: Sequence[LevelsSeen], codec: str, *, held: bool, tick: float) -> Html:
    """A new drawing per measure; the CSS slides it one bar in `tick` seconds."""
    padded = [(0, 0)] * (LEVELS_KEPT - len(seen)) + [(x.sent, x.received) for x in seen]
    sent = _path([up for up, _ in padded], -1)
    received = _path([down for _, down in padded], 1)
    name = t('Sound of the call: microphone above, other side below')
    classes = 'wave is-held' if held else 'wave'
    tag = t'<span class="wave-tag">RTP · {codec}</span>' if codec else ''
    box = f'0 0 {BARS} {HEIGHT}'
    return Html(
        t'<div class={classes} role="img" aria-label={name} style={f"--tick: {tick}s"}>'
        t'<div class="wave-window"><svg viewBox={box} preserveAspectRatio="none" '
        t'aria-hidden="true"><path class="wave-tx" d={sent} /><path class="wave-rx" d={received} />'
        t'</svg></div>{tag}</div>',
        key='levels',
        grow=True,
    )


def _path(values: Sequence[int], side: int) -> str:
    """One stroke per measure, the newest at the right edge; `side` is -1 above and 1 below."""
    longest = MIDDLE - GAP - CAPS
    return ''.join(
        f'M{i - 0.5} {MIDDLE + side * GAP}v{side * max(DOT, value / 100 * longest):.2f}'
        for i, value in enumerate(values)
    )
