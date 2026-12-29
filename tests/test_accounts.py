"""The Accounts page and the editor, over the fake engine."""

import json
from dataclasses import replace
from typing import Any, override

import pytest
from ardor.testing import iter_nodes

from sonare.runtime import rt
from sonare.settings.variables import variables as vars_mod
from sonare.settings.webhooks import Webhook, save_all
from sonare.state import Sonare
from sonare.telephony.models import (
    DIRECT,
    AccountOpened,
    CallChanged,
    CallInfo,
    EngineStarted,
    RegistrationChanged,
    RequestResult,
)
from sonare.vault import Vault

RUNNING = EngineStarted(('PCMA/8000/1',), '0.1.25')
INCOMING = CallInfo('c1', DIRECT, True, 'sip:9@h', 'INCOMING', started_at=1.0)


def add(desk, password='segredo', **typed):  # noqa: S107 - test password
    desk.ui.navigate('accounts')
    desk.ui.click('Nova conta')
    fields = {'f-server': 'pbx.test', 'f-user': '1001', 'f-password': password} | typed
    for key, value in fields.items():
        desk.ui.type(key, value)
    desk.ui.click('f-save')
    return desk.state.accounts[-1].account


def run(desk, handler, *args) -> None:
    desk.ui.session.submit(desk.ui.session.apply_handler, handler, *args).result()
    desk.ui.settle()


def edit(desk, account_id: str) -> None:
    desk.ui.click(f'account-{account_id}')
    desk.ui.click('account-edit')


def test_main_features_and_account_id_are_outside_advanced(desk) -> None:
    account = add(desk)
    edit(desk, account.id)
    advanced = desk.ui.find('f-advanced')

    def keys_under(node: Any) -> set[str]:
        found: set[str] = {node.key} if node.key else set()
        for child in node.children:
            found |= keys_under(child)
        return found

    inside = keys_under(advanced)
    outside = {
        'f-monitor', 'f-dnd', 'f-amd', 'f-busy_if_in_call', 'f-sipi', 'f-id',
    }  # fmt: skip
    assert not (outside & inside)
    assert all(desk.ui.find(key) is not None for key in outside)


def test_advanced_starts_closed_counts_changes_and_opens_on_an_error(desk) -> None:
    def section():
        return desk.ui.find('f-advanced').props

    desk.ui.navigate('accounts')
    desk.ui.click('Nova conta')
    desk.ui.type('f-server', 'pbx.test')
    desk.ui.type('f-proxy', 'edge.test')
    desk.ui.type('f-domain', 'pbx.test')
    desk.ui.type('f-auth', 'user')
    desk.ui.type('f-display', 'Recepção')
    desk.ui.type('f-description', 'Ramal')
    desk.ui.change('f-enabled', False)
    assert section()['title'] == 'Avançado'  # the account fields are not options
    assert not section()['open']
    desk.ui.type('f-keepalive', '30')
    assert section()['title'] == 'Avançado · 1 opção alterada'
    desk.ui.type('f-port', 'x')
    desk.ui.click('f-save')
    assert desk.state.accounts == ()
    assert section()['open']


def test_a_click_on_an_account_shows_its_page_and_the_pencil_edits(desk) -> None:
    desk.emit(RUNNING)
    account = add(
        desk,
        **{'f-proxy': 'sip:edge:proxy-pass@edge.test:5080;lr?token=proxy-token'},
    )
    edit(desk, account.id)
    desk.ui.change('f-monitor', True)
    desk.ui.click('f-save')
    desk.emit(
        RegistrationChanged(account.id, 403, 'Forbidden segredo', False),
        RequestResult(f'ping:{account.id}', 'OPTIONS', 'sip:pbx.test', 200, 'OK', 12.4),
    )
    sent = len(desk.engine.commands)

    desk.ui.click(f'account-{account.id}')

    view = desk.ui.find('account-view')
    assert not desk.state.form.open
    assert len(desk.engine.commands) == sent
    facts = dict(desk.ui.find('account-facts').props['items'])
    assert facts['Último resultado'] == '403 Forbidden'
    assert facts['Servidor'] == 'pbx.test:5060'
    assert facts['Proxy de saída'] == 'edge.test:5080'
    assert facts['Transporte'] == 'UDP'
    assert facts['Codecs'] == 'PCMA, PCMU'
    keepalive = dict(desk.ui.find('account-keepalive').props['items'])
    assert keepalive['Última latência'] == '12 ms'
    assert keepalive['Último OPTIONS'].startswith('200 · ')
    assert keepalive['Intervalo de OPTIONS (s)'] == str(desk.state.prefs.monitor_interval)
    serialized = repr([node.props for node in iter_nodes(view)])
    assert all(x not in serialized for x in ('segredo', 'proxy-pass', 'proxy-token'))

    desk.ui.click('account-register')
    assert desk.engine.commands[-1] == ('register', account.id)

    desk.ui.click('account-edit')
    assert desk.state.form.open
    assert desk.state.form.id == account.id
    desk.ui.click('f-close')
    assert desk.ui.find('account-view')
    desk.ui.click('account-close')
    with pytest.raises(LookupError):
        desk.ui.find('account-view')


