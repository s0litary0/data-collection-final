from typing import Any
import json
import time

from selenium.webdriver import Chrome
from selenium.webdriver import ChromeOptions
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from .conf import get_logger, DATA_DIR, SEARCH_URL


logger = get_logger(__name__)

TIMEOUT = 10  # 10 seconds
LIST_ELEMENT_ID = "search_resultsRows"
GAME_ELEMENT_LINK_CLASS = "search_result_row"
REVIEW_SUMMARY_CSS_SELECTOR = "span.search_review_summary"
TITLE_CSS_SELECTOR = "span.title"
RELEASE_DATE_CSS_SELECTOR = "div.search_released"
ORIGINAL_PRICE_CSS_SELECTOR = "div.discount_original_price"
FINAL_PRICE_CSS_SELECTOR = "div.discount_final_price"
DISCOUNT_PCT_CSS_SELECTOR = "div.discount_pct"
IMAGE_URL_CSS_SELECTOR = "div.search_capsule img"


def make_driver() -> WebDriver:
    chrome_options = ChromeOptions()

    chrome_options.page_load_strategy = "normal"
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--window-size=1440,1080")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--headless=new")

    return Chrome(options=chrome_options)


def get_text(row: WebElement, selector: str) -> str | None:
    """Text of a child element, or None if the element is missing"""

    try:
        text = row.find_element(by=By.CSS_SELECTOR, value=selector).text.strip()
    except NoSuchElementException:
        return None
    return text or None


def get_review_tooltip(row: WebElement) -> str | None:
    """Review info lives in an attribute, not in visible text"""

    try:
        review = row.find_element(by=By.CSS_SELECTOR, value=REVIEW_SUMMARY_CSS_SELECTOR)
    except NoSuchElementException:
        return None
    return review.get_attribute("data-tooltip-html")


def collect_records(driver: WebDriver, seen_ids: set[str]) -> list[dict[str, Any]]:
    """Collect game records"""

    rows = driver.find_elements(by=By.CLASS_NAME, value=GAME_ELEMENT_LINK_CLASS)

    records = []
    for row in rows:

        app_id = row.get_attribute("data-ds-appid")
        if not app_id:
            continue
        if app_id in seen_ids:
            continue

        records.append(
            {
                "app_id": row.get_attribute("data-ds-appid"),
                "title": get_text(row, TITLE_CSS_SELECTOR),
                "release_date": get_text(row, RELEASE_DATE_CSS_SELECTOR),
                "original_price": get_text(row, ORIGINAL_PRICE_CSS_SELECTOR),
                "final_price": get_text(row, FINAL_PRICE_CSS_SELECTOR),
                "discount_pct": get_text(row, DISCOUNT_PCT_CSS_SELECTOR),
                "review_tooltip": get_review_tooltip(row),
                "image_url": row.find_element(by=By.CSS_SELECTOR, value=IMAGE_URL_CSS_SELECTOR).get_attribute("src"),
                "url": row.get_attribute("href"),
            }
        )
        seen_ids.add(app_id)

    return records


def scrape(target: int = 200, max_scrolls: int = 10, existing_app_ids: set[str] | None = None):
    """Scraping entry function"""

    existing_app_ids = existing_app_ids or set()
    seen_ids = set(existing_app_ids)

    driver = make_driver()

    records = []

    try:
        logger.info(f"Opening page: {SEARCH_URL}")
        driver.get(SEARCH_URL)

        games_list = WebDriverWait(driver=driver, timeout=TIMEOUT).until(
            EC.presence_of_element_located((By.ID, LIST_ELEMENT_ID))
        )

        for scroll in range(1, max_scrolls + 1):
            rows = games_list.find_elements(
                by=By.CLASS_NAME, value=GAME_ELEMENT_LINK_CLASS
            )

            previous_count = len(rows)

            new_records = collect_records(driver=driver, seen_ids=seen_ids)
            records.extend(new_records)
            
            logger.info(f"Scroll: {scroll}, New games collected: {len(records)}")
            
            if len(records) >= target:
                records = records[:target]
                break

            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

            try:
                WebDriverWait(driver, TIMEOUT).until(
                    lambda _: (
                        len(games_list.find_elements(By.CLASS_NAME, GAME_ELEMENT_LINK_CLASS))
                        > previous_count
                    )
                )
                time.sleep(0.5) # additional waiting time per scroll
            except TimeoutException:
                pass

    finally:
        driver.quit()
        logger.info("Chrome driver closed")

        with open(DATA_DIR / "games.json", "w", encoding="utf-8") as json_file:
            json.dump(records, json_file, indent=4, ensure_ascii=False)


if __name__ == "__main__":
    scrape()
