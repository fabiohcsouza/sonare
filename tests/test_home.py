"""Home: recents with names, outgoing account, Customize and search."""

import json
from dataclasses import replace

import pytest
from ardor.testing import iter_nodes

from sonare.desk import layout
from sonare.desk.state import DeskState
from sonare.telephony.models import CallEnded, CallRecord, EngineStarted

RECORD = CallRecord(
    'r1', 'direct', False, 'sip:1001@pbx.test', 100.0, 101.0, 131.0, 30.0, 200, 'OK', call_id='d1'
)


def add_account(desk, user: str, label: str = '') -> None:
    desk.ui.navigate('accounts')
    desk.ui.click('Nova conta')
    desk.ui.type('f-server', 'pbx.test')
    desk.ui.type('f-user', user)
    if label:
        desk.ui.type('f-label', label)
    desk.ui.click('f-save')
    desk.ui.navigate('home')


def test_recent_call_shows_the_contact_name_when_the_number_matches(desk) -> None:
    desk.ui.navigate('contacts')
    desk.ui.click('new-contact')
    desk.ui.type('c-name', 'Diego Alves')
    desk.ui.type('c-number-0', '1001')
    desk.ui.click('c-save')
    desk.emit(CallEnded(RECORD))
    desk.ui.navigate('home')
    keyed = [n for n in iter_nodes(desk.ui.tree) if str(n.key).startswith('recent-')]
    assert 'Diego Alves' in [n.props.get('text') for row in keyed for n in iter_nodes(row)]


def test_the_contact_button_calls_the_contact_and_not_the_last_number(desk) -> None:
    desk.ui.navigate('contacts')
    desk.ui.click('new-contact')
    desk.ui.type('c-name', 'Diego Alves')
    desk.ui.type('c-number-0', '1007@pbx.test')
    desk.ui.click('c-save')
    desk.emit(EngineStarted(('PCMA/8000/1',), '0.1.38'), CallEnded(RECORD))
    desk.ui.navigate('home')
    desk.ui.click(f'home-call-{desk.state.contacts.items[0].id}')
    dialed = [c[2] for c in desk.engine.commands if c[0] == 'dial']
    assert len(dialed) == 1
    assert '1007@pbx.test' in dialed[0]


def test_recent_call_without_contact_keeps_the_number(desk) -> None:
    desk.emit(CallEnded(replace(RECORD, remote='sip:1009@pbx.test')))
    desk.ui.navigate('home')
    assert '1009@pbx.test' in desk.ui.texts()


def test_ctrl_number_chooses_the_nth_account_as_outgoing(desk) -> None:
    add_account(desk, '1001')
    add_account(desk, '1002')
    desk.emit(EngineStarted(('PCMA/8000/1',), '0.1.25'))
    second = desk.state.accounts[1].account
    desk.ui.press('ctrl+2')
    assert desk.state.outgoing == second.id


def test_ctrl_number_beyond_the_list_changes_nothing(desk) -> None:
    before = desk.state.outgoing
    desk.ui.press('ctrl+9')
    assert desk.state.outgoing == before


def test_customize_hides_a_card_and_done_keeps_it_across_restarts(desk) -> None:
    desk.ui.click('home-customize')
    desk.ui.click('home-hide-recent')
    desk.ui.click('home-done')
    assert not desk.state.desk.home_editing
    saved = layout.load(desk.store.get('home_layout'))
    assert saved[0] == ('today', 'rates', 'codes', 'mos_day', 'pinned')
    desk.ui.click('home-customize')
    desk.ui.click('home-hide-today')
    desk.ui.click('home-discard')
    assert desk.state.desk.home_cols == saved


def test_add_menu_only_appears_when_a_card_is_hidden(desk) -> None:
    desk.ui.click('home-customize')
    assert desk.ui.find('home-add') is not None  # the two MOS cards outside the default
    for card in ('mos_account', 'mos_target'):
        desk.ui.session.submit(desk.ui.session.apply_handler, DeskState.add_card, card).result()
    desk.ui.settle()
    with pytest.raises(LookupError):
        desk.ui.find('home-add')