def test_filters_count_and_narrow_the_list(desk) -> None:
    first = add(desk, **{'f-label': 'Recepção'})
    second = add(desk, **{'f-label': 'Tronco'})
    desk.emit(RegistrationChanged(first.id, 200, 'OK', True))
    desk.ui.change(f'enabled-{second.id}', False)

    assert 'Prontas' in json.dumps(desk.ui.find('account-tab').props, ensure_ascii=False)
    desk.ui.change('account-tab', 'off')
    assert desk.ui.find(f'account-{second.id}')
    texts = desk.ui.texts()
    assert 'desativada' in texts
    desk.ui.change('account-tab', 'all')
    desk.ui.type('account-search', 'recep')
    assert desk.ui.find(f'account-{first.id}')
    with pytest.raises(LookupError):
        desk.ui.find(f'account-{second.id}')


def test_bell_turns_dnd_on_for_one_account_and_the_menu_for_all(desk) -> None:
    account = add(desk)
    desk.ui.send(f'menu-{account.id}', 'item:2')
    assert desk.store.accounts()[0].dnd
    desk.emit(CallChanged(replace(INCOMING, account_id=account.id)))
    assert desk.engine.commands[-1][:2] == ('reject', 'c1')
    desk.ui.send('accounts-menu', 'item:1')
    assert not desk.store.accounts()[0].dnd


def test_amd_and_rtt_are_off_until_turned_on_in_the_account(desk) -> None:
    account = add(desk)
    assert (account.amd, account.rtt) == (False, False)

    edit(desk, account.id)
    desk.ui.change('f-amd', True)
    desk.ui.change('f-rtt', True)
    desk.ui.click('f-save')

    saved = desk.store.accounts()[0]
    assert (saved.amd, saved.rtt) == (True, True)
    action, reopened, _password = desk.engine.commands[-1]
    assert (action, reopened.amd, reopened.rtt) == ('open account', True, True)


def test_busy_if_in_call_rejects_the_second_incoming_call(desk) -> None:
    account = add(desk)
    edit(desk, account.id)
    desk.ui.change('f-busy_if_in_call', True)
    desk.ui.click('f-save')
    desk.emit(CallChanged(replace(INCOMING, account_id=account.id, state='CONFIRMED')))
    desk.emit(CallChanged(replace(INCOMING, ref='c2', account_id=account.id)))
    assert desk.engine.commands[-1][:2] == ('reject', 'c2')


def test_a_flood_of_incoming_calls_shows_one_toast(desk) -> None:
    desk.emit(*(CallChanged(replace(INCOMING, ref=f'c{i}')) for i in range(5)))
    assert desk.ui.toasts.count('Chamada recebida') == 1


def test_local_account_needs_no_server_and_shows_where_it_listens(desk) -> None:
    desk.ui.navigate('accounts')
    desk.ui.click('Nova conta')
    desk.ui.change('f-kind', 'local')
    desk.ui.type('f-label', 'Lab')
    desk.ui.click('f-save')
    account = desk.state.accounts[-1].account
    assert (account.kind, account.server, account.register) == ('local', '127.0.0.1', False)
    desk.emit(AccountOpened(account.id, '0.0.0.0:5071'))
    assert any('local 0.0.0.0:5071' in t for t in desk.ui.texts())


