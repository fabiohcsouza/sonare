"""Import and export side panels: formats, examples, round trips and redaction."""

import csv
import json
import time
import zipfile
from dataclasses import replace

from sonare.runtime import rt
from sonare.telephony.models import CallEnded, LogSeen, MessageReceived
from test_diagnostics import RECORD


def save(desk, key: str, path) -> None:
    desk.ui.transport.file_answers.append(str(path))
    desk.ui.click(key)
    time.sleep(0.05)
    desk.ui.settle()


def open_panel(desk, key: str) -> None:
    desk.ui.click(key)
    desk.ui.settle()


def import_with(desk, open_key: str, fmt: str, path) -> None:
    open_panel(desk, open_key)
    desk.ui.transport.file_answers.append((str(path),))
    desk.ui.click(f'transfer-import-{fmt}')
    time.sleep(0.05)
    desk.ui.settle()


def export_with(desk, open_key: str, fmt: str, path) -> None:
    open_panel(desk, open_key)
    save(desk, f'transfer-export-{fmt}', path)


def test_contacts_panel_imports_json_and_exports_json_and_csv(desk, tmp_path) -> None:
    source = tmp_path / 'lista.json'
    source.write_text(
        json.dumps(
            [
                {
                    'name': 'Bia',
                    'numbers': ['1002'],
                    'labels': ['ramal'],
                    'company': 'ACME',
                    'email': 'bia@example.com',
                    'tags': ['vip'],
                    'favorite': True,
                },
                {'name': '=cmd()', 'numbers': ['1003']},
            ]
        ),
        encoding='utf-8',
    )
    desk.ui.navigate('contacts')
    import_with(desk, 'import', 'json', source)

    assert not desk.state.transfer_panel.open
    bia = next(c for c in desk.state.contacts.items if c.name == 'Bia')
    assert (bia.numbers, bia.labels, bia.company, bia.tags, bia.favorite) == (
        ('1002',),
        ('ramal',),
        'ACME',
        ('vip',),
        True,
    )

    out = tmp_path / 'contatos.json'
    desk.ui.navigate('contacts')
    export_with(desk, 'export', 'json', out)
    rows = json.loads(out.read_text(encoding='utf-8'))
    assert next(r for r in rows if r['name'] == 'Bia')['labels'] == ['ramal']

    out_csv = tmp_path / 'contatos.csv'
    desk.ui.navigate('contacts')
    export_with(desk, 'export', 'csv', out_csv)
    table = list(csv.reader(out_csv.read_text(encoding='utf-8-sig').splitlines()))
    header, *lines = table
    ramal = header.index('Telefone ramal')
    bia_line = next(line for line in lines if line[0] == 'Bia')
    assert bia_line[ramal] == '1002'
    assert any(line[0] == "'=cmd()" for line in lines)


def test_contacts_examples_download_in_every_format(desk, tmp_path) -> None:
    desk.ui.navigate('contacts')
    open_panel(desk, 'import')
    paths = {fmt: tmp_path / f'example.{fmt}' for fmt in ('vcf', 'csv', 'json')}
    for fmt, path in paths.items():
        save(desk, f'transfer-example-{fmt}', path)
    assert paths['vcf'].read_text(encoding='utf-8').startswith('BEGIN:VCARD')
    assert 'Example Contact' in paths['csv'].read_text(encoding='utf-8-sig')
    assert json.loads(paths['json'].read_text(encoding='utf-8'))[0]['name'] == 'Example Contact'


def test_accounts_panel_offers_json_and_toml_examples(desk, tmp_path) -> None:
    desk.ui.navigate('accounts')
    desk.ui.send('accounts-menu', 'item:3')
    desk.ui.settle()
    assert desk.ui.find('accounts-import-json')
    assert desk.ui.find('accounts-import-toml')
    assert desk.ui.find('accounts-import-microsip') is not None

    example = tmp_path / 'accounts.json'
    save(desk, 'accounts-example-json', example)
    assert json.loads(example.read_text(encoding='utf-8'))[0]['server'] == 'pbx.example.com'
    example_toml = tmp_path / 'accounts.toml'
    save(desk, 'accounts-example-toml', example_toml)
    assert 'pbx.example.com' in example_toml.read_text(encoding='utf-8')

    desk.ui.transport.file_answers.append((str(example),))
    desk.ui.click('accounts-import-json')
    time.sleep(0.05)
    desk.ui.settle()
    assert len(desk.state.accounts) == 1


