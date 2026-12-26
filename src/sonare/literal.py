"""Text that shows as it came. Ardor reads inline Markdown in titles and descriptions, and what
Sonare puts there (paths, contact names, numbers like `*97`, SIP errors) is data, not Markdown."""

from __future__ import annotations

from typing import Any

import ardor
from ardor import markdown_escape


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
            title=title and markdown_escape(title),
            description=description and markdown_escape(description),
            **props,
        )


class Alert(ardor.Alert):
    """Ardor's `Alert` with a literal title and text."""

    def __init__(self, title: str | None = None, text: str | None = None, **props: Any) -> None:
        super().__init__(title and markdown_escape(title), text and markdown_escape(text), **props)
