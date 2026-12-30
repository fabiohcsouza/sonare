"""Messages: SIP conversations on the left and the open conversation on the right."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ardor import (
    Avatar,
    Badge,
    Button,
    Card,
    Column,
    DropdownMenu,
    Element,
    Empty,
    Icon,
    MenuItem,
    Row,
    Scroll,
    Text,
    Toggle,
    prompt,
)
from ardor.components.groups import ItemActions, ItemContent, ItemMedia

from sonare.contacts import bridge, detail, store
from sonare.contacts.chat import chat
from sonare.contacts.messages import MessagesState
from sonare.contacts.state import ContactsState
from sonare.contacts.store import Contact
from sonare.desk.panes import (
    list_head,
    list_top,
    page_top,
    panes,
    rail_tip,
    side_sheet,
)
from sonare.fmt import party, short_when
from sonare.i18n import t
from sonare.literal import Item
from sonare.state import Sonare

if TYPE_CHECKING:
    from sonare.contacts.store import Conversation

PREVIEW = (
    400  # characters of the last message in the list; the rest is the ellipsis and Ardor's hover
)
INFO_CALLS = 5  # calls with the peer on the conversation's info panel


def open_chat(s: Sonare, peer: str) -> None:
    if peer.strip():
        bridge.open_chat(s, peer.strip())


def ask_peer(s: Sonare) -> None:
    prompt(
        t('To whom?'),
        on_submit=open_chat,
        title=t('New message'),
        placeholder='1002@pbx.local',
        cancel=t('Cancel'),
    )


def shown(s: Sonare, talks: tuple[Conversation, ...]) -> list[Conversation]:
    """The conversations that the search and filter let through."""
    needle = s.messages.search.value.strip().lower()
    found = []
    for talk in talks:
        if s.messages.only_unread and not talk.unread:
            continue
        owner = store.contact_of_peer(talk.peer, s.contacts.items)
        if s.messages.only_favorites and not (owner and owner.favorite):
            continue
        name = owner.name if owner else ''
        if needle in f'{name} {talk.peer} {talk.last}'.lower():
            found.append(talk)
    return found


def messages(s: Sonare):
    m = s.messages
    talks = shown(s, m.conversations)
    yield from page_top(
        t('Messages'),
        Button(
            icon='upload',
            variant='outline',
            size='sm',
            tooltip=t('Import messages'),
            on_click=Sonare.open_transfer,
            value='messages:import',
            key='messages-import',
        ),
        Button(
            icon='download',
            variant='outline',
            size='sm',
            tooltip=t('Export messages'),
            on_click=Sonare.open_transfer,
            value='messages:export',
            key='messages-export',
        ),
        Button(
            t('New conversation'),
            icon='plus',
            variant='default',
            size='sm',
            on_click=ask_peer,
            key='new-talk',
        ),
        description=t('SIP conversations with extensions and contacts.'),
    )
    open_now = m.viewing and bool(m.current)
    with panes(s, 'messages', 'people open' if open_now else 'people'):
        with (
            Card(pad=0, key='talks', css={'min-height': '0', 'overflow': 'hidden'}),
            Column(gap=0, css={'height': '100%', 'min-height': '0'}),
        ):
            yield from talk_list(s, talks)
        if open_now:
            with Card(pad=4, key='talk', css={'min-height': '0', 'overflow': 'auto'}):
                yield from conversation(s, m.current)
        else:
            yield Empty(
                icon='message-square',
                title=t('Pick a conversation'),
                description=t('Messages with an extension or contact appear here.'),
            )
    if m.info_open and m.current:
        yield from talk_info(s, m.current)


# ---------------------------------------------------------------- list


def talk_list(s: Sonare, talks: list[Conversation]):
    m = s.messages
    total = len(m.conversations)
    word = t('conversation') if total == 1 else t('conversations')
    yield list_top(s, 'messages')
    yield from list_head(
        m.search,
        t('Name, number or message'),
        t('{shown} of {total} {word}', shown=len(talks), total=total, word=word),
        Row(
            Toggle(
                MessagesState.only_unread,
                icon='mail',
                size='sm',
                tooltip=t('Unread'),
                key='only-unread',
            ),
            Toggle(
                MessagesState.only_favorites,
                icon='star',
                size='sm',
                tooltip=t('Favorites'),
                key='only-favorite-talks',
            ),
            gap=1,
        ),
        key='talk-search',
    )
    with Scroll(grow=True, css={'min-height': '0'}), Column(gap=0, pad='0.5rem 0.5rem 3.5rem'):
        if talks:
            for talk in talks:
                yield talk_row(s, talk)
        elif total:
            yield Text(t('No conversation matches'), size='sm', muted=True, pad=3)
        else:
            yield Empty(
                Button(
                    t('New conversation'),
                    icon='plus',
                    size='sm',
                    on_click=ask_peer,
                    key='empty-new-talk',
                ),
                icon='message-square',
                title=t('No conversations'),
                description=t('Start one to exchange SIP messages.'),
            )


def talk_row(s: Sonare, talk: Conversation):
    owner = store.contact_of_peer(talk.peer, s.contacts.items)
    name = owner.name if owner else ''
    who = name or party(talk.peer)
    preview = (t('You: ') if talk.outgoing else '') + ' '.join(talk.last.split())[:PREVIEW]
    return Item(
        ItemMedia(Avatar(name=name or party(talk.peer))),
        ItemContent(
            Text(
                who,
                weight='semibold' if talk.unread else 'medium',
                truncate=True,
                mono=not name,
            ),
            Text(preview, size='xs', muted=True, truncate=True),
        ),
        ItemActions(*talk_marks(talk, owner)),
        size='sm',
        variant='muted' if s.messages.viewing and talk.peer == s.messages.current else 'default',
        on_click=open_chat,
        value=talk.peer,
        key=f'talk-{talk.peer}',
        **rail_tip(s, 'messages', who),
    )


def talk_marks(talk: Conversation, owner: Contact | None) -> list[Badge | Text | Icon]:
    """At the right of a row: the unread count, when the last message came, favorite and pin."""
    marks: list[Badge | Text | Icon] = [Text(short_when(talk.at), size='xs', muted=True)]
    if talk.unread:
        marks.insert(0, Badge(str(talk.unread), key=f'unread-{talk.peer}'))
    if owner and owner.favorite:
        marks.append(Icon('star', size=14, tooltip=t('Favorite', ctx='adj')))
    if talk.pinned:
        marks.append(Icon('pin', size=14, tooltip=t('Pinned')))
    return marks


# ---------------------------------------------------------------- conversation


def conversation(s: Sonare, peer: str):
    owner = store.contact_of_peer(peer, s.contacts.items)
    yield head(s, peer, owner)
    yield from chat(s, owner, owner.name if owner else '')


def head(s: Sonare, peer: str, owner: Contact | None):
    name = owner.name if owner else party(peer)
    sub = peer if owner else t('Not in contacts')
    return Row(
        Element(
            'span',
            Button(
                icon='arrow-left',
                variant='ghost',
                size='sm',
                tooltip=t('Back to list'),
                on_click=bridge.close,
                key='talk-back',
            ),
            classes='back-only',
        ),
        Avatar(name=name, size=10),
        Column(
            Text(name, weight='semibold', size='lg', truncate=True, mono=not owner),
            Text(sub, size='sm', muted=True, truncate=True),
            gap=0,
            grow=True,
        ),
        *head_marks(s, peer, owner),
        Button(
            icon='phone',
            tooltip=t('Call', ctx='verb'),
            size='sm',
            on_click=ContactsState.call,
            value=peer,
            key='talk-call',
        ),
        contact_button(peer, owner),
        Button(
            icon='info',
            tooltip=t('Conversation info'),
            variant='outline',
            size='sm',
            on_click=MessagesState.show_info,
            key='talk-info',
        ),
        DropdownMenu(
            trigger_icon='ellipsis',
            items=[
                MenuItem(
                    t('Delete conversation'),
                    bridge.ask_delete_chat,
                    value=peer,
                    icon='trash-2',
                    destructive=True,
                )
            ],
            size='sm',
            align='end',
            tooltip=t('More'),
            key='talk-more',
        ),
        gap=3,
        align='center',
        key='talk-head',
        cls='talk-head',
    )


def contact_button(peer: str, owner: Contact | None) -> Button:
    """Opens the contact, or saves the peer as one."""
    if owner is None:
        return Button(
            icon='user-plus',
            tooltip=t('Save contact'),
            variant='outline',
            size='sm',
            on_click=bridge.save_stranger,
            value=peer,
            key='save-stranger',
        )
    return Button(
        icon='user',
        tooltip=t('View contact'),
        variant='outline',
        size='sm',
        on_click=bridge.show_contact,
        value=owner.id,
        key='open-contact',
    )


def head_marks(s: Sonare, peer: str, owner: Contact | None) -> list[Button]:
    """The pin, and before it the contact's star; a stranger has no star."""
    pinned = any(c.pinned for c in s.messages.conversations if c.peer == peer)
    marks = [
        Button(
            icon='pin',
            tooltip=t('Unpin') if pinned else t('Pin'),
            variant='ghost',
            size='sm',
            on_click=MessagesState.toggle_pin,
            value=peer,
            key='talk-pin',
            cls='starred' if pinned else '',
        )
    ]
    if owner is not None:
        marks.insert(
            0,
            Button(
                icon='star',
                tooltip=t('Remove from favorites') if owner.favorite else t('Favorite'),
                variant='ghost',
                size='sm',
                on_click=ContactsState.toggle_favorite,
                value=owner.id,
                key='talk-favorite',
                cls='starred' if owner.favorite else '',
            ),
        )
    return marks