def test_messages_panel_exports_and_imports_json_and_jsonl(desk, tmp_path) -> None:
    desk.emit(MessageReceived('a', 'sip:1002@pbx.test', 'Oi', 100.0))
    desk.ui.navigate('messages')
    out_json = tmp_path / 'messages.json'
    export_with(desk, 'messages-export', 'json', out_json)
    rows = json.loads(out_json.read_text(encoding='utf-8'))
    assert [(r['body'], r['status']) for r in rows] == [('Oi', 'received')]

    out_jsonl = tmp_path / 'messages.jsonl'
    desk.ui.navigate('messages')
    export_with(desk, 'messages-export', 'jsonl', out_jsonl)
    lines = out_jsonl.read_text(encoding='utf-8').splitlines()
    assert json.loads(lines[0])['peer'] == '1002@pbx.test'

    incoming = tmp_path / 'mais.jsonl'
    incoming.write_text(
        '\n'.join(
            [
                json.dumps(rows[0]),
                json.dumps(
                    {
                        'peer': 'sip:1003@pbx.test',
                        'outgoing': False,
                        'body': 'Novo',
                        'at': 200.0,
                        'status': 'received',
                    }
                ),
                '{"peer": 7}',
            ]
        ),
        encoding='utf-8',
    )
    desk.ui.navigate('messages')
    import_with(desk, 'messages-import', 'jsonl', incoming)
    assert not desk.state.transfer_panel.open
    peers = {c.peer for c in desk.state.messages.conversations}
    assert len(desk.state.messages.conversations) == 2
    assert any(peer.endswith('1003@pbx.test') for peer in peers)

    bad = tmp_path / 'ruim.jsonl'
    bad.write_text('{"peer": "x"}\nnao e json\n', encoding='utf-8')
    desk.ui.navigate('messages')
    open_panel(desk, 'messages-import')
    desk.ui.transport.file_answers.append((str(bad),))
    desk.ui.click('transfer-import-jsonl')
    time.sleep(0.05)
    desk.ui.settle()
    assert desk.state.transfer_panel.error
    assert desk.ui.find('Importação recusada')


def test_history_panel_exports_and_imports_json_jsonl_and_csv(desk, tmp_path) -> None:
    desk.emit(CallEnded(replace(RECORD, ref='a', call_id='a', notes='nota', tags='cliente')))
    desk.emit(CallEnded(replace(RECORD, ref='b', call_id='b', started_at=200.0)))
    desk.ui.navigate('history')
    out_json = tmp_path / 'history.json'
    export_with(desk, 'export-history', 'json', out_json)
    rows = json.loads(out_json.read_text(encoding='utf-8'))
    assert len(rows) == 2
    with_notes = next(row for row in rows if row['notes'])
    assert 'ref' not in with_notes
    assert 'recording' not in with_notes
    assert with_notes['tags'] == 'cliente'

    out_jsonl = tmp_path / 'history.jsonl'
    desk.ui.navigate('history')
    export_with(desk, 'export-history', 'jsonl', out_jsonl)
    assert '\n' in out_jsonl.read_text(encoding='utf-8')

    desk.store.clear_calls()
    desk.ui.navigate('history')
    import_with(desk, 'import-history', 'jsonl', out_jsonl)
    assert len(desk.state.history) == 2
    saved = next(call for call in desk.state.history if call.notes)
    assert (saved.ref, saved.notes, saved.tags, saved.recording) == ('', 'nota', 'cliente', '')

    # Importing again keeps the same calls (deduplicated).
    import_with(desk, 'import-history', 'jsonl', out_jsonl)
    assert len(desk.state.history) == 2


