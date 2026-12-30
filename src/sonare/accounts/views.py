"""The Accounts page: the list with search and filters, and the editor of one account."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import (
    Avatar,
    Badge,
    Button,
    Card,
    Column,
    DescriptionList,
    DropdownMenu,
    Element,
    Empty,
    Input,
    MenuItem,
    MenuSeparator,
    Pagination,
    Popover,
    Row,
    Scroll,
    Select,
    Separator,
    Switch,
    Tabs,
    Text,
)
from ardor.components.groups import ItemActions, ItemContent, ItemMedia
from simple_phone import redact

from sonare.accounts import bulk, editor
from sonare.desk.panes import (
    list_top,
    page_header,
    page_top,
    panes,
    rail_tip,
)
from sonare.i18n import t
from sonare.literal import Item
from sonare.settings.views import DEFAULT_CODECS
from sonare.state import Sonare
from sonare.tools.codes import describe
from sonare.tools.sip import parse_uri, valid_host
from sonare.ui.keepalive import clock_of, latency_text

if TYPE_CHECKING:
    from ardor import Node

    from sonare.accounts.handlers import AccountView

KIND_LABELS = {'register': t('Register'), 'ip': t('By IP'), 'local': t('Local')}
STATE_WORDS = {
    'registered': t('registered'),
    'ready': t('ready'),
    'connecting': t('connecting'),
    'failed': t('failed'),
    'off': t('off', ctx='fem'),
}
DOT = {
    'registered': 'success',
    'ready': 'success',
    'connecting': 'warning',
    'failed': 'destructive',
}
HOLLOW = {'background': 'transparent', 'box-shadow': 'inset 0 0 0 1px currentColor'}
TABS = (
    ('all', t('All')),
    ('ready', t('Ready')),
    ('failed', t('Failures')),
    ('off', t('Off', ctx='accounts')),
)
DESCRIPTION = t(
    'PBX extension (Register), IP trunk or Local account for tests. Click an account to edit.'
)


def _in_tab(view: AccountView, tab: str) -> bool:
    a = view.account
    match tab:
        case 'ready':
            return a.enabled and view.status in ('registered', 'ready')
        case 'failed':
            return a.enabled and view.status == 'failed'
        case 'off':
            return not a.enabled
        case _:
            return True


def _kind_ok(s: Sonare, view: AccountView, kind: str) -> bool:
    a = view.account
    match kind:
        case 'nopass':
            return needs_password(s, view)
        case 'dnd':
            return a.dnd
        case 'all':
            return True
        case _:
            return a.kind == kind


def needs_password(s: Sonare, view: AccountView) -> bool:
    """A Registration account with no password in the session or the vault: REGISTER will fail."""
    return view.account.register and view.account.id not in s.passwords


PER_PAGE = 10


def visible(s: Sonare) -> list[AccountView]:
    words = s.account_search.value.strip().lower().split()
    found = []
    for view in s.accounts:
        a = view.account
        hay = f'{a.label} {a.id} {a.user} {a.server} {a.description} {KIND_LABELS[a.kind]}'.lower()
        if (
            all(w in hay for w in words)
            and _in_tab(view, s.account_tab)
            and _kind_ok(s, view, s.account_kind)
        ):
            found.append(view)
    return found


def page(s: Sonare):
    yield from page_top(t('Accounts'), *header_actions(s), description=DESCRIPTION)
    if not s.accounts and not s.form.open:
        yield Empty(
            Button(t('Add account'), icon='plus', on_click=Sonare.new_account),
            icon='users',
            title=t('No account'),
            description=t(
                'Add the PBX extension (Register), an IP trunk or a Local '
                'account for tests. Without an account, Sonare calls an IP '
                'or a URI directly.'
            ),
        )
        return
    viewed = next((v for v in s.accounts if v.account.id == s.account_view), None)
    with panes(s, 'accounts', 'split open' if s.form.open or viewed else 'split'):
        with Card(pad=0, gap=0, key='account-list'):
            yield list_top(s, 'accounts')
            yield from account_list(s)
        if s.form.open:
            with Card(key='account-card'):
                yield from editor.page(s)
        elif viewed:
            with Card(key='account-card'):
                yield from account_page(s, viewed)
        else:
            yield Empty(
                icon='user',
                title=t('No account selected'),
                description=t('Choose an account from the list.'),
            )
    yield from bulk.dialog(s)


def account_page(s: Sonare, view: AccountView):
    """What the account is doing now, read only. The pencil opens the form."""
    a = view.account
    with Column(gap=4, key='account-view'):
        yield page_header(
            redact(a.label),
            *editor.account_actions(s, a),
            Button(
                icon='pencil',
                variant='outline',
                size='sm',
                tooltip=t('Edit'),
                on_click=Sonare.edit_account,
                value=a.id,
                key='account-edit',
            ),
            Button(
                icon='x',
                variant='ghost',
                size='sm',
                tooltip=t('Close'),
                on_click=Sonare.close_account,
                key='account-close',
            ),
            subtitle=f'{KIND_LABELS[a.kind]} · {a.user}@{a.server}:{a.port}',
        )
        yield Separator()
        yield account_facts(s, view)
        yield Separator()
        yield Text(t('Keep alive'), weight='medium')
        yield keepalive_facts(s, view)
        if a.register:
            with Row(justify='end'):
                yield Button(
                    t('Register now'),
                    on_click=Sonare.register,
                    value=a.id,
                    icon='refresh-cw',
                    variant='outline',
                    disabled=not a.enabled or s.engine != 'running',
                    key='account-register',
                )


def account_facts(s: Sonare, view: AccountView) -> DescriptionList:
    a, saved = view.account, s.prefs.saved
    status = t('Not registered') if a.enabled and view.status == 'off' else _status_word(view)
    return DescriptionList(
        {
            t('Status'): Row(status_dot(view), Text(status), gap=2, align='center'),
            t('Last account result'): _result_text(view) if view.detail != status else '—',
            t('Server'): _endpoint(a.server, a.port),
            t('Outbound proxy'): _endpoint(a.proxy),
            t('Transport'): saved.transport.upper(),
            t('Codecs'): ', '.join(saved.codecs or DEFAULT_CODECS),
        },
        key='account-facts',
    )


def _endpoint(text: str, port: int | None = None) -> str:
    """Show only the host and port, never URI userinfo, parameters, or headers."""
    host = text.strip().removeprefix('[').removesuffix(']')
    if not valid_host(host):
        uri = text.strip()
        if '<' not in uri and not uri.lower().startswith(('sip:', 'sips:')):
            uri = f'sip:{uri}'
        try:
            parsed = parse_uri(uri)
        except ValueError:
            return '—'
        host, port = parsed.host, parsed.port or port
    if not host:
        return '—'
    if port is None:
        return host
    return f'[{host}]:{port}' if ':' in host else f'{host}:{port}'


def keepalive_facts(s: Sonare, view: AccountView) -> DescriptionList:
    a = view.account
    last = view.pings[-1] if view.pings else None
    reply = f'{last.code or t("no response")} · {clock_of(last.at)}' if last else '—'
    return DescriptionList(
        {
            t('UDP keep alive (s)'): str(a.keepalive) if a.keepalive else t('Off'),
            t('OPTIONS interval (s)'): str(s.prefs.monitor_interval)
            if a.enabled and a.monitor
            else t('Off'),
            t('Last OPTIONS'): reply,
            t('Last latency'): latency_text(view) if view.latency_ms is not None else '—',
        },
        key='account-keepalive',
    )


def account_list(s: Sonare):
    shown = visible(s)
    with Element('div', classes='pane-head'):
        yield from filters(s)
        if shown:
            yield from bulk.toolbar(s, shown)
    if not shown:
        yield Empty(
            Button(
                t('Clear filter'),
                variant='outline',
                on_click=Sonare.clear_account_filter,
            ),
            icon='search-x',
            title=t('No account matches this filter'),
            description=t('Change the search, tab or type.'),
        )
        return
    pages = -(-len(shown) // PER_PAGE)
    first = (max(1, min(s.account_page, pages)) - 1) * PER_PAGE
    rows: list[Node] = [row(s, view) for view in shown[first : first + PER_PAGE]]
    if pages > 1:
        rows.append(Pagination(Sonare.account_page, pages=pages, key='account-pages'))
    yield Scroll(Element('div', *rows, classes='list pane-body'))


def header_actions(s: Sonare):
    any_dnd = any(v.account.dnd for v in s.accounts)
    all_dnd = bool(s.accounts) and all(v.account.dnd for v in s.accounts)
    yield DropdownMenu(
        trigger_icon='ellipsis',
        tooltip=t('More'),
        align='end',
        key='accounts-menu',
        items=[
            MenuItem(
                t('Do not disturb on all accounts'),
                Sonare.dnd_all,
                value=True,
                disabled=all_dnd or not s.accounts,
            ),
            MenuItem(
                t('Turn off do not disturb on all'),
                Sonare.dnd_all,
                value=False,
                disabled=not any_dnd,
            ),
            MenuSeparator(),
            MenuItem(t('Import accounts...'), Sonare.import_accounts, icon='upload'),
            MenuItem(
                t('Export accounts...'),
                Sonare.export_accounts,
                icon='download',
                disabled=not s.accounts,
            ),
        ],
    )
    yield Button(t('New account'), icon='plus', variant='primary', on_click=Sonare.new_account)


def filters(s: Sonare):
    nopass = sum(1 for v in s.accounts if needs_password(s, v))
    dnd = sum(1 for v in s.accounts if v.account.dnd)
    kinds = [('all', t('All types')), *KIND_LABELS.items()]
    kinds += [
        ('nopass', t('No password · {n}', n=nopass)),
        ('dnd', t('Do not disturb · {n}', n=dnd)),
    ]
    used = s.account_kind != 'all'
    yield Row(  # the same head as History: search and Filters, then the tabs
        Input(
            s.account_search,
            placeholder=t('Search'),
            type='search',
            icon='search',
            clearable=True,
            key='account-search',
            grow=True,
        ),
        Popover(
            Element(
                'div',
                Select(Sonare.account_kind, kinds, label=t('Type'), key='account-kind'),
                classes='history-filters',
            ),
            trigger_text=t('Filters · {n}', n=1) if used else t('Filters'),
            trigger_icon='list-filter',
            variant='secondary' if used else 'outline',
            align='end',
            key='account-more',
        ),
        gap=2,
        align='center',
    )
    yield Tabs(value=Sonare.account_tab, tabs=list(TABS), key='account-tab')


def _status_word(view: AccountView) -> str:
    return STATE_WORDS.get(view.status, '…') if view.account.enabled else t('disabled')


def _result_text(view: AccountView) -> str:
    # A SIP reason phrase comes from the peer. Display the app's reference phrase instead.
    code = view.detail.partition(' ')[0]
    if len(code) == 3 and code.isascii() and code.isdecimal():
        return f'{code} {describe(int(code))}'
    return redact(view.detail) or '—'


def _detail(view: AccountView) -> str:
    a = view.account
    text = _status_word(view)
    if not a.enabled:
        return text
    if view.status == 'failed' and view.detail:
        text = t('failed: {detail}', detail=_result_text(view))
    if view.reachable is True and view.latency_ms is not None:
        # the row has one line for this; the whole answer is on the account's page
        text += f' · {view.latency_ms:.0f} ms'
    elif a.monitor:
        text += f' · {view.options}' if view.options else t(' · OPTIONS: waiting')
    elif view.options:
        text += f' · {view.options}'
    return text


def status_dot(view: AccountView) -> Text:
    """The list status dot: filled and colored when active, a ring when disabled."""
    if view.account.enabled:
        return Text('', cls=f'ui-dot {DOT.get(view.status, "")}'.strip())
    return Text('', cls='ui-dot', muted=True, css=HOLLOW)


def _title(s: Sonare, view: AccountView) -> list[Text | Badge]:
    """The first line: the name, then a badge for what calls the user's attention."""
    a = view.account
    title = [status_dot(view), Text(a.label, weight='medium', truncate=True)]
    if s.outgoing == a.id:
        title.append(Badge(t('Default'), tone='secondary'))
    if a.dnd and a.enabled:
        title.append(Badge(t('Do not disturb'), tone='warning'))
    if needs_password(s, view):
        title.append(Badge(t('No password'), tone='destructive'))
    return title


