# Appium session and per-test app launch for the Compass comparison suite.
# The Appium server must already be running (default http://127.0.0.1:4723)
# with the app installed on the booted device. PLATFORM=android|ios picks the
# driver; on iOS, IOS_UDID names the simulator.
import os
import time

import pytest
from appium import webdriver
from appium.options.android import UiAutomator2Options
from appium.options.ios import XCUITestOptions

from helpers import APP_ID, Ui

PLATFORM = os.environ.get("PLATFORM", "android")
SERVER = os.environ.get("APPIUM_SERVER", "http://127.0.0.1:4723")
ARTIFACTS = os.environ.get("APPIUM_ARTIFACTS", "appium-artifacts")


def _options():
    if PLATFORM == "android":
        options = UiAutomator2Options()
        options.app_package = APP_ID
        options.app_activity = "com.example.compass_app.MainActivity"
        options.no_reset = True
        options.new_command_timeout = 300
        options.set_capability("appium:uiautomator2ServerLaunchTimeout", 120000)
        return options
    options = XCUITestOptions()
    options.bundle_id = APP_ID
    options.udid = os.environ["IOS_UDID"]
    options.no_reset = True
    options.new_command_timeout = 300
    # CI boots the simulator without a window; otherwise the driver tries to
    # restart it with the Simulator UI visible, which hangs on CI Macs.
    options.set_capability("appium:isHeadless", True)
    # Building and starting WebDriverAgent on a CI Mac takes minutes.
    options.set_capability("appium:wdaLaunchTimeout", 600000)
    options.set_capability("appium:wdaConnectionTimeout", 600000)
    # Flutter keeps the app "busy"; don't wait for XCTest's idle state.
    options.set_capability("appium:waitForQuiescence", False)
    return options


@pytest.fixture(scope="session")
def driver():
    started = time.time()
    drv = webdriver.Remote(SERVER, options=_options())
    os.makedirs(ARTIFACTS, exist_ok=True)
    with open(os.path.join(ARTIFACTS, "session_start_seconds.txt"), "w") as f:
        f.write(f"{time.time() - started:.0f}\n")
    if PLATFORM == "android":
        # Flutter animations keep UiAutomator from ever seeing an "idle" UI.
        drv.update_settings({"waitForIdleTimeout": 0})
    yield drv
    drv.quit()


@pytest.fixture
def ui(driver, request):
    """Fresh app on Home for every test (Maestro: launchApp clearState)."""
    ui = Ui(driver, PLATFORM)
    driver.terminate_app(APP_ID)
    try:
        driver.execute_script("mobile: clearApp", {"appId": APP_ID, "bundleId": APP_ID})
    except Exception:
        pass  # not supported on every driver version; the dev flavor keeps state in memory
    driver.activate_app(APP_ID)
    # A loaded CI emulator sometimes kills the app right after the restart:
    # give Home 30 s, then bring the app up again.
    if not ui.is_visible(ui.by_id("home_logout"), timeout=30):
        driver.activate_app(APP_ID)
    ui.visible(ui.by_id("home_logout"), timeout=120)
    yield ui


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """Screenshot on failure (Maestro saves one automatically)."""
    report = yield
    if report.when == "call" and report.failed and "ui" in item.funcargs:
        os.makedirs(ARTIFACTS, exist_ok=True)
        item.funcargs["ui"].driver.save_screenshot(
            os.path.join(ARTIFACTS, f"{item.name}-failure.png"))
    return report
