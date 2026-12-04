import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from polyadmin.core.admin import Admin
from polyadmin.core.dashboard import Dashboard
from polyadmin.contrib.fastapi.router import create_router
from tests.core.test_model_admin import InMemoryUserAdmin


@pytest.fixture
def page():
    admin = Admin(model_admins=[InMemoryUserAdmin()], dashboard=Dashboard())
    app = FastAPI()
    app.include_router(create_router(admin, base_path="/admin"), prefix="/admin")
    return TestClient(app).get("/admin").text


@pytest.mark.parametrize(
    "token",
    [
        "--background: 0 0% 100%;",
        "--muted-foreground: 240 3.8% 46.1%;",
        "--radius: 0.5rem;",
        "--chart-1:",
        "--chart-6:",
        ".dark {",
        "--background: 240 10% 3.9%;",
    ],
)
def test_layout_emits_theme_tokens(page, token):
    assert token in page


@pytest.mark.parametrize(
    "fragment",
    [
        'darkMode: "class"',
        "hsl(var(--border) / <alpha-value>)",
        "hsl(var(--primary) / <alpha-value>)",
        "hsl(var(--chart-1) / <alpha-value>)",
        "var(--radius)",
    ],
)
def test_layout_configures_tailwind_for_tokens_and_dark_mode(page, fragment):
    assert fragment in page


def test_cdn_script_precedes_tailwind_config(page):
    # The CDN script defines the `tailwind` global, so it must load before tailwind.config is assigned.
    assert page.index("cdn.tailwindcss.com") < page.index("tailwind.config")


def test_layout_resolves_theme_before_paint(page):
    assert 'localStorage.getItem("polyadmin-theme")' in page
    assert 'classList.toggle("dark", dark)' in page
    assert page.index('localStorage.getItem("polyadmin-theme")') < page.index("<body")


@pytest.mark.parametrize(
    "plugin", ["@alpinejs/focus", "@alpinejs/collapse", "@alpinejs/anchor"]
)
def test_layout_loads_alpine_plugins_before_alpine_core(page, plugin):
    # Alpine registers only the directives whose plugins loaded before core initialises.
    assert page.index(plugin) < page.index("unpkg.com/alpinejs@")


def test_layout_uses_token_classes_not_literal_palette(page):
    assert "bg-background" in page
    assert "text-foreground" in page
    for banned in ("bg-neutral-", "text-neutral-", "border-neutral-", "bg-gray-"):
        assert banned not in page, f"rendered page still uses {banned}"


def test_layout_renders_theme_toggle(page):
    assert "$store.theme.toggle()" in page
    assert 'Alpine.store("theme"' in page
    assert 'aria-label="Toggle dark mode"' in page


def test_donut_slices_use_chart_tokens():
    from polyadmin.core.widget import Donut

    admin = Admin(
        model_admins=[InMemoryUserAdmin()],
        dashboard=Dashboard(widgets=[Donut("Devices", series=[("Desktop", 60), ("Mobile", 40)])]),
    )
    app = FastAPI()
    app.include_router(create_router(admin, base_path="/admin"), prefix="/admin")
    page = TestClient(app).get("/admin").text

    assert "bg-chart-1" in page
    assert "text-chart-1" in page
    for banned in ("bg-blue-500", "text-blue-500", "bg-violet-500"):
        assert banned not in page, f"Donut still uses the literal palette {banned}"
