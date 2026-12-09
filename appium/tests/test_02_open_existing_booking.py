# Maestro: .maestro/flows/02_open_existing_booking.yaml
def test_open_existing_booking_and_return_home(ui):
    ui.tap(ui.by_id("home_booking_0"))
    # The iOS debug build can take well over the default wait to open a screen.
    ui.visible(ui.by_text("Alaska"), timeout=60)
    ui.visible(ui.by_id("booking_share"))
    ui.tap(ui.by_id("nav_home"))
    ui.visible(ui.by_text("Sofie's Trips"))