# ---------------------------------------------------------------- info panel


def talk_info(s: Sonare, peer: str):
    """The side panel of the open conversation: who the peer is, the calls, what can be done."""
    m = s.messages
    owner = store.contact_of_peer(peer, s.contacts.items)
    name = owner.name if owner else party(peer)
    action = (
        Button(
            t('View contact'),
            icon='user',
            variant='outline',
            on_click=bridge.show_contact,
            value=owner.id,
            key='info-contact',
        )
        if owner
        else Button(
            t('Save contact'),
            icon='user-plus',
            variant='outline',
            on_click=bridge.save_stranger,
            value=peer,
            key='info-save',
        )
    )
    with side_sheet(
        t('Conversation info'),
        open=m.info_open,
        on_change=MessagesState.hide_info,
        size='sm',
        key='talk-info-view',
    ):
        yield Row(
            Avatar(name=name, size='lg'),
            Column(
                Text(name, weight='semibold', size='lg', truncate=True, mono=not owner),
                Text(
                    t('Not in contacts') if owner is None else peer,
                    size='sm',
                    muted=True,
                    truncate=True,
                ),
                gap=0,
            ),
            gap=3,
            align='center',
            key='info-head',
        )
        yield from info_numbers(owner) if owner else ()
        yield from info_props(owner)
        yield from info_calls(s, peer, owner)
        yield Row(
            Button(
                t('Call', ctx='verb'),
                icon='phone',
                on_click=ContactsState.call,
                value=peer,
                key='info-call',
            ),
            action,
            gap=2,
        )