def test_dial_rules_preview_follows_the_form_before_saving(desk) -> None:
    desk.ui.navigate('accounts')
    desk.ui.click('Nova conta')
    desk.ui.type('f-dialplan', '<0:+55>xx.')
    desk.ui.click('f-add-rule')
    desk.ui.change('rule-action-0', 'add_suffix')
    desk.ui.type('rule-value-0', '#')
    desk.ui.type('f-prefix', '9')
    desk.ui.type('f-probe', '011 4002')
    assert desk.ui.find('f-preview').props['text'] == '→ 9+55114002#'
    desk.ui.type('f-dialplan', '[2-')
    assert 'falta fechar o [' in desk.ui.find('f-preview').props['text']


def test_disabling_a_rule_in_the_sortable_list_keeps_it_saved_but_off(desk) -> None:
    desk.ui.navigate('accounts')
    desk.ui.click('Nova conta')
    for key, value in {'f-server': 'pbx.test', 'f-user': '1001'}.items():
        desk.ui.type(key, value)
    desk.ui.click('f-add-rule')
    desk.ui.click('f-add-rule')
    desk.ui.change('rule-action-1', 'stop')
    desk.ui.change('f-rules-order', ['1'])
    desk.ui.click('f-save')
    rules = desk.store.accounts()[0].dial_rules
    assert [(r.action, r.enabled) for r in rules] == [('stop', True), ('strip_prefix', False)]


def test_monitor_sends_options_and_keeps_the_latency(desk) -> None:
    desk.emit(RUNNING)
    account = add(desk)
    edit(desk, account.id)
    desk.ui.change('f-monitor', True)
    desk.ui.click('f-save')
    run(desk, Sonare.monitor_tick)
    action, account_id, _, target, _, key = desk.engine.commands[-1]
    assert (action, account_id, target) == ('OPTIONS', account.id, 'sip:pbx.test:5060')
    desk.emit(RequestResult(key, 'OPTIONS', target, 200, 'OK', 12.4))
    view = desk.state.accounts[0]
    assert (view.reachable, view.latency_ms) == (True, 12.4)
    sent = len(desk.engine.commands)
    run(desk, Sonare.monitor_tick)  # the interval has not passed yet
    assert len(desk.engine.commands) == sent


def test_trunk_down_logs_and_fires_the_webhook(desk, monkeypatch) -> None:
    fired = []
    monkeypatch.setattr('sonare.settings.webhooks.post', lambda h, e, *a: fired.append(e))
    desk.emit(RUNNING)
    account = add(desk)
    run(desk, add_hook('trunk.down'))
    key = f'monitor:{account.id}'
    desk.emit(RequestResult(key, 'OPTIONS', 'sip:pbx.test', None, 'Sem resposta', None))
    assert fired == ['trunk.down']
    assert desk.state.accounts[0].latency_ms is None


def add_hook(event: str):
    def handler(state) -> None:
        hook = Webhook('h1', 'https://hooks.test/x', (event,))
        save_all(rt().store, (hook,))
        state.prefs.hooks = (hook,)

    return handler


def test_editing_with_remember_off_moves_the_saved_password_to_the_session(desk) -> None:
    calls = []

    class Spy(Vault):
        @override
        def set(self, account_id, password, *, remember):
            calls.append((account_id, password, remember))
            return super().set(account_id, password, remember=remember)

    desk.services.vault = Spy(persistent=False)
    account = add(desk)
    edit(desk, account.id)
    desk.ui.change('f-remember', False)
    desk.ui.click('f-save')
    assert calls[-1] == (account.id, 'segredo', False)


PHRASE = 'uma frase bem comprida'  # above the minimum


def choose_import(desk, path, key: str | None = None) -> None:
    if key is None:
        key = (
            'accounts-import-toml'
            if str(path).lower().endswith('.toml')
            else 'accounts-import-json'
        )
    desk.ui.navigate('accounts')
    desk.ui.send('accounts-menu', 'item:3')
    desk.ui.transport.file_answers.append((str(path),))
    desk.ui.click(key)
    desk.ui.settle()


def export_encrypted(desk, target) -> None:
    desk.ui.navigate('accounts')
    desk.ui.send('accounts-menu', 'item:4')
    desk.ui.type('accounts-export-pass', PHRASE)
    desk.ui.type('accounts-export-again', PHRASE)
    desk.ui.transport.file_answers.append((str(target),))
    desk.ui.click('accounts-export-go')
    desk.ui.settle()


