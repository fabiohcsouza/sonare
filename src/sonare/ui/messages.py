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

from sonare.contacts import bridge, store
from sonare.contacts.chat import chat
from sonare.contacts.messages import MessagesState
from sonare.contacts.state import ContactsState
from sonare.desk.panes import (
    list_head,
    list_top,
    page_top,
    panes,
    rail_tip,
)
from sonare.fmt import party, short_when
from sonare.i18n import t
from sonare.literal import Item
from sonare.state import Sonare  # noqa: TC001 (Ardor reads the handler annotation)

if TYPE_CHECKING:
    from sonare.contacts.store import Contact, Conversation

PREVIEW = (
    400  # characters of the last message in the list; the rest is the ellipsis and Ardor's hover
)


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
    preview = (t('You: ') if talk.outgoing else '') + ' '.join(talk.last.split())[:PREVIEW]
    marks = [Text(short_when(talk.at), size='xs', muted=True)]
    if talk.unread:
        marks.insert(0, Badge(str(talk.unread), key=f'unread-{talk.peer}'))
    if owner and owner.favorite:
        marks.append(Icon('star', size=14, tooltip=t('Favorite', ctx='adj')))
    if talk.pinned:
        marks.append(Icon('pin', size=14, tooltip=t('Pinned')))
    return Item(
        ItemMedia(Avatar(name=name or party(talk.peer))),
        ItemContent(
            Text(
                name or party(talk.peer),
                weight='semibold' if talk.unread else 'medium',
                truncate=True,
                mono=not name,
            ),
            Text(preview, size='xs', muted=True, truncate=True),
        ),
        ItemActions(*marks),
        size='sm',
        variant='muted' if s.messages.viewing and talk.peer == s.messages.current else 'default',
        on_click=open_chat,
        value=talk.peer,
        key=f'talk-{talk.peer}',
        **rail_tip(s, 'messages', name or party(talk.peer)),
    )


# ---------------------------------------------------------------- conversation


def conversation(s: Sonare, peer: str):
    owner = store.contact_of_peer(peer, s.contacts.items)
    yield head(s, peer, owner)
    yield from chat(s, owner, owner.name if owner else '')


def head(s: Sonare, peer: str, owner: Contact | None):
    name = owner.name if owner else party(peer)
    sub = peer if owner else t('Not in contacts')
    if owner is not None:
        other = Button(
            icon='user',
            tooltip=t('View contact'),
            variant='outline',
            size='sm',
            on_click=bridge.show_contact,
            value=owner.id,
            key='open-contact',
        )
    else:
        other = Button(
            icon='user-plus',
            tooltip=t('Save contact'),
            variant='outline',
            size='sm',
            on_click=bridge.save_stranger,
            value=peer,
            key='save-stranger',
        )
    menu = [
        MenuItem(
            t('Delete conversation'),
            bridge.ask_delete_chat,
            value=peer,
            icon='trash-2',
            destructive=True,
        )
    ]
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
    if owner is not None:  # the star is the contact's own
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
        *marks,
        Button(
            icon='phone',
            tooltip=t('Call', ctx='verb'),
            size='sm',
            on_click=ContactsState.call,
            value=peer,
            key='talk-call',
        ),
        other,
        DropdownMenu(
            trigger_icon='ellipsis',
            items=menu,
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
