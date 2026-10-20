"""Only the panel's accounts edit the About page.

The admin screens only asked for a login, so any registered account could
add, change, reorder and delete the sections, and the sidebar offered the
link to everyone. The public /about page stays open to everyone.
"""

import re

import pytest

from splent_framework.db import db
from splent_io.splent_feature_about.models import AboutSection
from splent_io.splent_feature_auth.repositories import UserRepository

# Every admin view, as (method, path, form, what an allowed account gets).
# The paths take the id of the first section _content() creates.
ADMIN_ENDPOINTS = [
    ("GET", "/admin/about", None, 200),
    ("GET", "/admin/about/new", None, 200),
    ("POST", "/admin/about/new", {"title": "Another"}, 302),
    ("GET", "/admin/about/{section_id}/edit", None, 200),
    ("POST", "/admin/about/{section_id}/edit", {"title": "Renamed"}, 302),
    ("POST", "/admin/about/{section_id}/move", {"direction": "down"}, 302),
    ("POST", "/admin/about/{section_id}/delete", {}, 302),
]

ALLOWED_ROLES = ("admin", "staff")


def _endpoint_id(endpoint):
    method, path, _form, _status = endpoint
    return f"{method} {path}"


def _account(test_client, email, role):
    with test_client.application.app_context():
        user = UserRepository().create(
            email=email, password="analytical", active=True, role=role
        )
        return user.id


def _sign_in(test_client, role):
    user_id = _account(test_client, f"{role}-about@example.com", role)
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


def _content(test_client):
    """Two published sections, and the id the routes take."""
    with test_client.application.app_context():
        first = AboutSection(slug="who-we-are", title="Who we are", order=1)
        second = AboutSection(slug="our-values", title="Our values", order=2)
        db.session.add_all([first, second])
        db.session.commit()
        return {"section_id": first.id}


def _state(test_client):
    """Everything the admin views can change, to compare before and after."""
    with test_client.application.app_context():
        db.session.expire_all()
        return sorted(
            (s.id, s.title, s.order, s.published) for s in AboutSection.query.all()
        )


def _request(test_client, endpoint, ids):
    method, path, form, _status = endpoint
    url = path.format(**ids)
    if method == "GET":
        return test_client.get(url)
    return test_client.post(url, data=form or {})


def test_every_admin_route_is_checked(test_client):
    """A new admin route has to join ADMIN_ENDPOINTS, so its gate is tested."""
    routes = set()
    for rule in test_client.application.url_map.iter_rules():
        if rule.endpoint.startswith("about.") and rule.rule.startswith("/admin"):
            for method in rule.methods - {"HEAD", "OPTIONS"}:
                routes.add((method, rule.rule))
    checked = {
        (method, re.sub(r"\{(\w+)\}", r"<int:\1>", path))
        for method, path, _form, _status in ADMIN_ENDPOINTS
    }
    assert routes == checked


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_endpoint_id)
def test_anonymous_is_sent_to_log_in(test_client, endpoint):
    ids = _content(test_client)
    before = _state(test_client)
    response = _request(test_client, endpoint, ids)
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
    assert _state(test_client) == before


@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_endpoint_id)
def test_a_plain_account_is_refused(test_client, endpoint):
    ids = _content(test_client)
    _sign_in(test_client, "user")
    before = _state(test_client)
    response = _request(test_client, endpoint, ids)
    assert response.status_code == 403
    assert _state(test_client) == before


@pytest.mark.parametrize("role", ALLOWED_ROLES)
@pytest.mark.parametrize("endpoint", ADMIN_ENDPOINTS, ids=_endpoint_id)
def test_the_panel_roles_get_in(test_client, endpoint, role):
    ids = _content(test_client)
    _sign_in(test_client, role)
    before = _state(test_client)
    response = _request(test_client, endpoint, ids)
    assert response.status_code == endpoint[3]
    if endpoint[0] == "POST":
        assert "/login" not in response.headers.get("Location", "")
        assert _state(test_client) != before


def test_a_plain_account_still_reads_the_public_page(test_client):
    _content(test_client)
    _sign_in(test_client, "user")
    response = test_client.get("/about")
    assert response.status_code == 200
    assert b"Who we are" in response.data


def _sidebar_link_for(test_client, role):
    from flask_login import login_user

    from splent_io.splent_feature_about.hooks import about_admin_link
    from splent_io.splent_feature_auth.models import User

    user_id = _account(test_client, f"sidebar-{role}-about@example.com", role)
    with test_client.application.test_request_context():
        login_user(db.session.get(User, user_id))
        return about_admin_link()


def test_the_sidebar_link_is_hidden_from_a_plain_account(test_client):
    assert _sidebar_link_for(test_client, "user") == ""


@pytest.mark.parametrize("role", ALLOWED_ROLES)
def test_the_sidebar_link_is_shown_to_the_panel_roles(test_client, role):
    assert "/admin/about" in _sidebar_link_for(test_client, role)
