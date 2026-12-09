import re
from playwright.sync_api import Page, expect

FRONTEND_URL = "http://localhost:3000"


def test_notes_viewer_displays_note(page: Page):
    page.route(
        re.compile(r".*/users/by-username/nitin$"),
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body='{"id":1,"username":"nitin","email":"nitinsrinivasa@example.com"}',
        ),
    )

    page.route(
        re.compile(r".*/users/1/notes/?$"),
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body='[{"id":1,"title":"Disney Prep","content":"Practice API and UI testing","user_id":1}]',
        ),
    )

    page.goto(FRONTEND_URL)

    page.get_by_placeholder("Enter username").fill("nitin")
    page.get_by_role("button", name="Get Notes").click()

    expect(page.get_by_text("Disney Prep")).to_be_visible()
    expect(page.get_by_text("Practice API and UI testing")).to_be_visible()


def test_notes_viewer_displays_multiple_notes(page: Page):
    page.route(
        re.compile(r".*/users/by-username/nitin$"),
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body='{"id":1,"username":"nitin","email":"nitinsrinivasa@example.com"}',
        ),
    )

    page.route(
        re.compile(r".*/users/1/notes/?$"),
        lambda route: route.fulfill(
            status=200,
            content_type="application/json",
            body=(
                '[{"id":1,"title":"API Testing","content":"FastAPI TestClient","user_id":1},'
                '{"id":2,"title":"UI Testing","content":"Playwright browser automation","user_id":1}]'
            ),
        ),
    )

    page.goto(FRONTEND_URL)

    page.get_by_placeholder("Enter username").fill("nitin")
    page.get_by_role("button", name="Get Notes").click()

    expect(page.get_by_text("API Testing")).to_be_visible()
    expect(page.get_by_text("FastAPI TestClient")).to_be_visible()
    expect(page.get_by_text("UI Testing")).to_be_visible()
    expect(page.get_by_text("Playwright browser automation")).to_be_visible()