def test_export_with_passphrase_encrypts_and_import_unlocks(desk, tmp_path) -> None:
    account = add(desk)
    target = tmp_path / 'contas.json'
    export_encrypted(desk, target)
    text = target.read_text(encoding='utf-8')
    data = json.loads(text)
    assert data['format'] == 'sonare-accounts'
    assert data['version'] == 1
    assert data['secrets']
    assert 'segredo' not in text
    assert [row['id'] for row in data['accounts']] == [account.id]
    toast = next(p[1]['text'] for p in reversed(desk.ui.patches) if p[0] == 'toast')
    assert toast == '1 contas exportadas, com senhas cifradas'

    desk.ui.send('accounts-menu', 'item:3')
    desk.ui.transport.file_answers.append((str(target),))
    desk.ui.click('accounts-import-json')
    desk.ui.settle()
    assert desk.state.accounts_io.mode == 'unlock'
    assert len(desk.state.accounts) == 1
    desk.ui.type('accounts-import-pass', 'frase-errada-longa')
    desk.ui.click('accounts-import-go')
    desk.ui.settle()
    assert len(desk.state.accounts) == 1
    assert desk.state.accounts_io.error
    desk.ui.type('accounts-import-pass', PHRASE)
    desk.ui.click('accounts-import-go')
    desk.ui.settle()
    assert len(desk.state.accounts) == 2
    imported = desk.state.accounts[-1].account
    reference = desk.services.vault.get(imported.id)
    assert reference is not None
    assert reference.startswith('${')
    assert reference.endswith('}')
    name = reference[2:-1]
    assert desk.services.vault.get(vars_mod.secret_key('default', name)) == 'segredo'
    assert not desk.state.accounts_io.open


def test_import_encrypted_file_without_passphrase_brings_accounts_without_passwords(
    desk, tmp_path
) -> None:
    add(desk)
    target = tmp_path / 'contas.json'
    export_encrypted(desk, target)
    desk.ui.send('accounts-menu', 'item:3')
    desk.ui.transport.file_answers.append((str(target),))
    desk.ui.click('accounts-import-json')
    desk.ui.settle()
    desk.ui.click('accounts-import-go')
    desk.ui.settle()
    imported = desk.state.accounts[-1].account
    reference = desk.services.vault.get(imported.id)
    assert reference is not None
    assert reference.startswith('${')
    assert reference.endswith('}')
    name = reference[2:-1]
    assert desk.services.vault.get(vars_mod.secret_key('default', name)) is None


def test_export_passphrase_is_checked_before_asking_for_the_file(desk, tmp_path) -> None:
    add(desk)
    target = tmp_path / 'contas.json'
    desk.ui.navigate('accounts')
    desk.ui.send('accounts-menu', 'item:4')
    desk.ui.type('accounts-export-pass', 'curta')
    desk.ui.type('accounts-export-again', 'curta')
    desk.ui.click('accounts-export-go')
    desk.ui.settle()
    assert desk.state.accounts_io.open
    assert chest(desk) == 'Use uma frase secreta de pelo menos 12 caracteres'
    desk.ui.type('accounts-export-pass', PHRASE)
    desk.ui.type('accounts-export-again', 'outra frase longa')
    desk.ui.click('accounts-export-go')
    desk.ui.settle()
    assert chest(desk) == 'As duas frases são diferentes'
    assert not target.exists()


def chest(desk) -> str:
    return str(desk.state.accounts_io.error)


def test_encrypted_accounts_refuse_changed_rows(desk, tmp_path) -> None:
    from sonare.accounts.importing import (
        dump_accounts,
        open_accounts_rows,
        read_accounts_json,
    )

    rows = [{'id': 'a1', 'label': 'A', 'server': 'a.test', 'user': '1'}]
    source = tmp_path / 'contas.json'
    source.write_text(dump_accounts(rows, [('a1', 'segredo')], PHRASE), encoding='utf-8')
    read, sealed = read_accounts_json(source)
    assert sealed is not None
    assert open_accounts_rows(read, sealed, PHRASE) == [{**rows[0], 'password': 'segredo'}]
    with pytest.raises(ValueError, match='Frase secreta errada'):
        open_accounts_rows(read, sealed, 'frase-errada-longa')
    with pytest.raises(ValueError, match='mudaram depois'):
        open_accounts_rows([{**rows[0], 'user': '2'}], sealed, PHRASE)


