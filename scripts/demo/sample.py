"""What the demo shows besides the screenshots' data: keep alive, contacts, messages, logs and the
answers of the network tests. Every host and address is an example one."""

import json
import random
import time
from dataclasses import replace
from typing import TYPE_CHECKING
from unittest.mock import patch

from sonare.contacts import store as contacts
from sonare.telephony.models import LogSeen, MessageReceived, PresenceChanged, RequestResult
from sonare.tools import net
from sonare.tools.alg import AlgReport
from sonare.tools.mtu import MtuReport

if TYPE_CHECKING:
    from sonare.storage import Store

SERVER, MINE, PUBLIC = '198.51.100.20', '192.168.1.10', '203.0.113.40'
PINGS = 30
HISTORY_PANE = 28  # % of the split: the open call gets the room
DOWN = 'a4'  # the account whose server stopped answering
PEOPLE = (  # name, extension, line state
    ('NOC desk', '3001', 'busy'),
    ('Field tech', '3002', 'available'),
    ('Front desk', '3003', 'available'),
    ('Escalations', '3004', 'offline'),
    ('Dispatch', '3005', 'available'),
    ('Echo test', '600', 'available'),
)
PEER = 'sip:3002@sip.example.com'
TALK = (  # minutes ago, received, text
    (42, True, 'The desk phone on 2003 drops calls after a few seconds.'),
    (38, False, 'Ticket 4471 is open. Can you check the router on site?'),
    (21, True, 'On site now. The router had SIP ALG on, I turned it off.'),
    (18, False, 'Thanks. Does it stay registered now?'),
    (9, True, 'Yes, 20 minutes on a test call without a drop.'),
)
LOGS = (  # level, source, text
    ('info', 'engine', 'PJSIP started, codecs: PCMA, PCMU, opus, G722'),
    ('info', 'register', 'Support line: registered at sip.example.com'),
    ('info', 'call', 'Calling sip:+15550100@pbx.example.com'),
    ('warning', 'rtp', 'No audio received for 5 s'),
    ('error', 'call', 'sip:999@sip.example.com: 404 Not Found'),
    ('info', 'call', 'Call ended after 3 min 6 s, MOS 4.38'),
)


def seed(store: Store, accounts) -> None:
    """Before the app opens: monitored accounts and contacts."""
    for account in accounts:
        store.save_account(replace(account, monitor=True))
    store.set('pane_sizes', json.dumps({'history': [HISTORY_PANE, 100 - HISTORY_PANE]}))
    contacts.create(store.db)
    for name, number, _state in PEOPLE:
        person = contacts.Contact(0, name, (number,), favorite=True, account='a1', blf=True)
        contacts.save_contact(store.db, person)
    peer = contacts.number_key(PEER)
    for minutes, received, text in TALK:
        if not received:  # what we wrote; what they wrote arrives from the engine
            sent = contacts.Message(0, peer, 'a1', True, text, time.time() - minutes * 60, 'sent')
            contacts.add_message(store.db, sent)


def events(accounts):
    """What the engine would report: line states, keep alive answers, messages and log lines."""
    rnd = random.Random(7)  # noqa: S311  the same demo every time
    for _name, number, state in PEOPLE:
        yield PresenceChanged('a1', f'sip:{number}@sip.example.com', state, '')
    for n in range(PINGS):
        for account in accounts:
            up = account.id != DOWN or n < PINGS - 6
            ms = rnd.gauss(34, 6) if up else None
            answer = (200, 'OK') if up else (None, '')
            target = f'sip:{account.server}'
            yield RequestResult(f'monitor:{account.id}', 'OPTIONS', target, *answer, ms)
    for minutes, received, text in TALK:
        if received:
            yield MessageReceived('a1', PEER, text, time.time() - minutes * 60)
    for level, source, text in LOGS:
        yield LogSeen(level, source, text)


def network() -> None:
    """The network tests answer at once, with nothing sent."""
    import sonare.tools.state as tools

    srv = net.SrvAnswer('_sip._udp.sip.example.com', (net.Srv(10, 60, 5060, 'sbc.example.org'),))
    fakes = (
        (net, 'check', lambda host, port: net.Report(
            host, port, (SERVER,), '', (srv,), '', 23.4, '',
        )),
        (net, 'tls_check', lambda host, port: net.TlsReport(
            host, port, '', 'TLSv1.3', 'TLS_AES_256_GCM_SHA384', host, 'Example CA',
            '2027-03-01', 63, (host,),
        )),
        (net, 'stun', lambda server: net.NatReport(server, f'{MINE}:5070', f'{PUBLIC}:40112')),
        (tools, 'sip_alg', lambda host, port: AlgReport(host, f'{MINE}:5070', 'SIP/2.0 200 OK')),
        (tools, 'path_mtu', lambda host, port: MtuReport(host, 1500, 1472, True)),
    )  # fmt: skip
    for module, name, fake in fakes:
        patch.object(module, name, fake).start()  # for as long as the recorder runs
