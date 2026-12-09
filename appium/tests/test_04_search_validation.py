# Maestro: .maestro/flows/04_search_validation.yaml
from search import assert_search_blocked, open_search


def test_search_does_nothing_until_form_complete(ui):
    open_search(ui)
    assert_search_blocked(ui)

    # Continent alone is not enough
    ui.tap(ui.by_id("search_continent_asia"))
    assert_search_blocked(ui)

    # Guests counter cannot go below zero
    ui.tap(ui.by_id("search_guests_remove"))
    ui.visible(ui.by_id_with_text("search_guests_count", "0"))
    ui.tap(ui.by_id("search_guests_add"))
    ui.visible(ui.by_id_with_text("search_guests_count", "1"))
    assert_search_blocked(ui)

    # Back navigation returns home without saving
    ui.tap(ui.by_id("nav_home"))
    ui.visible(ui.by_text("Sofie's Trips"))
