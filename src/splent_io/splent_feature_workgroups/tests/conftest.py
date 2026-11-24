from splent_framework.fixtures.fixtures import *  # noqa: F401,F403

import pytest

from splent_framework.db import db
from splent_io.splent_feature_auth.models import User


@pytest.fixture(autouse=True)
def in_english(test_app, monkeypatch):
    """These tests read the pages in English, the language they are written
    in, whatever language the product under test serves by default."""
    supported = test_app.config.get("BABEL_SUPPORTED_LOCALES") or ["en"]
    if isinstance(supported, str):
        supported = [code.strip() for code in supported.split(",") if code.strip()]
    if "en" not in supported:
        supported = [*supported, "en"]
    monkeypatch.setitem(test_app.config, "BABEL_SUPPORTED_LOCALES", list(supported))
    monkeypatch.setitem(test_app.config, "BABEL_DEFAULT_LOCALE", "en")


@pytest.fixture
def people(test_client):
    """Make accounts: people("ada@us.es", boss=("boss@us.es", "admin")) →
    {email: id}. Every password is test1234."""

    def make(*emails, **roles):
        ids = {}
        with test_client.application.app_context():
            pairs = [(e, "user") for e in emails] + list(roles.values())
            for email, role in pairs:
                user = User(email=email, active=True, role=role)
                user.set_password("test1234")
                db.session.add(user)
                db.session.commit()
                ids[email] = user.id
        return ids

    return make
