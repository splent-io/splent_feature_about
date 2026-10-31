"""A section's stored HTML reaches the page cleaned, and its title stays data.

The About page printed each section's content with | safe, so anyone who
could edit a section could put a script on the public page. It now goes
through the framework's rich_text filter, which keeps the formatting an
editor writes and drops scripts, event handlers and javascript: links.

The delete button in the panel wrote the section's title inside its inline
confirm(), so a title with a quote ended the script's string and the rest of
the title ran as script. The title now travels in a data attribute the
confirm reads.
"""

from html.parser import HTMLParser

import pytest

from splent_framework.db import db
from splent_io.splent_feature_about.models import AboutSection
from splent_io.splent_feature_auth.repositories import UserRepository

# Ordinary formatting, then the three ways a stored body could run a script.
# Each hostile part carries a marker the page must not show.
BODY = (
    "<p>Plain <strong>bold</strong> and <em>italic</em> text with "
    '<a href="https://example.org/docs">a link</a>.</p>'
    "<ul><li>One item</li></ul>"
    '<script>document.title = "stored-script"</script>'
    '<img src="/static/photo.png" alt="A photo" '
    "onerror=\"alert('stored-onerror')\">"
    "<a href=\"javascript:alert('stored-js-link')\">A bad link</a>"
)

# What the cleaned body keeps, as the page writes it.
KEPT = (
    "<strong>bold</strong>",
    "<em>italic</em>",
    'href="https://example.org/docs"',
    "<li>One item</li>",
    'src="/static/photo.png"',
    "A bad link",
)

DROPPED = ("stored-script", "stored-onerror", "stored-js-link")

# A title that would end a single or a double quoted string, and the form.
TITLE = "Who we \"are\" and what's ours </form><script>alert('title')</script>"


class _Forms(HTMLParser):
    """The attributes of every form on a page, decoded as a browser does."""

    def __init__(self):
        super().__init__()
        self.forms = []

    def handle_starttag(self, tag, attrs):
        if tag == "form":
            self.forms.append(dict(attrs))


def _form(html, action):
    parser = _Forms()
    parser.feed(html)
    return next(form for form in parser.forms if form.get("action") == action)


@pytest.fixture(autouse=True)
def _own_gate(no_access_policies):
    """The panel's own roles decide, with no access policy."""


def _section(test_client, title="Who we are", content=BODY):
    with test_client.application.app_context():
        section = AboutSection(
            slug="who-we-are", title=title, content=content, order=1, published=True
        )
        db.session.add(section)
        db.session.commit()
        return section.id


def _sign_in_as_admin(test_client):
    with test_client.application.app_context():
        user = UserRepository().create(
            email="stored-html-about@example.com",
            password="analytical",
            active=True,
            role="admin",
        )
        user_id = user.id
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


def test_the_public_page_cleans_the_stored_content(test_client):
    _section(test_client)
    response = test_client.get("/about")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    for kept in KEPT:
        assert kept in html
    for marker in DROPPED:
        assert marker not in html


def test_the_delete_confirm_reads_a_quoted_title_as_data(test_client):
    section_id = _section(test_client, title=TITLE, content="<p>Intro</p>")
    _sign_in_as_admin(test_client)
    response = test_client.get("/admin/about")
    assert response.status_code == 200
    form = _form(response.get_data(as_text=True), f"/admin/about/{section_id}/delete")
    # The framework's data-confirm asks, with no inline script a CSP would
    # block, and the title is the question's text, never markup.
    assert "onsubmit" not in form
    assert form["data-confirm"] == f"Remove {TITLE}?"
