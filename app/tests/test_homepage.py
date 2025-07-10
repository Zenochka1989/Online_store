import pytest
from playwright.sync_api import sync_playwright, expect
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_root():
    response = client.get("/")
    assert response.status_code == 200

def test_homepage_load():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto("http://localhost:8000/login")
        expect(page).to_have_title("Вход")  # ✔️ теперь работает корректно
        browser.close()

def test_add_to_cart():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto("http://localhost:8000/catalog")  # или /base, если это верный путь

        assert page.is_visible("text=В корзину")
        page.click("text=В корзину")
        page.wait_for_timeout(1000)  # временно, пока не заменим на более надёжное ожидание

        nav_text = page.inner_text("nav")
        print("NAV TEXT:", nav_text)
        assert "Корзина" in nav_text

        browser.close()