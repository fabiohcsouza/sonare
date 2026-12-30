"""The script templates. Each becomes an editable, disabled copy."""

from __future__ import annotations

from dataclasses import dataclass

from sonare.automation.catalog import new_step as sd
from sonare.automation.model import Ask, Script, Step
from sonare.i18n import t


@dataclass(frozen=True)
class Template:
    id: str
    label: str
    help: str
    icon: str
    steps: tuple[Step, ...]
    inputs: tuple[Ask, ...] = ()


NUMBERS = Ask('numbers', t('Numbers'), many=True)
NUMBER = Ask('destination', t('Number'))


def _call(*middle: Step, value: str = '${numbers}') -> tuple[Step, ...]:
    return (sd('trigger'), sd('number', value=value), sd('dial'), *middle, sd('hangup'))


TEMPLATES = (
    Template('blank', t('Blank'), t('Start from scratch.'), 'plus', (sd('trigger'),)),
    Template('call', t('Call', ctx='verb'), t('Calls each number, one at a time.'),
             'phone-outgoing', _call(sd('wait', seconds='5')), (NUMBERS,)),
    Template('repeat', t('Repeat call'), t('Calls the same number several times.'),
             'repeat', (
        sd('trigger'), sd('number', value='${destination}'), sd('repeat', times='${times}'),
        sd('dial'), sd('wait', seconds='5'), sd('hangup'), sd('end'),
    ), (NUMBER, Ask('times', t('Times'), 'count', '5'))),
    Template('load', t('Load'), t('Many calls at once to one number.'), 'gauge', (
        sd('trigger'), sd('number', value='${destination}'),
        sd('repeat', times='${calls}', parallel='${simultaneous}', cps='2'),
        sd('dial'), sd('wait', seconds='10'), sd('quality'), sd('hangup'), sd('end'),
    ), (NUMBER, Ask('calls', t('Calls'), 'count', '10'),
        Ask('simultaneous', t('Simultaneous'), 'count', '5'))),
    Template('accounts', t('Call from several accounts'), t('Each account calls each number.'),
             'users', (
        sd('trigger'), sd('for_each', value='${accounts}', var='account', dial=''),
        sd('for_each', value='${numbers}', var='number'), sd('dial', account='${account}'),
        sd('wait', seconds='5'), sd('hangup'), sd('end'), sd('end'),
    ), (Ask('accounts', t('Accounts'), 'accounts'), NUMBERS)),
    Template('check_ivr', t('Validate IVR'), t('Calls, listens to the menu and presses an option.'),
             'headphones',
             _call(sd('expect_audio'), sd('send_dtmf', digits='${option}'),
                   sd('expect_audio', min_ms='400'), value='${destination}'),
             (NUMBER, Ask('option', t('Option'), 'text', '1'))),
    Template(
        'check_rtp', t('Validate RTP'),
        t('Calls each number, checks the audio and fails below the MOS or above the loss.'),
        'activity',
        _call(sd('wait', seconds='15'), sd('quality', min_mos='${mos}', max_loss='${loss}')),
        (NUMBERS, Ask('mos', t('Minimum MOS'), 'text', '3.8', required=False),
         Ask('loss', t('Max loss (%)'), 'text', '2', required=False)),
    ),
    Template(
        'check_amd', t('Validate AMD'),
        t('Calls each number, waits for the answer and checks who answered.'),
        'bot',
        _call(
            sd('wait', seconds='8'), sd('amd', expect='${who}', timeout='10'),
            value='${destination}',
        ),
        (NUMBER, Ask('who', t('Expected'), 'text', 'human', required=False)),
    ),
    Template(
        'measure', t('Measure numbers'),
        t(
            'Calls each number X times, stays on the line and shows the metrics and '
            'charts in the run Summary.'
        ),
        'chart-column', (
            sd('trigger'), sd('for_each', value='${numbers}', var='number', keep_going='1'),
            sd('repeat', times='${times}', keep_going='1'), sd('dial'),
            sd('wait', seconds='${seconds}'), sd('quality'), sd('hangup'), sd('end'),
            sd('end'),
        ), (NUMBERS, Ask('times', t('Times per number'), 'count', '5'),
            Ask('seconds', t('Seconds on the line'), 'count', '15')),
    ),
    # runs on its own: the number stays in the step (inputs only apply when run from the button)
    Template('monitor', t('Monitor'), t('Calls every 15 min and warns if it fails.'), 'radar', (
        sd('trigger', mode='interval', every='15'), sd('number', value=''), sd('dial'),
        sd('wait', seconds='5'), sd('quality'), sd('hangup'),
    )),
    Template('ivr', t('Simulate IVR'), t('Answers and plays an options menu.'), 'workflow', (
        sd('trigger', mode='incoming'), sd('answer'),
        sd('menu', 'start', options='1:sales, 2:support, 9:start'),
        sd('send_dtmf', 'sales', digits='1'), sd('wait', seconds='2'), sd('goto', target='end'),
        sd('send_dtmf', 'support', digits='2'), sd('wait', seconds='2'), sd('hangup', 'end'),
    )),
)  # fmt: skip


def build(template_id: str, name: str = '') -> Script:
    """A fresh copy of the template (steps with new ids), disabled and unpinned."""
    tpl = next(item for item in TEMPLATES if item.id == template_id)
    steps = tuple(Step(s.kind, s.params, s.label) for s in tpl.steps)
    blank = tpl.id == 'blank'
    title = name.strip()[:80] or (t('New script') if blank else tpl.label)
    return Script(title, steps, description='' if blank else tpl.help, inputs=tpl.inputs)
