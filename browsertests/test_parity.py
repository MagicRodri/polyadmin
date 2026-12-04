import re
import uuid

from conftest import ADMIN_URL
from playwright.sync_api import expect

NAME_FIELD = "#field-name"


def create_organization(page, name):
    page.goto(f"{ADMIN_URL}/organizations/create")
    page.fill(NAME_FIELD, name)
    page.click("button[type=submit][form=resource-form]")
    expect(page).not_to_have_url(re.compile(r"/organizations/create$"))


def test_editing_from_a_filtered_list_returns_to_it(admin_page):
    name = f"Filtered {uuid.uuid4().hex[:8]}"
    create_organization(admin_page, name)

    admin_page.goto(f"{ADMIN_URL}/organizations?search={name}")
    expect(admin_page.locator("table tbody tr")).to_have_count(1)
    admin_page.locator("table tbody tr").first.get_by_role("button", name="Open menu").click()
    admin_page.get_by_role("menuitem", name="Edit").click()

    admin_page.fill(NAME_FIELD, f"{name} renamed")
    admin_page.click("button[type=submit][form=resource-form]")

    admin_page.locator("nav[aria-label='Breadcrumb']").get_by_role("link", name="Organization").click()
    expect(admin_page).to_have_url(re.compile(r"search=Filtered"))
    expect(admin_page.locator("table tbody tr")).to_have_count(1)


def test_save_as_new_clones_a_record(admin_page):
    name = f"Clonable {uuid.uuid4().hex[:8]}"
    create_organization(admin_page, name)

    admin_page.goto(f"{ADMIN_URL}/organizations?search={name}")
    admin_page.locator("table tbody tr").first.get_by_role("button", name="Open menu").click()
    admin_page.get_by_role("menuitem", name="Edit").click()

    admin_page.fill(NAME_FIELD, f"{name} copy")
    admin_page.get_by_role("button", name="Save as new").click()
    # Waited for, or the goto below aborts the save's navigation.
    expect(admin_page).to_have_url(re.compile(r"/organizations/\d+(?:\?|$)"))

    admin_page.goto(f"{ADMIN_URL}/organizations?search={name}")
    expect(admin_page.locator("table tbody tr")).to_have_count(2)


def test_the_date_filter_narrows_the_list(admin_page):
    admin_page.goto(f"{ADMIN_URL}/organizations")
    admin_page.get_by_role("button", name="Filters").click()
    panel = admin_page.get_by_role("dialog") if admin_page.get_by_role("dialog").count() else admin_page
    expect(panel.get_by_text("Any date").first).to_be_visible()

    before = admin_page.locator("table tbody tr").count()
    panel.get_by_role("link", name="This year").first.click()
    # Python percent-encodes the filter key; the Go suite expects literal brackets.
    expect(admin_page).to_have_url(re.compile(r"filter%5Bfounded%5D=year"))
    assert admin_page.locator("table tbody tr").count() < before

    expect(admin_page.locator("nav[aria-label='All dates']")).to_have_count(0)


def test_a_list_cell_links_to_its_record(admin_page):
    admin_page.goto(f"{ADMIN_URL}/organizations")
    admin_page.get_by_role("link", name="Acme Corp").first.click()
    expect(admin_page).to_have_url(re.compile(r"/organizations/1"))
    expect(admin_page.get_by_text("Acme Corp").first).to_be_visible()
