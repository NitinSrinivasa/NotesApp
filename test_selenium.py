"""Selenium browser UI checks using a tiny mocked REST API (no MySQL needed).

Start React with `npm start` in notes-frontend before running these tests.
Install: pip install pytest selenium
Run: pytest -v test_selenium.py
"""

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

FRONTEND_URL = os.getenv("NOTES_FRONTEND_URL", "http://localhost:3000")


class MockNotesHandler(BaseHTTPRequestHandler):
    notes = []

    def _respond(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._respond(200, {})

    def do_GET(self):
        path = self.path.rstrip("/")
        if path == "/users/by-username/nitin":
            self._respond(200, {"id": 1, "username": "nitin", "email": "nitin@example.com"})
        elif path == "/users/1/notes":
            self._respond(200, self.notes)
        else:
            self._respond(404, {"detail": "Not found"})

    def log_message(self, *_args):
        pass


@pytest.fixture(scope="module")
def mock_api():
    # React's API client is expected to point at http://localhost:8000.
    # Shut down any running FastAPI service on that port before these tests.
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8000), MockNotesHandler)
    except OSError as exc:
        pytest.fail(f"Cannot start mock API on port 8000. Stop the backend first: {exc}")
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        yield
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)


@pytest.fixture
def driver(mock_api):
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    browser = webdriver.Chrome(options=options)
    try:
        yield browser
    finally:
        browser.quit()


def search_notes(driver):
    driver.get(FRONTEND_URL)
    wait = WebDriverWait(driver, 15)
    username = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, 'input[placeholder="Enter username"]')))
    username.send_keys("nitin")
    wait.until(EC.element_to_be_clickable((By.XPATH, '//button[normalize-space()="Get Notes"]'))).click()
    return wait


def test_selenium_displays_one_note(driver):
    MockNotesHandler.notes = [
        {"id": 1, "title": "Disney Prep", "content": "Practice API and UI testing", "user_id": 1}
    ]
    wait = search_notes(driver)
    wait.until(EC.visibility_of_element_located((By.XPATH, '//*[text()="Disney Prep"]')))
    assert "Practice API and UI testing" in driver.page_source


def test_selenium_displays_multiple_notes(driver):
    MockNotesHandler.notes = [
        {"id": 1, "title": "API Testing", "content": "FastAPI TestClient", "user_id": 1},
        {"id": 2, "title": "UI Testing", "content": "Selenium browser automation", "user_id": 1},
    ]
    wait = search_notes(driver)
    wait.until(EC.visibility_of_element_located((By.XPATH, '//*[text()="API Testing"]')))
    wait.until(EC.visibility_of_element_located((By.XPATH, '//*[text()="UI Testing"]')))
    assert "FastAPI TestClient" in driver.page_source
    assert "Selenium browser automation" in driver.page_source
