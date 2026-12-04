import pytest

from polyadmin.core.login import safe_next_url


@pytest.mark.parametrize(
    "next_url",
    [
        "https://evil.example/phish",
        "http://evil.example",
        "//evil.example/phish",
        "/\\evil.example",
        "\\\\evil.example",
        "/admin\\..\\..\\evil",
        "/etc/passwd",
        "/other/app",
        "/adminutes/secrets",
        "",
        None,
        "relative/path",
    ],
)
def test_safe_next_url_rejects_off_site_destinations(next_url):
    assert safe_next_url(next_url, "/admin") == "/admin"


@pytest.mark.parametrize(
    "next_url",
    [
        "/admin",
        "/admin/users",
        "/admin/users/7/edit",
        "/admin/users?page=3&sort=email",
    ],
)
def test_safe_next_url_keeps_destinations_inside_the_admin(next_url):
    assert safe_next_url(next_url, "/admin") == next_url


def test_safe_next_url_at_root_still_rejects_off_site():
    assert safe_next_url("/users", "/") == "/users"
    assert safe_next_url("//evil.example", "/") == "/"


def test_safe_next_url_ignores_a_trailing_slash_on_base_path():
    assert safe_next_url("/admin/users", "/admin/") == "/admin/users"
