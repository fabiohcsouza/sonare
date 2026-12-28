"""Two side-by-side panes with a draggable divider; the size is stored per page."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

from ardor import (
    Button,
    Column,
    Input,
    PageHeader,
    Resizable,
    Row,
    Separator,
    Sheet,
    Text,
    Tooltip,
    markdown_escape,
)

from sonare.desk import layout
from sonare.desk.state import DeskState
from sonare.i18n import t

if TYPE_CHECKING:
    from collections.abc import Generator

    from ardor.app import Handler

    from sonare.state import Sonare

# page content width (without the sidebar): ~1000px window with the sidebar open
STACK_BELOW = '53rem'


def panes(
    s: Sonare, page: str, cls: str = '', stack_below: str = STACK_BELOW, **props: Any
) -> Resizable:
    """Use with `with`; `page` is a key of `layout.PANES`. Narrower than `stack_below`, Ardor
    stacks the panes and drops the divider (the `stacked` class leaves the rest to the page CSS).
    """
    if page in s.desk.closed_lists:
        cls += ' wide'  # the open item alone (shell.css)
    return Resizable(
        sizes=list(s.desk.panes[page]),
        minimum=list(layout.PANES[page][1]),
        with_handle=True,
        stack_below=stack_below,
        cls=f'panes {cls}'.strip(),
        key=f'panes-{page}',
        **props,
    ).on('change', DeskState.resize, page)


def info(text: str, **props: Any) -> Tooltip:
    """The "i" with an explanation: it opens on hover and on keyboard focus."""
    button = Button(icon='info', variant='ghost', size='sm', aria_label=text, cls='info-tip')
    return Tooltip(button, text, **props)


def explained(control: Any, text: str, **props: Any) -> Row:
    """A control with no `info=` of its own (Switch), followed by its "i"."""
    return Row(control, info(text), gap=1, align='center', **props)


def page_header(
    title: str, *actions: Any, description: str = '', subtitle: str = '', **props: Any
) -> PageHeader:
    """Title with its "i" and the actions at the right. `subtitle` is data: it stays in sight."""
    tip = [info(description, cls='title-info')] if description else []
    under = markdown_escape(subtitle) if subtitle else None
    return PageHeader(markdown_escape(title), *tip, *actions, description=under, **props)


def page_top(title: str, *actions: Any, **props: Any):
    """The top of every page: `page_header` one size up, and a line below."""
    yield page_header(title, *actions, cls='page-top', **props)
    yield Separator()


def list_toggle(s: Sonare, page: str) -> Button:
    """Closes and opens the side list (or menu) of a page."""
    closed = page in s.desk.closed_lists
    return Button(
        icon='panel-left-open' if closed else 'panel-left-close',
        variant='ghost',
        size='sm',
        tooltip=t('Show the list') if closed else t('Hide the list'),
        on_click=DeskState.toggle_list,
        value=page,
        cls='list-toggle',
        key=f'{page}-list-toggle',
    )


def side_layout(s: Sonare, page: str) -> str:
    """Classes of the menu-and-content layout; closed, the menu keeps only its icons."""
    return 'st-layout closed' if page in s.desk.closed_lists else 'st-layout'


def nav_button(
    label: str, icon: str, *, chosen: bool, closed: bool = False, **props: Any
) -> Button:
    """One entry of the side menu (`st-nav`) of Settings and Tools."""
    if closed:
        props |= {'tooltip': label, 'aria_label': label}
    return Button(
        '' if closed else label,
        icon=icon,
        variant='secondary' if chosen else 'ghost',
        justify='start',
        width='100%',
        aria_current='page' if chosen else None,
        **props,
    )


@contextmanager
def side_sheet(title: str, *, key: str, size: str = 'lg', **props: Any) -> Generator[None]:
    """What is created, edited or read beside the page. A confirmation, or one or two short
    fields, stays a `Dialog`. Use with `with`; `open` follows the state given (open by default).
    """
    props.setdefault('open', True)
    with Sheet(title=title, size=size, key=key, **props), Column(gap=3):
        yield


def form_end(cancel: Handler, ok: Button, *, cancel_key: str | None = None) -> Row:
    """The end of a form: Cancel and the button that does it, at the right."""
    back = Button(t('Cancel'), variant='ghost', on_click=cancel, key=cancel_key)
    return Row(back, ok, gap=2, justify='end')


def list_head(search: Any, placeholder: str, count: str, extra: Any = None, *, key: str):
    """The top of a pane's list: search, then the total and a filter. Same on every page."""
    with Column(gap=2, pad='1rem 1rem 0.5rem'):
        yield Input(
            search,
            placeholder=placeholder,
            type='search',
            icon='search',
            clearable=True,
            key=key,
        )
        with Row(gap=2, align='center', justify='between'):
            yield Text(count, size='xs', muted=True, truncate=True)
            if extra is not None:
                yield extra
    yield Separator()