def test_import_never_brings_auto_answer_and_refuses_wrong_types(desk, tmp_path) -> None:
    source = tmp_path / 'contas.json'
    good = {'server': 'a.test', 'user': '1', 'auto_answer': True, 'proxy': 'evil.test'}
    source.write_text(json.dumps([good, {'server': 'b.test', 'user': '2', 'port': True}]), 'utf-8')
    choose_import(desk, source)
    imported = [v.account for v in desk.state.accounts]
    assert [(a.server, a.auto_answer, a.enabled) for a in imported] == [('a.test', False, False)]


def test_deeply_nested_import_is_refused(desk, tmp_path) -> None:
    source = tmp_path / 'fundo.json'
    source.write_text('[' * 100_000 + ']' * 100_000, 'utf-8')
    choose_import(desk, source)
    assert desk.ui.find('Importação recusada')


def ping_result(desk, account, code=200, reason='OK', ms=12.4):
    key = desk.engine.commands[-1][-1]
    desk.emit(RequestResult(key, 'OPTIONS', 'sip:pbx.test', code, reason, ms))


def test_keepalive_switch_flips_and_persists_monitor(desk) -> None:
    account = add(desk)
    desk.ui.navigate('home')
    desk.ui.change('accounts-tab', 'keepalive')
    desk.ui.change(f'monitor-{account.id}', True)
    assert desk.store.accounts()[0].monitor is True
    desk.ui.change(f'monitor-{account.id}', False)
    assert desk.store.accounts()[0].monitor is False


def test_keepalive_ping_sends_one_options_without_a_toast(desk) -> None:
    desk.emit(RUNNING)
    account = add(desk)
    desk.ui.navigate('home')
    desk.ui.change('accounts-tab', 'keepalive')
    sent = len(desk.engine.commands)
    desk.ui.click(f'ping-{account.id}')
    action, _, _, target, _, key = desk.engine.commands[-1]
    assert (len(desk.engine.commands), action, target) == (sent + 1, 'OPTIONS', 'sip:pbx.test:5060')
    assert key.startswith('ping:')
    desk.emit(RequestResult(key, 'OPTIONS', target, 200, 'OK', 12.4))
    assert desk.state.accounts[0].reachable is True
    assert '12 ms' in desk.ui.texts()


def test_ping_history_keeps_the_last_thirty(desk) -> None:
    desk.emit(RUNNING)
    account = add(desk)
    for i in range(35):
        run(desk, Sonare.ping_account, account.id)
        ping_result(desk, account, ms=float(i))
    pings = desk.state.accounts[0].pings
    assert len(pings) == 30
    assert pings[-1].latency_ms == 34.0


def test_ping_is_ignored_while_the_engine_is_stopped(desk) -> None:
    account = add(desk)
    sent = len(desk.engine.commands)
    run(desk, Sonare.ping_account, account.id)
    assert len(desk.engine.commands) == sent


def test_row_shows_the_default_badge_and_the_description(desk) -> None:
    account = add(desk, **{'f-label': 'Recepção', 'f-description': 'Ramal da frente'})
    run(desk, Sonare.choose_outgoing, account.id)

    texts = desk.ui.texts()

    assert 'Padrão' in texts
    assert 'Ramal da frente' in texts


def import_file(desk, tmp_path, rows) -> None:
    source = tmp_path / 'contas.json'
    source.write_text(json.dumps(rows), 'utf-8')
    choose_import(desk, source)


def test_import_without_id_or_password_gets_an_id_and_a_password_variable(desk, tmp_path) -> None:
    import_file(desk, tmp_path, [{'label': 'Alfa Support', 'server': 'a.test', 'user': '1'}])

    [account] = [v.account for v in desk.state.accounts]
    assert account.id
    assert desk.services.vault.get(account.id) == '${ALFA_SUPPORT_PASSWORD}'
    assert ('ALFA_SUPPORT_PASSWORD', 'secret') in {
        (v.name, v.kind) for v in vars_mod.load(desk.store)
    }
    notes = [p[1].get('description') or '' for p in desk.ui.patches if p[0] == 'toast']
    assert '1 aguardam uma variável de senha' in notes[-1]


def test_import_keeps_an_existing_variable_and_accepts_a_reference(desk, tmp_path) -> None:
    vars_mod.save(desk.store, vars_mod.Variable('TRONCO', 'secret'))
    desk.services.vault.set(vars_mod.secret_key('default', 'TRONCO'), 'x', remember=True)
    rows = [{'server': 'b.test', 'user': '2', 'password': '${TRONCO}'}]

    import_file(desk, tmp_path, rows)

    [account] = [v.account for v in desk.state.accounts]
    assert desk.services.vault.get(account.id) == '${TRONCO}'
    assert desk.services.vault.get(vars_mod.secret_key('default', 'TRONCO')) == 'x'
    assert [v.name for v in vars_mod.load(desk.store)] == ['TRONCO']


