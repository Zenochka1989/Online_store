from playwright.sync_api import sync_playwright, expect
import requests




def test_root():
    response = requests.get("http://localhost:8000/")
    assert response.status_code == 200

def test_homepage_load():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto("http://localhost:8000/login")
        expect(page).to_have_title("Login")
        browser.close()

def test_add_to_cart():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto("http://localhost:8000/catalog")
        assert page.is_visible(".add-to-cart-btn")
        page.click(".add-to-cart-btn")
        page.wait_for_timeout(1000)

        nav_text = page.inner_text("nav")
        print("NAV TEXT:", nav_text)
        assert "Cart" in nav_text

        browser.close()