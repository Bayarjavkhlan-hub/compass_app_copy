# What Maestro gives for free, written out for Appium: platform-specific
# locators, explicit waits, "wait for the screen to settle", scrolling,
# swiping and the date-picker labels.
import datetime
import time

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.actions import interaction
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions.pointer_input import PointerInput
from selenium.webdriver.support.ui import WebDriverWait

APP_ID = "com.example.compassApp"
DEFAULT_TIMEOUT = 10  # seconds; roughly Maestro's default wait for an element


def _android_str(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _predicate_str(s):
    return s.replace("\\", "\\\\").replace("'", "\\'")


class Ui:
    def __init__(self, driver, platform):
        self.driver = driver
        self.platform = platform

    # Locators ------------------------------------------------------------
    # Flutter exposes Semantics(identifier:) as resource-id on Android and as
    # the accessibility identifier (name) on iOS. Visible text is in
    # content-desc on Android and in the label on iOS.

    def by_id(self, test_id):
        if self.platform == "android":
            return (AppiumBy.ANDROID_UIAUTOMATOR, f'new UiSelector().resourceId("{_android_str(test_id)}")')
        return (AppiumBy.ACCESSIBILITY_ID, test_id)

    def by_id_regex(self, pattern):
        if self.platform == "android":
            return (AppiumBy.ANDROID_UIAUTOMATOR, f'new UiSelector().resourceIdMatches("{_android_str(pattern)}")')
        return (AppiumBy.IOS_PREDICATE, f"name MATCHES '{_predicate_str(pattern)}'")

    def by_text(self, pattern):
        """Full-match regex on the visible text; (?s) lets . match line breaks."""
        if self.platform == "android":
            return (AppiumBy.ANDROID_UIAUTOMATOR,
                    f'new UiSelector().descriptionMatches("(?s){_android_str(pattern)}")')
        p = _predicate_str(f"(?s){pattern}")
        return (AppiumBy.IOS_PREDICATE, f"label MATCHES '{p}' OR value MATCHES '{p}'")

    def by_id_with_text(self, test_id, text):
        if self.platform == "android":
            return (AppiumBy.ANDROID_UIAUTOMATOR,
                    f'new UiSelector().resourceId("{_android_str(test_id)}").description("{_android_str(text)}")')
        return (AppiumBy.IOS_PREDICATE,
                f"name == '{_predicate_str(test_id)}' AND (label == '{_predicate_str(text)}' OR value == '{_predicate_str(text)}')")

    # Waits ---------------------------------------------------------------

    def _find_displayed(self, locator):
        for el in self.driver.find_elements(*locator):
            try:
                if el.is_displayed():
                    return el
            except StaleElementReferenceException:
                continue
        return None

    def visible(self, locator, timeout=DEFAULT_TIMEOUT):
        return WebDriverWait(self.driver, timeout, poll_frequency=0.5).until(
            lambda _: self._find_displayed(locator),
            message=f"not visible after {timeout}s: {locator[1]}")

    def is_visible(self, locator, timeout=DEFAULT_TIMEOUT):
        try:
            self.visible(locator, timeout)
            return True
        except Exception:
            return False

    def gone(self, locator, timeout=DEFAULT_TIMEOUT):
        WebDriverWait(self.driver, timeout, poll_frequency=0.5).until(
            lambda _: self._find_displayed(locator) is None,
            message=f"still visible after {timeout}s: {locator[1]}")

    def tap(self, locator, timeout=DEFAULT_TIMEOUT):
        self.visible(locator, timeout).click()

    def settle(self, timeout=5):
        """Wait until the UI tree stops changing (Maestro: waitForAnimationToEnd)."""
        end = time.time() + timeout
        previous = self.driver.page_source
        while time.time() < end:
            time.sleep(0.5)
            current = self.driver.page_source
            if current == previous:
                return
            previous = current

    # Gestures ------------------------------------------------------------

    def swipe(self, start, end, duration_ms=800):
        """start/end are (x%, y%) of the screen."""
        size = self.driver.get_window_size()
        sx, sy = int(size["width"] * start[0] / 100), int(size["height"] * start[1] / 100)
        ex, ey = int(size["width"] * end[0] / 100), int(size["height"] * end[1] / 100)
        finger = PointerInput(interaction.POINTER_TOUCH, "finger")
        actions = ActionBuilder(self.driver, mouse=finger)
        actions.pointer_action.move_to_location(sx, sy)
        actions.pointer_action.pointer_down()
        actions.pointer_action.pause(0.1)
        finger.create_pointer_move(duration=duration_ms, x=ex, y=ey, origin="viewport")
        actions.pointer_action.pointer_up()
        actions.perform()

    def scroll_to(self, locator, max_swipes=8):
        """Scroll down until the element is on screen (Maestro: scrollUntilVisible)."""
        for _ in range(max_swipes):
            el = self._find_displayed(locator)
            if el is not None:
                return el
            self.swipe((50, 70), (50, 35), duration_ms=500)
            time.sleep(0.5)
        return self.visible(locator, timeout=2)


def trip_dates(start_offset=2, length=3):
    """Date-picker labels such as 'December 11, 2026' (port of trip_dates.js)."""
    def label(days):
        d = datetime.date.today() + datetime.timedelta(days=days)
        return f"{d.strftime('%B')} {d.day}, {d.year}"
    return label(start_offset), label(start_offset + length)