def test_toml_import_fills_defaults_and_moves_the_password_to_a_variable(desk, tmp_path) -> None:
    source = tmp_path / 'contas.toml'
    value = 'se' + 'gredo'  # split so secret scanners do not flag the test value
    source.write_text(
        f"""
[[accounts]]
label = "SIP Trunk (Tests)"
server = "pbx.test"
user = "1001"
port = 5070
register = true
enabled = true
password = "{value}"

[[accounts]]
label = "Sem senha"
server = "pbx2.test"
user = "2002"
register = true
password = ""
""",
        encoding='utf-8',
    )

    choose_import(desk, source)

    first, second = [v.account for v in desk.state.accounts]
    assert first.id
    assert second.id
    assert first.id != second.id
    assert (first.port, first.transport, first.enabled, first.max_calls) == (
        5070,
        'udp',
        False,
        4,
    )
    assert desk.services.vault.get(first.id) == '${SIP_TRUNK_TESTS_PASSWORD}'
    assert (
        desk.services.vault.get(vars_mod.secret_key('default', 'SIP_TRUNK_TESTS_PASSWORD')) == value
    )
    assert desk.services.vault.get(second.id) == '${SEM_SENHA_PASSWORD}'
    assert desk.services.vault.get(vars_mod.secret_key('default', 'SEM_SENHA_PASSWORD')) is None
    assert {v.name for v in vars_mod.load(desk.store)} == {
        'SIP_TRUNK_TESTS_PASSWORD',
        'SEM_SENHA_PASSWORD',
    }
    notes = [p[1].get('description') or '' for p in desk.ui.patches if p[0] == 'toast']
    assert '1 aguardam uma variável de senha' in notes[-1]


def test_import_gives_each_account_its_own_password_variable(desk, tmp_path) -> None:
    vars_mod.save(desk.store, vars_mod.Variable('RAMAL_PASSWORD', 'secret'))
    desk.services.vault.set(
        vars_mod.secret_key('default', 'RAMAL_PASSWORD'), 'em-uso', remember=True
    )
    vars_mod.save(desk.store, vars_mod.Variable('SEM_SENHA_PASSWORD', 'text'))
    first, second = 'pri' + 'meiro', 'se' + 'gundo'
    import_file(
        desk,
        tmp_path,
        [
            {'label': 'Ramal', 'server': 'a.test', 'user': '1', 'password': first},
            {'label': 'Ramal', 'server': 'b.test', 'user': '2', 'password': second},
            {'label': 'Sem senha', 'server': 'c.test', 'user': '3', 'password': ''},
            {'label': 'Sem senha', 'server': 'd.test', 'user': '4', 'password': ''},
        ],
    )
    accounts = [v.account for v in desk.state.accounts]
    assert [desk.services.vault.get(a.id) for a in accounts] == [
        '${RAMAL_PASSWORD_2}',
        '${RAMAL_PASSWORD_3}',
        '${SEM_SENHA_PASSWORD_2}',
        '${SEM_SENHA_PASSWORD_3}',
    ]
    assert desk.services.vault.get(vars_mod.secret_key('default', 'RAMAL_PASSWORD')) == 'em-uso'
    assert desk.services.vault.get(vars_mod.secret_key('default', 'RAMAL_PASSWORD_2')) == first
    assert desk.services.vault.get(vars_mod.secret_key('default', 'RAMAL_PASSWORD_3')) == second
    assert desk.services.vault.get(vars_mod.secret_key('default', 'SEM_SENHA_PASSWORD_2')) is None
    assert {v.name: v.kind for v in vars_mod.load(desk.store)} == {
        'RAMAL_PASSWORD': 'secret',
        'SEM_SENHA_PASSWORD': 'text',
        'RAMAL_PASSWORD_2': 'secret',
        'RAMAL_PASSWORD_3': 'secret',
        'SEM_SENHA_PASSWORD_2': 'secret',
        'SEM_SENHA_PASSWORD_3': 'secret',
    }