def _where(view: AccountView) -> str:
    """The address line. The usual port and kind of account say nothing."""
    a = view.account
    where = f'{a.user}@{a.server}' + (f':{a.port}' if a.port != 5060 else '')
    if a.kind != 'register':
        where += f' · {KIND_LABELS[a.kind]}'
    if view.local:
        where += t(' · local {local}', local=view.local)
    return where


def row(s: Sonare, view: AccountView) -> Item:
    a = view.account
    lines = [
        Row(*_title(s, view), gap=2, align='center', wrap=True),
        Text(_where(view), size='xs', muted=True, mono=True, truncate=True),
        Text(_detail(view), size='xs', muted=True, key=f'state-{a.id}'),
    ]
    if a.description:
        lines.append(Text(a.description, size='xs', muted=True, truncate=True))
    return Item(
        ItemMedia(bulk.checkbox(s, a), Avatar(name=a.label)),
        ItemContent(*lines),
        ItemActions(*row_actions(s, view)),
        size='sm',
        variant='muted' if a.id == (s.form.id if s.form.open else s.account_view) else 'default',
        on_click=Sonare.show_account,
        value=a.id,
        key=f'account-{a.id}',
        **rail_tip(s, 'accounts', a.label),
    )


def row_actions(s: Sonare, view: AccountView):
    a = view.account
    yield Switch(
        a.enabled,
        aria_label=t('Account on'),
        on_change=Sonare.toggle_account,
        value=a.id,
        key=f'enabled-{a.id}',
    )
    yield DropdownMenu(
        trigger_icon='ellipsis',
        tooltip=t('More'),
        size='sm',
        align='end',
        key=f'menu-{a.id}',
        items=menu_items(s, view),
    )


