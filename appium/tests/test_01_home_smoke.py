# Maestro: .maestro/flows/01_home_smoke.yaml
def test_home_loads_with_seeded_booking(ui):
    ui.visible(ui.by_text("Sofie's Trips"))
    ui.visible(ui.by_id("home_booking_0"))
    ui.visible(ui.by_text("Alaska, North America.*"))
    ui.visible(ui.by_id("home_book_new_trip"))
    ui.visible(ui.by_id("home_logout"))
