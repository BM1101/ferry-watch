"""Check SeaLink for a car + driver + 1 adult, Great Barrier -> Auckland, Tue 19 Jan 2027.
Looks only; never books. Exits non-zero if it could not check."""
import os
import re
import sys
from datetime import date, datetime
from zoneinfo import ZoneInfo

URL = "https://www.sealink.co.nz/make-a-booking"
TARGET = date(2027, 1, 19)


def judge(text):
    """Return 'full' or 'available'; raise if the page is not the expected result."""
    if "Tuesday 19 January 2027" not in text:
        raise RuntimeError("Results for 19 January did not appear")
    car = re.search(r"Car \+ Driver(.*?)\bAdult\b", text, re.S)
    if not car:
        raise RuntimeError("Car + Driver row not found")
    sailings = len(re.findall(r"\bDepart\b\s*\d{1,2}:\d{2}", text))
    if sailings == 0:
        raise RuntimeError("No sailing cards found")
    full_cards = len(re.findall(r"Vehicles full", text))
    selected_full = "can't book" in car.group(1).replace("\u2019", "'")
    if selected_full and full_cards >= sailings:
        return "full"
    return "available"


def visible(locator):
    for i in range(locator.count()):
        if locator.nth(i).is_visible():
            return locator.nth(i)
    raise RuntimeError(f"Nothing visible for {locator}")


def pick_dropdown(page, side, label):
    visible(page.locator(f"div.ss-main.{side}")).click()
    page.wait_for_timeout(800)
    visible(page.locator(".ss-option").filter(has_text=label)).click()
    page.wait_for_timeout(800)


def search(page):
    page.goto(URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5000)
    visible(page.get_by_text("One way", exact=True)).click()
    pick_dropdown(page, "fromSelect", "Great Barrier Island")
    pick_dropdown(page, "toSelect", "Auckland")

    visible(page.locator("input.departureDate")).click()
    page.wait_for_timeout(1500)
    months = re.compile(r"^\s*(January|February|March|April|May|June|July|August|"
                        r"September|October|November|December)\s+20\d\d\s*$")
    for _ in range(14):
        title = visible(page.get_by_text(months))
        if " ".join(title.inner_text().split()) == "January 2027":
            break
        box = title.bounding_box()
        # "next month" arrow sits right of and below the month title
        page.mouse.click(box["x"] + box["width"] / 2 + 192,
                         box["y"] + box["height"] / 2 + 138)
        page.wait_for_timeout(700)
    else:
        raise RuntimeError("Could not reach January 2027 in the calendar")
    visible(page.get_by_text(str(TARGET.day), exact=True)).click()
    visible(page.get_by_text("Continue", exact=True)).click()
    page.wait_for_timeout(1000)

    visible(page.get_by_text("Passengers / Vehicles")).click()
    page.wait_for_timeout(1500)
    for label in ("Car + Driver", "Adult"):
        row = visible(page.locator(".passenger-selector__item").filter(has_text=label))
        row.locator(".passenger-selector__stepper-plus").click()
    visible(page.locator(".passenger-selector__btn")).click()
    visible(page.get_by_role("button", name="Search", exact=True)).click()
    page.get_by_text("Tuesday 19 January 2027").first.wait_for(timeout=60000)
    page.wait_for_timeout(3000)
    return page.locator("main").inner_text()


def output(status):
    print(f"Result: {status}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"status={status}\n")


def main():
    if datetime.now(ZoneInfo("Pacific/Auckland")).date() > TARGET:
        output("ended")
        return
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1456, "height": 828},
                                locale="en-NZ", timezone_id="Pacific/Auckland")
        try:
            output(judge(search(page)))
        except Exception:
            print("PAGE TITLE:", page.title())
            print("PAGE TEXT:", " | ".join(page.inner_text("body").split("\n"))[:2500])
            page.screenshot(path="failure.png", full_page=True)
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    sys.exit(main())
