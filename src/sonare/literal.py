"""Text that shows as it came. Ardor reads inline Markdown in titles and descriptions, and what
Sonare puts there (paths, contact names, numbers like `*97`, SIP errors) is data, not Markdown."""

from __future__ import annotations

import re
from typing import Any

import ardor

_MARKS = re.compile(r'[\\`*\[]')


def literal(text: str) -> str:
    return _MARKS.sub(r'\\\g<0>', text)


class Item(ardor.Item):
    """Ardor's `Item` with a literal title and description."""

    def __init__(
        self,
        *children: Any,
        title: str | None = None,
        description: str | None = None,
        **props: Any,
    ) -> None:
        super().__init__(
            *children,
            title=title and literal(title),
            description=description and literal(description),
            **props,
        )


class Alert(ardor.Alert):
    """Ardor's `Alert` with a literal title and text."""

    def __init__(self, title: str | None = None, text: str | None = None, **props: Any) -> None:
        super().__init__(title and literal(title), text and literal(text), **props)
