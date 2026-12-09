# Maestro: .maestro/flows/05_delete_booking.yaml
def test_swipe_to_delete_booking(ui):
    ui.visible(ui.by_id("home_booking_0"))
    ui.settle()
    # Edge to edge across the first booking row (Dismissible needs 40 %),
    # away from the screen edges, which are the OS back gesture.
    ui.swipe((85, 30), (10, 30), duration_ms=800)
    ui.visible(ui.by_text("Booking deleted"))
    ui.gone(ui.by_id("home_booking_0"))