def test_history_examples_download_and_parse(desk, tmp_path) -> None:
    desk.ui.navigate('history')
    open_panel(desk, 'import-history')
    for fmt in ('json', 'jsonl'):
        path = tmp_path / f'history-example.{fmt}'
        save(desk, f'transfer-example-{fmt}', path)
        text = path.read_text(encoding='utf-8')
        rows = json.loads(text) if fmt == 'json' else [json.loads(x) for x in text.splitlines()]
        assert rows
        assert 'started_at' in rows[0]


def test_logs_export_formats_keep_filter_and_redact(desk, tmp_path) -> None:
    desk.emit(LogSeen('info', 'engine', 'conectado'))
    desk.emit(LogSeen('error', 'sip', 'falhou sip:1001:segredo@pbx.test'))
    desk.ui.navigate('logs')
    out_jsonl = tmp_path / 'logs.jsonl'
    export_with(desk, 'log-export', 'jsonl', out_jsonl)
    lines = out_jsonl.read_text(encoding='utf-8').splitlines()
    assert len(lines) == 2
    assert 'segredo' not in out_jsonl.read_text(encoding='utf-8')
    assert '<removed>' in lines[1]

    desk.ui.navigate('logs')
    desk.ui.change('log-kind', 'error')
    out_json = tmp_path / 'logs.json'
    export_with(desk, 'log-export', 'json', out_json)
    rows = json.loads(out_json.read_text(encoding='utf-8'))
    assert [r['level'] for r in rows] == ['error']
    assert 'segredo' not in out_json.read_text(encoding='utf-8')

    desk.ui.navigate('logs')
    desk.ui.change('log-kind', 'error')
    out_csv = tmp_path / 'logs.csv'
    export_with(desk, 'log-export', 'csv', out_csv)
    table = list(csv.reader(out_csv.read_text(encoding='utf-8-sig').splitlines()))
    assert table[0] == ['Tempo', 'Nível', 'Origem', 'Conta', 'Texto']
    assert len(table) == 2
    assert 'segredo' not in out_csv.read_text(encoding='utf-8-sig')


def test_scripts_panel_example_import_and_export(desk, tmp_path) -> None:
    desk.ui.navigate('automation')
    open_panel(desk, 'scr-import')
    example = tmp_path / 'script.json'
    save(desk, 'transfer-example-json', example)
    assert json.loads(example.read_text(encoding='utf-8'))['name'] == 'Example script'

    desk.ui.transport.file_answers.append((str(example),))
    desk.ui.click('transfer-import-json')
    time.sleep(0.05)
    desk.ui.settle()
    assert [sc.name for sc in desk.state.automation.scripts] == ['Example script']
    assert desk.state.automation.work is not None

    items = desk.ui.find('scr-more').props['items']
    index = next(i for i, item in enumerate(items) if item.get('text') == 'Exportar JSON…')
    desk.ui.send('scr-more', f'item:{index}')
    desk.ui.settle()
    out = tmp_path / 'script-out.json'
    save(desk, 'transfer-export-json', out)
    assert json.loads(out.read_text(encoding='utf-8'))['name'] == 'Example script'


def test_config_export_and_import_carry_redacted_logs(desk, tmp_path) -> None:
    desk.emit(LogSeen('info', 'engine', 'para sip:1001:segredo@pbx.test'))
    desk.ui.navigate('settings')
    desk.ui.click('section-general')
    target = tmp_path / 'config.zip'
    desk.ui.click('export-config')
    save(desk, 'pack-go', target)
    with zipfile.ZipFile(target) as archive:
        assert 'logs.jsonl' in archive.namelist()
        text = archive.read('logs.jsonl').decode('utf-8')
        assert 'segredo' not in text
        assert '<removed>' in text

    rt().journal.logs.clear()
    desk.ui.navigate('settings')
    desk.ui.click('section-general')
    desk.ui.transport.file_answers.append((str(target),))
    desk.ui.click('import-config')
    time.sleep(0.05)
    desk.ui.settle()
    desk.ui.answer('yes')
    desk.ui.settle()
    assert len(rt().journal.logs) == 1
    assert '<removed>' in rt().journal.logs[0].text
    assert 'Configuração importada' in desk.ui.toasts
