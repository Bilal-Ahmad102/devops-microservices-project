"""Selenium tests against a running stack. APP_URL and SELENIUM_URL come from the pipeline."""
import os

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait

APP = os.environ["APP_URL"]


@pytest.fixture
def driver(request):
    options = webdriver.ChromeOptions()
    d = webdriver.Remote(os.environ["SELENIUM_URL"], options=options)
    d.implicitly_wait(5)
    yield d
    if request.node.failed:
        os.makedirs("reports/screenshots", exist_ok=True)
        d.save_screenshot(f"reports/screenshots/{request.node.name}.png")
    d.quit()


def test_home_page_lists_products(driver):
    driver.get(APP)
    assert driver.title == "Mega Shop"
    names = [o.text for o in Select(driver.find_element(By.NAME, "product_id")).options]
    assert any("Keyboard" in n for n in names)


def test_user_can_place_order(driver):
    driver.get(APP)
    Select(driver.find_element(By.NAME, "product_id")).select_by_value("2")
    quantity = driver.find_element(By.NAME, "quantity")
    quantity.clear()
    quantity.send_keys("3")
    driver.find_element(By.ID, "order").click()
    WebDriverWait(driver, 10).until(lambda d: "Order placed" in d.page_source)
    assert "product 2 x 3" in driver.find_element(By.ID, "orders").text


def test_too_large_order_is_refused(driver):
    driver.get(APP)
    quantity = driver.find_element(By.NAME, "quantity")
    quantity.clear()
    quantity.send_keys("999999999")
    driver.find_element(By.ID, "order").click()
    WebDriverWait(driver, 10).until(lambda d: "Order failed" in d.page_source)
