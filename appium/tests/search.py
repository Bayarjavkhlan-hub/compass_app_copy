# Shared search steps (Maestro: .maestro/subflows/open_search.yaml,
# search_trip.yaml and assert_search_blocked.yaml).
from helpers import trip_dates


def open_search(ui):
    ui.tap(ui.by_id("home_book_new_trip"))
    # On the slow iOS simulator a tap during the slide-in can miss its target.
    ui.visible(ui.by_id("search_continent_europe"), timeout=30)
    ui.settle()


def search_trip(ui, continent_id="europe", start_offset=2, length=3, guests=1):
    """Fill the search form and submit it, ending on the Results screen."""
    open_search(ui)
    ui.tap(ui.by_id(f"search_continent_{continent_id}"))
    ui.tap(ui.by_id("search_dates"))
    start, end = trip_dates(start_offset, length)
    ui.scroll_to(ui.by_text(f".*{start}.*")).click()
    ui.scroll_to(ui.by_text(f".*{end}.*")).click()
    ui.tap(ui.by_text("Save"))
    for _ in range(guests):
        ui.tap(ui.by_id("search_guests_add"))
    ui.tap(ui.by_id("search_submit"))


def assert_search_blocked(ui):
    """Tapping Search keeps us on the form (checks behaviour, not `enabled`)."""
    ui.tap(ui.by_id("search_submit"))
    ui.settle()
    ui.visible(ui.by_id("search_submit"))
    ui.gone(ui.by_id_regex("result_.*"))