def menu_items(s: Sonare, view: AccountView) -> list[MenuItem | MenuSeparator]:
    """The "…" menu of an account. The order is the tests' contract (item:N)."""
    a = view.account
    off = not a.enabled
    return [
        MenuItem(t('Edit'), Sonare.edit_account, value=a.id, icon='pencil'),
        MenuItem(t('Test'), Sonare.test_account, value=a.id, disabled=off),
        MenuItem(
            t('Turn off do not disturb') if a.dnd else t('Do not disturb'),
            Sonare.toggle_dnd,
            value=a.id,
            disabled=off,
        ),
        MenuSeparator(),
        MenuItem(
            t('Already the default') if s.outgoing == a.id else t('Use as default'),
            Sonare.choose_outgoing,
            value=a.id,
            disabled=off or s.outgoing == a.id,
        ),
        MenuItem(
            t('Duplicate (the copy starts disabled)'),
            Sonare.duplicate_account,
            value=a.id,
            icon='copy',
        ),
        MenuItem(
            t('Register now'),
            Sonare.register,
            value=a.id,
            disabled=off or not a.register,
        ),
        MenuItem(
            t('Remove the registration'),
            Sonare.unregister,
            value=a.id,
            disabled=off or view.status != 'registered',
        ),
        MenuSeparator(),
        MenuItem(
            t('Delete'),
            Sonare.ask_delete_account,
            value=a.id,
            icon='trash-2',
            destructive=True,
        ),
    ]
