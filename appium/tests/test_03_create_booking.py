# Maestro: .maestro/flows/03_create_booking.yaml
from search import search_trip


def test_create_booking_end_to_end(ui):
    # Search
    search_trip(ui, continent_id="europe", guests=2)

    # Results
    ui.visible(ui.by_text("Europe - .* - Guests: 2"))
    ui.tap(ui.by_id("result_amalfi-coast"))

    # Activities: Confirm does nothing until an activity is selected
    ui.visible(ui.by_text("0 selected"))
    ui.tap(ui.by_id("activities_confirm"))
    ui.settle()
    ui.visible(ui.by_text("0 selected"))
    ui.tap(ui.by_id("activity_scenic-boat-tour"))
    ui.tap(ui.by_id("activity_path-of-the-gods-hike"))
    ui.visible(ui.by_text("2 selected"))
    ui.tap(ui.by_id("activities_confirm"))

    # Booking
    ui.visible(ui.by_text("Amalfi Coast"))
    ui.visible(ui.by_text("Your chosen activities"))
    ui.visible(ui.by_text(".*Scenic Boat Tour.*"))
    ui.visible(ui.by_text(".*Path of the Gods Hike.*"))
    ui.visible(ui.by_id("booking_share"))
    ui.driver.save_screenshot("appium-artifacts/booking_created.png")

    # Back home: the new booking is listed
    ui.tap(ui.by_id("nav_home"))
    ui.visible(ui.by_text("Amalfi Coast, Europe.*"))
