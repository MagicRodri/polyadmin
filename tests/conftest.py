import jinja2
import pytest

from polyadmin.core.csrf import CSRF_COOKIE_NAME, CSRF_HEADER_NAME, new_csrf_token

UNRENDERED_MARKERS = ("{{", "{%")


@pytest.fixture(autouse=True)
def no_unrendered_template_syntax(monkeypatch):
    leaks = []
    original = jinja2.Template.render

    def render(self, *args, **kwargs):
        html = original(self, *args, **kwargs)
        leaks.extend(f"{self.name}: {marker!r}" for marker in UNRENDERED_MARKERS if marker in html)
        return html

    monkeypatch.setattr(jinja2.Template, "render", render)
    yield
    assert not leaks, f"unrendered Jinja syntax reached the output: {leaks}"


def csrf(client):
    token = new_csrf_token()
    client.cookies.set(CSRF_COOKIE_NAME, token)
    return {CSRF_HEADER_NAME: token}