def test_discard_throws_the_draft_away(desk) -> None:
    desk.ui.click('home-customize')
    desk.ui.click('home-hide-today')
    desk.ui.click('home-discard')
    assert desk.state.desk.home_cols == layout.DEFAULT
    assert not desk.state.desk.home_editing


def test_restore_default_brings_back_the_original_layout(desk) -> None:
    desk.ui.click('home-customize')
    desk.ui.click('home-hide-today')
    desk.ui.click('home-reset')
    assert desk.state.desk.home_cols == layout.DEFAULT


def test_home_view_options_save_and_apply_columns_and_card_sizes(desk) -> None:
    desk.ui.click('home-options')
    assert desk.state.desk.home_options
    desk.ui.change('home-columns', '1:1')
    desk.ui.change('home-size-today', 'compact')
    desk.ui.change('home-size-recent', 'wide')
    assert json.loads(desk.store.get('home_view', '{}')) == {
        'columns': '1:1',
        'sizes': {'today': 'compact', 'recent': 'wide'},
    }
    assert desk.ui.find('home-card-today').props['cls'] == 'home-card compact'
    assert desk.ui.find('home-card-recent').props['cls'] == 'home-card wide'
    grid = desk.ui.find('home-grid')
    bands = [c for c in grid.children if str(c.key).startswith('home-band-')]
    assert [b.props['cols'] for b in bands] == ['1fr 1fr', '1fr 1fr']
    assert any(c.key == 'home-card-recent' for c in grid.children)  # spans both columns


def test_single_column_puts_every_card_in_one_column(desk) -> None:
    desk.ui.click('home-options')
    desk.ui.change('home-columns', 'single')
    grid = desk.ui.find('home-grid')
    assert not [c for c in grid.children if str(c.key).startswith('home-band-')]
    assert desk.state.desk.home_view.columns == 'single'


def test_saved_home_view_is_loaded_and_invalid_values_fall_back(desk) -> None:
    assert layout.load_view('lixo') == layout.View()
    assert layout.load_view('[]') == layout.View()
    assert layout.load_view('{"columns": "9:1", "sizes": {"x": "wide"}}') == layout.View()
    view = layout.load_view('{"columns": "3:2", "sizes": {"today": "compact", "codes": "huge"}}')
    assert view == layout.View('3:2', (('today', 'compact'),))
    desk.store.set('home_view', layout.dump_view(view))
    desk.ui.session.submit(desk.ui.session.apply_handler, DeskState.boot).result()
    desk.ui.settle()
    assert desk.state.desk.home_view == view
    assert desk.ui.find('home-card-today').props['cls'] == 'home-card compact'


def test_restore_default_also_resets_home_view(desk) -> None:
    desk.ui.click('home-options')
    desk.ui.change('home-size-today', 'compact')
    desk.ui.change('home-columns', '3:2')
    desk.ui.click('home-customize')
    desk.ui.click('home-reset')
    assert desk.state.desk.home_view == layout.View()
    desk.ui.click('home-done')
    assert json.loads(desk.store.get('home_view', '{}')) == {'columns': '2:1', 'sizes': {}}


def test_dropping_a_card_keeps_the_new_order_only_with_the_same_cards(desk) -> None:
    desk.ui.click('home-customize')
    left, right = layout.DEFAULT
    moved = [[*left[1:], right[0]], [left[0], *right[1:]]]
    drop = lambda raw: desk.ui.session.submit(  # noqa: E731
        desk.ui.session.apply_handler, DeskState.arrange, raw
    ).result()
    drop(json.dumps(moved))
    desk.ui.settle()
    assert desk.state.desk.home_cols == (tuple(moved[0]), tuple(moved[1]))

    drop(json.dumps([['today'], []]))  # would drop cards: ignored
    drop('not json')
    desk.ui.settle()
    assert desk.state.desk.home_cols == (tuple(moved[0]), tuple(moved[1]))


