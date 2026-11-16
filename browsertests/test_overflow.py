from conftest import ADMIN_URL

TOPMOST_AT_CENTER = """el => {
  const r = el.getBoundingClientRect();
  const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return hit === el || el.contains(hit);
}"""


def _assert_reachable(page, locator):
    viewport = page.viewport_size
    for i in range(locator.count()):
        item = locator.nth(i)
        box = item.bounding_box()
        assert box is not None
        assert box["x"] >= 0 and box["x"] + box["width"] <= viewport["width"]
        assert box["y"] >= 0 and box["y"] + box["height"] <= viewport["height"]
        assert item.evaluate(TOPMOST_AT_CENTER), item.inner_text()


def test_row_menu_is_reachable_with_a_single_row(admin_page):
    page = admin_page
    page.goto(f"{ADMIN_URL}/users?search=admin@example.com")
    rows = page.locator("#resource-list tbody tr")
    assert rows.count() == 1
    rows.first.get_by_role("button", name="Open menu").click()
    items = page.locator("[role=menu]:visible [role=menuitem]")
    items.first.wait_for()
    assert items.count() >= 2
    _assert_reachable(page, items)


def test_sort_menu_is_reachable_with_a_single_row(admin_page):
    page = admin_page
    page.goto(f"{ADMIN_URL}/users?search=admin@example.com")
    page.locator("#resource-list thead button[aria-haspopup=menu]").first.click()
    items = page.locator("[role=menu]:visible [role=menuitem]")
    items.first.wait_for()
    _assert_reachable(page, items)


def test_many_detail_actions_stay_on_screen(admin_page):
    page = admin_page
    for width in (1440, 800):
        page.set_viewport_size({"width": width, "height": 900})
        page.goto(f"{ADMIN_URL}/users")
        page.locator("#resource-list tbody tr a").first.click()
        page.wait_for_url("**/users/*")
        page.evaluate(
            """() => {
              const form = document.querySelector('form[action*="/actions/"]');
              for (let i = 0; i < 8; i++) {
                const clone = form.cloneNode(true);
                clone.querySelector('button').textContent = 'Some long action ' + i;
                form.parentNode.appendChild(clone);
              }
            }"""
        )
        _assert_reachable(page, page.locator('form[action*="/actions/"] button'))