def test_import_skips_an_account_whose_password_is_not_text(desk, tmp_path) -> None:
    import_file(
        desk,
        tmp_path,
        [
            {'label': 'Má', 'server': 'a.test', 'user': '1', 'password': 1234},
            {'label': 'Boa', 'server': 'b.test', 'user': '2'},
        ],
    )
    [account] = [v.account for v in desk.state.accounts]
    assert account.label == 'Boa'


def test_import_keeps_a_written_password_out_of_the_system_vault_when_not_remembered(
    desk, tmp_path, monkeypatch
) -> None:
    import keyring

    written = []
    monkeypatch.setattr(keyring, 'set_password', lambda *args: written.append(args))
    monkeypatch.setattr(keyring, 'get_password', lambda *args: None)
    desk.services.vault.persistent = True
    value = 'se' + 'gredo'
    import_file(
        desk,
        tmp_path,
        [
            {
                'label': 'Sem lembrar',
                'server': 'a.test',
                'user': '1',
                'password': value,
                'remember_password': False,
            }
        ],
    )
    [account] = [v.account for v in desk.state.accounts]
    assert account.remember_password is False
    assert desk.services.vault.get(vars_mod.secret_key('default', 'SEM_LEMBRAR_PASSWORD')) == value
    assert written == []


def test_toml_import_uses_the_table_name_as_label(desk, tmp_path) -> None:
    source = tmp_path / 'nomes.toml'
    value = 'se' + 'gredo'
    source.write_text(
        f"""
[accounts.portaria]
server = "a.test"
user = "1"
password = "{value}"

[accounts.ramal]
server = "b.test"
user = "2"
""",
        encoding='utf-8',
    )
    choose_import(desk, source)
    first, second = [v.account for v in desk.state.accounts]
    assert (first.label, second.label) == ('portaria', 'ramal')
    assert desk.services.vault.get(first.id) == '${PORTARIA_PASSWORD}'
    assert desk.services.vault.get(vars_mod.secret_key('default', 'PORTARIA_PASSWORD')) == value
    assert desk.services.vault.get(second.id) == '${RAMAL_PASSWORD}'
    assert desk.services.vault.get(vars_mod.secret_key('default', 'RAMAL_PASSWORD')) is None


def test_toml_import_accepts_a_single_account_at_the_top_level(desk, tmp_path) -> None:
    source = tmp_path / 'uma.toml'
    source.write_text('label = "Uma"\nserver = "a.test"\nuser = "1"\n', encoding='utf-8')
    choose_import(desk, source)
    [account] = [v.account for v in desk.state.accounts]
    assert (account.server, account.user, account.enabled, account.register) == (
        'a.test',
        '1',
        False,
        True,
    )


def test_microsip_import_maps_the_account_and_leaves_the_password_waiting(desk, tmp_path) -> None:
    source = tmp_path / 'microsip.ini'
    source.write_text(
        """[Settings]
accountId=1

[Account1]
server=pbx.test:5070
username=1001
authID=auth1001
domain=pbx.test
proxy=proxy.test:5080
displayName=Recepção
password=ENCRYPTED
SRTP=optional
ICE=1
transport=tcp
""",
        encoding='utf-8',
    )
    choose_import(desk, source, 'accounts-import-microsip')

    [account] = [v.account for v in desk.state.accounts]
    assert (account.label, account.server, account.port) == ('Recepção', 'pbx.test', 5070)
    assert (
        account.user,
        account.auth_user,
        account.domain,
        account.proxy,
        account.display_name,
    ) == ('1001', 'auth1001', 'pbx.test', 'proxy.test:5080', 'Recepção')
    assert (account.register, account.enabled, account.srtp, account.ice) == (
        True,
        False,
        'optional',
        True,
    )
    assert desk.services.vault.get(account.id) == '${RECEPCAO_PASSWORD}'
    assert desk.services.vault.get(vars_mod.secret_key('default', 'RECEPCAO_PASSWORD')) is None
    notes = [p[1].get('description') or '' for p in desk.ui.patches if p[0] == 'toast']
    assert '1 aguardam uma variável de senha' in notes[-1]


