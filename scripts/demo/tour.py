"""What the demo records on each page, besides the page itself: one function per page."""

from typing import TYPE_CHECKING

from sonare.runtime import rt
from sonare.state import Sonare

if TYPE_CHECKING:
    from record import Recorder


def home(r: Recorder) -> None:
    calls = r.keys(r'recent-\d+')
    for period in ('today', '30d', 'all', '7d'):
        r.change('period', period, f'home-{period}')
    r.change('accounts-tab', 'accounts', 'home-accounts')
    r.change('accounts-tab', 'keepalive', 'home')  # Home opens on the keep alive
    for key in calls:  # the same screen History gives the call
        r.leads[key, 'click', 'null'] = f'record-{key.removeprefix("recent-")}'


def history(r: Recorder) -> None:
    calls = r.keys(r'record-\d+')
    newest = max(calls, key=lambda k: int(k.removeprefix('record-')))  # with SIP and audio
    recent = [f'record-{k.removeprefix("recent-")}' for k, _e, _d in r.leads if 'recent-' in k]
    r.tabs('history-filter', 'history')
    for key in dict.fromkeys([*calls, *recent]):
        if key not in calls:
            continue
        r.click(key)
        if key != newest:
            continue
        for row in r.keys(r'sip-\d+')[:2]:
            r.ui.send(row, 'h1')
            r.shot(f'{key}-{row}', (row, 'h1', None))
        for tabs in ('sip-view', 'trace-tab'):
            if r.keys(tabs):
                r.tabs(tabs, key)
    r.leads['close-call', 'click', 'null'] = 'history'


def contacts(r: Recorder) -> None:
    for key in r.keys(r'contact-\d+'):
        r.click(key)


def messages(r: Recorder) -> None:
    for key in r.keys(r'talk-.*@.*'):
        r.click(key)


def accounts(r: Recorder) -> None:
    for key in r.keys(r'edit-.*'):
        r.click(key)
        r.run(Sonare.cancel_form)  # the form takes the list's place


def automation(r: Recorder) -> None:
    for key in r.keys(r'scr-open-.*'):
        r.ui.send(key, 'h1')
        r.shot(key, (key, 'h1', None))
        r.ui.click('scr-back')
    r.leads['scr-back', 'click', 'null'] = 'automation'


def tools(r: Recorder) -> None:
    r.ui.type('options-target', 'sip:2001@sip.example.com')
    r.shot('tools')
    for key in r.keys(r'tool-.*'):
        r.click(key)
        if key == 'tool-net':
            r.ui.type('net-host', 'sip.example.com')
            r.ui.type('stun-server', 'stun.example.com:3478')
            r.click('net-check', 'tool-net-done')
            r.leads['tool-net', 'click', 'null'] = 'tool-net-done'


def logs(r: Recorder) -> None:
    for line in range(len(rt().journal.logs)):
        r.ui.send('log-list', 'pick', line)
        r.shot(f'log-{line}', ('log-list', 'pick', line))


def settings(r: Recorder) -> None:
    for key in r.keys(r'section-.*'):
        r.click(key)