def test_hidden_card_comes_back_through_the_shorter_column() -> None:
    cols = layout.hide(layout.DEFAULT, 'contacts')
    assert layout.hidden(cols) == ('contacts', 'mos_account', 'mos_target')
    assert layout.add(cols, 'contacts') == layout.DEFAULT
    assert layout.add(layout.DEFAULT, 'today') == layout.DEFAULT


def test_a_wide_card_splits_both_columns_without_repeating_cards() -> None:
    view = layout.View(sizes=(('rates', 'wide'),))
    cards = []
    for band in layout.bands(layout.DEFAULT, view):
        if isinstance(band, str):
            cards.append(band)
        else:
            cards.extend(band[0])
            cards.extend(band[1])
    assert len(cards) == len(set(cards))
    assert set(cards) == {card for column in layout.DEFAULT for card in column}


def test_customize_shows_wide_cards_as_a_row_of_their_own_with_the_chosen_columns(desk) -> None:
    desk.ui.click('home-options')
    desk.ui.change('home-columns', '1:1')
    desk.ui.click('home-customize')
    desk.ui.send('home-grid', 'sizing', '["recent", null, "wide"]')
    desk.ui.settle()
    grid = desk.ui.find('home-grid')
    assert grid.props['cls'] == 'home-bands home-editing'
    wide = [c for c in grid.children if c.key == 'home-card-recent']
    assert [c.props['cls'] for c in wide] == ['home-card wide home-side-0']
    bands = [c for c in grid.children if str(c.key).startswith('home-band-')]
    assert [b.props['cols'] for b in bands] == ['1fr 1fr', '1fr 1fr']
    assert [col.props['cls'] for b in bands for col in b.children] == [
        'home-col home-col-0',
        'home-col home-col-1',
        'home-col home-col-0',
        'home-col home-col-1',
    ]


def test_corrupt_saved_layout_falls_back_to_the_default() -> None:
    assert layout.load('lixo') == layout.DEFAULT
    assert layout.load('[["today", "today"], []]') == layout.DEFAULT
    assert layout.load('[["nada"], []]') == layout.DEFAULT


def test_ctrl_slash_opens_the_shortcuts_dialog(desk) -> None:
    desk.ui.press('ctrl+/')
    assert desk.state.desk.shortcuts


def test_changing_width_keeps_the_chosen_height(desk) -> None:
    desk.ui.click('home-customize')
    desk.ui.send('home-grid', 'sizing', '["recent", 320, null]')
    desk.ui.send('home-grid', 'sizing', '["recent", null, "wide"]')
    assert (
        desk.state.desk.home_view.size('recent'),
        desk.state.desk.home_view.height('recent'),
    ) == (
        'wide',
        320,
    )
    desk.ui.send('home-grid', 'sizing', '["recent", 280, "normal"]')
    assert (
        desk.state.desk.home_view.size('recent'),
        desk.state.desk.home_view.height('recent'),
    ) == (
        'normal',
        280,
    )


def test_customize_sizes_a_card_by_its_corner_and_discard_takes_it_back(desk) -> None:
    desk.ui.click('home-customize')
    desk.ui.send('home-grid', 'sizing', '["contacts", null, "wide"]')
    desk.ui.send('home-grid', 'sizing', '["recent", 9999, null]')
    view = desk.state.desk.home_view
    assert (view.size('contacts'), view.height('recent')) == ('wide', layout.HEIGHTS[1])
    assert layout.load_view(layout.dump_view(view)) == view
    desk.ui.send('home-grid', 'sizing', '["recent", 0, null]')
    assert desk.state.desk.home_view.height('recent') is None
    desk.ui.click('home-discard')
    assert desk.state.desk.home_view == layout.View()