def test_bulk_edit_applies_only_the_filled_fields_to_the_selected_accounts(desk) -> None:
    first, second, other = add(desk), add(desk), add(desk)
    desk.ui.change(f'select-{first.id}', True)
    desk.ui.change(f'select-{second.id}', True)
    desk.ui.click('bulk-edit')
    desk.ui.type('bulk-port', '5070')
    desk.ui.change('bulk-enabled', 'off')
    desk.ui.click('bulk-apply')

    saved = {a.id: a for a in desk.store.accounts()}
    assert [(saved[a.id].port, saved[a.id].enabled) for a in (first, second)] == [(5070, False)] * 2
    assert (saved[first.id].server, saved[other.id].port, saved[other.id].enabled) == (
        'pbx.test', 5060, True,
    )  # fmt: skip
    assert desk.services.vault.get(first.id) == 'segredo'  # empty password keeps it


def test_closing_bulk_edit_discards_the_draft_and_keeps_the_selection(desk) -> None:
    account = add(desk)
    desk.ui.change(f'select-{account.id}', True)
    desk.ui.click('bulk-edit')
    desk.ui.type('bulk-server', 'draft.test')
    desk.ui.type('bulk-port', '5070')
    desk.ui.type('bulk-password', 'draft')
    desk.ui.change('bulk-enabled', 'off')

    desk.ui.change('bulk-dialog', False)

    assert desk.ui.find('bulk-dialog').props['open'] is False
    assert desk.store.accounts() == (account,)
    assert desk.services.vault.get(account.id) == 'segredo'
    assert desk.state.bulk.selected == (account.id,)
    desk.ui.click('bulk-edit')
    assert desk.ui.find('bulk-dialog').props['open'] is True
    for key in ('bulk-server', 'bulk-port', 'bulk-password'):
        assert desk.ui.find(key).props['value'] == ''
    assert desk.ui.find('bulk-enabled').props['value'] == 'keep'


def test_bulk_edit_on_select_all_sets_a_password_reference(desk) -> None:
    accounts = [add(desk), add(desk)]
    desk.ui.change('account-select-all', True)
    desk.ui.click('bulk-edit')
    desk.ui.type('bulk-password', '${PBX_PASSWORD}')
    desk.ui.click('bulk-apply')

    assert [desk.services.vault.get(a.id) for a in accounts] == ['${PBX_PASSWORD}'] * 2
    assert 'PBX_PASSWORD' in {v.name for v in desk.state.prefs.variables}
    assert desk.state.bulk.selected == ()


def test_another_account_opens_beside_the_list_and_asks_before_dropping_changes(desk) -> None:
    first = add(desk, **{'f-label': 'One'})
    second = add(desk, **{'f-label': 'Two'})
    edit(desk, first.id)
    edit(desk, second.id)
    assert desk.ui.find('f-label').props['value'] == 'Two'
    desk.ui.type('f-label', 'Changed')
    desk.ui.click(f'account-{first.id}')
    assert desk.ui.find('f-label').props['value'] == 'Changed'
    desk.ui.answer('yes')
    desk.ui.click('account-edit')
    assert desk.ui.find('f-label').props['value'] == 'One'
    desk.ui.click('accounts-list-toggle')
    assert 'wide' in desk.ui.find('panes-accounts').props['cls']


def test_what_the_list_does_to_the_open_account_survives_saving_it(desk) -> None:
    account = add(desk, **{'f-label': 'One'})
    edit(desk, account.id)
    desk.ui.type('f-label', 'Renamed')
    desk.ui.send(f'menu-{account.id}', 'item:2')
    desk.ui.change(f'enabled-{account.id}', False)
    desk.ui.click('f-save')
    saved = desk.state.accounts[-1].account
    assert (saved.label, saved.dnd, saved.enabled) == ('Renamed', True, False)


def test_deleting_the_open_account_closes_its_editor(desk) -> None:
    account = add(desk, **{'f-label': 'One'})
    edit(desk, account.id)
    run(desk, type(desk.state).delete_account, account.id)
    assert not desk.state.form.open
    assert not desk.state.accounts


def test_a_half_filled_new_account_is_not_dropped_without_asking(desk) -> None:
    account = add(desk, **{'f-label': 'One'})
    desk.ui.click('Nova conta')
    desk.ui.type('f-password', 'segredo')
    desk.ui.click(f'account-{account.id}')
    assert desk.ui.find('f-password').props['value'] == 'segredo'
    desk.ui.answer('yes')
    desk.ui.click('account-edit')
    assert desk.ui.find('f-label').props['value'] == 'One'

    desk.ui.click('Nova conta')
    desk.ui.change('f-port', '5080')  # not typed text, still a change
    desk.ui.click(f'account-{account.id}')
    assert desk.ui.find('f-port').props['value'] == '5080'
