"""What the demo records on each page, besides the page itself: one function per page, and the
phone, which floats over all of them."""

from typing import TYPE_CHECKING

from sonare.runtime import rt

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
        r.opens('history', key)
        for row in r.keys(r'sip-\d+')[:2]:
            r.ui.send(row, 'h1')
            r.shot(f'{key}-{row}', (row, 'h1', None))
        for tabs in ('sip-view', 'trace-tab'):
            if r.keys(tabs):
                r.tabs(tabs, key)
    r.leads['close-call', 'click', 'null'] = 'history'


def contacts(r: Recorder) -> None:
    each(r, 'contacts', r'contact-\d+')


def messages(r: Recorder) -> None:
    each(r, 'messages', r'talk-.*@.*')


def accounts(r: Recorder) -> None:
    each(r, 'accounts', r'account-a\d')
    r.leads['f-close', 'click', 'null'] = 'accounts'  # as it was, with no account open


def each(r: Recorder, page: str, pattern: str) -> None:
    """One screen per item of the list of `page`; the menu opens the page on the first."""
    keys = r.keys(pattern)
    for key in keys:
        r.click(key)
    r.opens(page, keys[0])


def automation(r: Recorder) -> None:
    keys = r.keys(r'scr-[0-9a-f]{8,}')
    for key in keys:
        r.click(key)
    r.opens('automation', keys[0])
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
    r.opens('tools', 'tool-net-done')


def logs(r: Recorder) -> None:
    for line in range(len(rt().journal.logs)):
        r.ui.send('log-list', 'pick', line)
        r.shot(f'log-{line}', ('log-list', 'pick', line))


def settings(r: Recorder) -> None:
    for key in r.keys(r'section-.*'):
        r.click(key)


def phone(r: Recorder) -> None:
    """The phone, recorded once and drawn over whatever screen is open. Its keypad digits are
    typed by the player: the recorded number field comes empty."""
    r.ui.click('fab')
    r.phone_shot('open')
    r.phone_change('dialer-tab', 'contacts', 'contacts')
    r.phone_change('dialer-tab', 'keys', 'open')
    r.phone_click('dialer-dock', 'dock')
    r.phone_change('dialer-tab', 'contacts', 'dock-contacts')
    r.phone_change('dialer-tab', 'keys', 'dock')
    r.phone_click('dialer-dock', 'open')  # undocked again
    r.phone_click('dialer-close', None)  # the app is left with the phone closed
    # the ways out of the other states, known from the handlers
    for state in ('open', 'contacts', 'dock', 'dock-contacts'):
        r.phone_lead(state, 'dialer-close', 'click', None, None)
    r.phone_lead('open', 'fab', 'click', None, None)  # the round button closes it too
    r.phone_lead('contacts', 'fab', 'click', None, None)
    r.phone_lead('contacts', 'dialer-dock', 'click', None, 'dock-contacts')
    r.phone_lead('dock-contacts', 'dialer-dock', 'click', None, 'contacts')