def info_numbers(c: Contact):
    with Column(gap=1):
        for i, number in enumerate(c.numbers):
            yield Row(
                Text(c.label(i), size='xs', muted=True, width='6rem'),
                Text(number, mono=True, truncate=True),
                gap=2,
                align='center',
                key=f'info-number-{i}',
            )


def info_props(c: Contact | None):
    """Company, e-mail, tags and notes of the contact; each only when filled."""
    values = (c.company, c.email, ', '.join(c.tags), c.notes) if c else ('', '', '', '')
    for title, value in zip((t('Company'), 'E-mail', t('Tags'), t('Notes')), values, strict=True):
        if value:
            yield Column(
                Text(title, size='xs', muted=True), Text(value), gap=0, key=f'info-{title}'
            )


def info_calls(s: Sonare, peer: str, owner: Contact | None):
    """The last calls with the peer, on the rows of the contact's Calls tab."""
    # the stand-in has only the numbers `calls_with` reads; `calls` gives a heading, then the rows
    rows = list(detail.calls(s, owner or Contact(id=0, name=peer, numbers=(peer,))))
    yield Text(t('Recent calls'), size='sm', muted=True)
    if len(rows) == 1:  # only the Empty
        yield Text(t('No calls with this peer yet.'), size='sm', muted=True)
    yield from rows[1 : INFO_CALLS + 1]
