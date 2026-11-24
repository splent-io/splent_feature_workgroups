"""Workgroups: an administrator makes them, their leads add and take out
people, everyone sees their own, and other features hang sections on them."""

import pytest
from markupsafe import Markup

from splent_framework.db import db
from splent_framework.helpers.test_helpers_auth import login
from splent_io.splent_feature_workgroups import services
from splent_io.splent_feature_workgroups.models import (
    LEAD,
    MEMBER,
    Workgroup,
    WorkgroupMember,
)
from splent_io.splent_feature_workgroups.services import (
    WorkgroupsService,
    register_group_section,
    remove_group_section,
    slug_from,
)
from splent_io.splent_feature_workgroups.signals import member_added, member_removed

BOSS = ("boss@us.es", "admin")


def _as(client, email):
    client.get("/logout")
    login(client, email, "test1234")


def _create(client, name="Computational pathology", slug="cpath", lead="jorge@us.es"):
    return client.post(
        "/admin/workgroups",
        data={"name": name, "slug": slug, "description": "Slides.", "lead": lead},
    )


def _group(client, slug="cpath"):
    with client.application.app_context():
        g = Workgroup.query.filter_by(slug=slug).first()
        if g is None:
            return None
        return {
            "name": g.name,
            "people": sorted((m.user.email, m.role) for m in g.memberships),
        }


def _html(response):
    return response.get_data(as_text=True)


# -- making groups --------------------------------------------------------------


def test_an_administrator_makes_a_group_with_its_lead(test_client, people):
    people("jorge@us.es", boss=BOSS)
    _as(test_client, "boss@us.es")
    response = _create(test_client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/workgroups/cpath")
    assert _group(test_client) == {
        "name": "Computational pathology",
        "people": [("jorge@us.es", LEAD)],
    }


def test_without_a_lead_the_administrator_leads_it(test_client, people):
    people(boss=BOSS)
    _as(test_client, "boss@us.es")
    _create(test_client, lead="")
    assert _group(test_client)["people"] == [("boss@us.es", LEAD)]


def test_a_short_name_in_capitals_is_written_in_lower_case(test_client, people):
    people(boss=BOSS)
    _as(test_client, "boss@us.es")
    assert _create(test_client, slug="CPath", lead="").status_code == 302
    assert _group(test_client, "cpath") is not None


def test_the_short_name_comes_from_the_name_when_left_empty(test_client, people):
    people(boss=BOSS)
    _as(test_client, "boss@us.es")
    _create(test_client, name="Patología computacional", slug="", lead="")
    assert _group(test_client, "patologia-computacional") is not None
    assert slug_from("  Señales & Imágen 3D ") == "senales-imagen-3d"


@pytest.mark.parametrize(
    "slug, reason",
    [
        ("c path", "lower case letters"),
        ("c", "lower case letters"),
        ("-cpath", "lower case letters"),
        ("c--path", "lower case letters"),
        ("../etc", "lower case letters"),
    ],
)
def test_a_bad_short_name_is_refused(test_client, people, slug, reason):
    people(boss=BOSS)
    _as(test_client, "boss@us.es")
    response = _create(test_client, slug=slug, lead="")
    assert response.status_code == 400
    assert reason in _html(response)
    with test_client.application.app_context():
        assert Workgroup.query.count() == 0


def test_two_groups_never_share_a_short_name(test_client, people):
    people(boss=BOSS)
    _as(test_client, "boss@us.es")
    _create(test_client, lead="")
    response = _create(test_client, name="Other", lead="")
    assert response.status_code == 400
    assert "There is a group called cpath already." in _html(response)


def test_a_lead_without_an_account_is_refused(test_client, people):
    people(boss=BOSS)
    _as(test_client, "boss@us.es")
    response = _create(test_client, lead="nobody@us.es")
    assert response.status_code == 400
    assert "Nobody has an account with nobody@us.es." in _html(response)
    assert _group(test_client) is None


def test_the_administrators_list_is_for_administrators(test_client, people):
    people("ada@us.es")
    _as(test_client, "ada@us.es")
    assert test_client.get("/admin/workgroups").status_code in (302, 403)
    assert _create(test_client, lead="").status_code in (302, 403)
    assert _group(test_client) is None


def _make(client, name="Computational pathology", slug="cpath"):
    return client.post(
        "/workgroups/new", data={"name": name, "slug": slug, "description": "Slides."}
    )


def test_anyone_makes_a_group_and_leads_it(test_client, people):
    people("ada@us.es")
    _as(test_client, "ada@us.es")
    assert 'href="/workgroups/new"' in _html(test_client.get("/workgroups"))
    response = _make(test_client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/workgroups/cpath")
    assert _group(test_client)["people"] == [("ada@us.es", LEAD)]
    page = _html(test_client.get("/workgroups/cpath"))
    assert "Add someone" in page and "Delete group" in page


def test_a_group_made_by_hand_says_what_is_wrong(test_client, people):
    people("ada@us.es")
    _as(test_client, "ada@us.es")
    response = _make(test_client, slug="no good")
    assert response.status_code == 400
    assert "lower case letters" in _html(response)
    assert 'value="Computational pathology"' in _html(response)


def test_the_product_can_leave_making_groups_to_administrators(
    test_client, people, test_app, monkeypatch
):
    monkeypatch.setitem(test_app.config, "WORKGROUPS_CREATORS", "admins")
    people("ada@us.es", boss=BOSS)
    _as(test_client, "ada@us.es")
    assert 'href="/workgroups/new"' not in _html(test_client.get("/workgroups"))
    assert test_client.get("/workgroups/new").status_code == 403
    assert _make(test_client).status_code == 403
    _as(test_client, "boss@us.es")
    assert _make(test_client).status_code == 302


def test_the_lead_who_deletes_goes_back_to_my_groups(test_client, people):
    people("ada@us.es")
    _as(test_client, "ada@us.es")
    _make(test_client)
    response = test_client.post("/workgroups/cpath/delete")
    assert response.headers["Location"].endswith("/workgroups")
    assert _group(test_client) is None


# -- seeing them ----------------------------------------------------------------


def _cpath(client, people, *members):
    """cpath, led by jorge@us.es, with ``members``."""
    ids = people("jorge@us.es", *members, boss=BOSS)
    _as(client, "boss@us.es")
    _create(client)
    for email in members:
        client.post("/workgroups/cpath/members", data={"email": email})
    return ids


def test_my_groups_lists_mine_only(test_client, people):
    _cpath(test_client, people, "ada@us.es")
    people("eve@us.es")
    _as(test_client, "ada@us.es")
    html = _html(test_client.get("/workgroups"))
    assert "Computational pathology" in html and 'href="/workgroups/cpath"' in html
    assert "2 people" in html
    _as(test_client, "eve@us.es")
    assert "You are in no group yet." in _html(test_client.get("/workgroups"))


def test_a_group_page_is_for_its_people_and_the_administrators(test_client, people):
    _cpath(test_client, people, "ada@us.es")
    people("eve@us.es")
    _as(test_client, "ada@us.es")
    html = _html(test_client.get("/workgroups/cpath"))
    assert "jorge@us.es" in html and "ada@us.es" in html
    assert "Add someone" not in html  # a member does not manage it
    _as(test_client, "eve@us.es")
    assert test_client.get("/workgroups/cpath").status_code == 404
    assert test_client.get("/workgroups/nope").status_code == 404
    _as(test_client, "boss@us.es")
    assert "Add someone" in _html(test_client.get("/workgroups/cpath"))


def test_pages_need_an_account(test_client):
    for path in ("/workgroups", "/workgroups/cpath", "/admin/workgroups"):
        assert test_client.get(path).status_code in (302, 401), path


# -- people ---------------------------------------------------------------------


def test_the_lead_adds_people_by_their_address(test_client, people):
    _cpath(test_client, people)
    people("ada@us.es", "bea@us.es")
    _as(test_client, "jorge@us.es")
    response = test_client.post(
        "/workgroups/cpath/members", data={"email": "ADA@us.es "}, follow_redirects=True
    )
    assert "ada@us.es is in Computational pathology now." in _html(response)
    test_client.post(
        "/workgroups/cpath/members", data={"email": "bea@us.es", "role": LEAD}
    )
    assert _group(test_client)["people"] == [
        ("ada@us.es", MEMBER),
        ("bea@us.es", LEAD),
        ("jorge@us.es", LEAD),
    ]


@pytest.mark.parametrize(
    "email, reason",
    [
        ("nobody@us.es", "Nobody has an account with nobody@us.es."),
        ("", "Write the address of their account."),
        ("jorge@us.es", "jorge@us.es is already in the group."),
    ],
)
def test_who_cannot_be_added_says_why(test_client, people, email, reason):
    _cpath(test_client, people)
    _as(test_client, "jorge@us.es")
    response = test_client.post(
        "/workgroups/cpath/members", data={"email": email}, follow_redirects=True
    )
    assert reason in _html(response)
    assert _group(test_client)["people"] == [("jorge@us.es", LEAD)]


def test_members_do_not_add_or_take_out_people(test_client, people):
    ids = _cpath(test_client, people, "ada@us.es")
    people("eve@us.es")
    _as(test_client, "ada@us.es")
    assert (
        test_client.post(
            "/workgroups/cpath/members", data={"email": "eve@us.es"}
        ).status_code
        == 403
    )
    jorge = ids["jorge@us.es"]
    assert (
        test_client.post(f"/workgroups/cpath/members/{jorge}/remove").status_code == 403
    )
    assert (
        test_client.post(
            f"/workgroups/cpath/members/{jorge}/role", data={"role": MEMBER}
        ).status_code
        == 403
    )
    assert len(_group(test_client)["people"]) == 2


def test_the_lead_takes_people_out_and_anyone_can_leave(test_client, people):
    ids = _cpath(test_client, people, "ada@us.es", "bea@us.es")
    _as(test_client, "jorge@us.es")
    test_client.post(f"/workgroups/cpath/members/{ids['ada@us.es']}/remove")
    _as(test_client, "bea@us.es")
    response = test_client.post(f"/workgroups/cpath/members/{ids['bea@us.es']}/remove")
    assert response.headers["Location"].endswith("/workgroups")
    assert _group(test_client)["people"] == [("jorge@us.es", LEAD)]


def test_a_group_never_runs_out_of_leads(test_client, people):
    ids = _cpath(test_client, people, "ada@us.es")
    jorge = ids["jorge@us.es"]
    _as(test_client, "jorge@us.es")
    left = test_client.post(
        f"/workgroups/cpath/members/{jorge}/remove", follow_redirects=True
    )
    assert "left without a lead" in _html(left)
    demoted = test_client.post(
        f"/workgroups/cpath/members/{jorge}/role",
        data={"role": MEMBER},
        follow_redirects=True,
    )
    assert "left without a lead" in _html(demoted)
    # With another lead, the first may step down.
    test_client.post(
        f"/workgroups/cpath/members/{ids['ada@us.es']}/role", data={"role": LEAD}
    )
    test_client.post(f"/workgroups/cpath/members/{jorge}/role", data={"role": MEMBER})
    assert _group(test_client)["people"] == [
        ("ada@us.es", LEAD),
        ("jorge@us.es", MEMBER),
    ]


def test_the_lead_and_the_administrator_edit_and_delete_a_group(test_client, people):
    _cpath(test_client, people, "ada@us.es")
    _as(test_client, "ada@us.es")  # a member does not
    assert (
        test_client.post("/workgroups/cpath/edit", data={"name": "X"}).status_code
        == 403
    )
    assert test_client.post("/workgroups/cpath/delete").status_code == 403
    assert _group(test_client)["name"] == "Computational pathology"
    _as(test_client, "jorge@us.es")
    test_client.post(
        "/workgroups/cpath/edit", data={"name": "CPath", "description": "WSI"}
    )
    assert _group(test_client)["name"] == "CPath"
    _as(test_client, "boss@us.es")
    response = test_client.post("/workgroups/cpath/delete")
    assert response.headers["Location"].endswith("/admin/workgroups")
    assert _group(test_client) is None
    with test_client.application.app_context():
        assert WorkgroupMember.query.count() == 0


# -- for other features ---------------------------------------------------------


def test_other_features_hang_sections_on_a_group(test_client, people):
    _cpath(test_client, people, "ada@us.es")

    def data(group, viewer):
        return Markup("<section id='cpath-data'>%s for %s</section>") % (
            group.slug,
            viewer.email,
        )

    def broken(group, viewer):
        raise RuntimeError("boom")

    def nothing(group, viewer):
        return None

    def plain(group, viewer):
        return "<p id='plain-section'>a template's output</p>"

    for render in (broken, nothing, data, plain):
        register_group_section(render)
    try:
        _as(test_client, "ada@us.es")
        response = test_client.get("/workgroups/cpath")
        assert response.status_code == 200
        assert "<section id='cpath-data'>cpath for ada@us.es</section>" in _html(
            response
        )
    finally:
        for render in (broken, nothing, data, plain):
            remove_group_section(render)
    assert all(r is not data for _o, r in services._sections)


def test_groups_of_says_whom_a_group_has_and_the_signals_tell(test_client, people):
    heard = []

    def added(sender, workgroup, user, role, **kwargs):
        heard.append(("added", workgroup.slug, user.email, role))

    def removed(sender, workgroup, user, **kwargs):
        heard.append(("removed", workgroup.slug, user.email))

    member_added.connect(added)
    member_removed.connect(removed)
    try:
        ids = _cpath(test_client, people, "ada@us.es")
        _as(test_client, "jorge@us.es")
        test_client.post(f"/workgroups/cpath/members/{ids['ada@us.es']}/remove")
    finally:
        member_added.disconnect(added)
        member_removed.disconnect(removed)
    assert heard == [
        ("added", "cpath", "jorge@us.es", LEAD),
        ("added", "cpath", "ada@us.es", MEMBER),
        ("removed", "cpath", "ada@us.es"),
    ]
    with test_client.application.app_context():
        from splent_io.splent_feature_auth.models import User

        jorge = db.session.get(User, ids["jorge@us.es"])
        assert [g.slug for g in WorkgroupsService().groups_of(jorge)] == ["cpath"]
        assert WorkgroupsService().groups_of(None) == []


def test_menu_entries_for_people_and_administrators(test_client, people):
    from splent_framework.nav import menu_registry

    assert menu_registry._items["workgroups_mine"].icon == "briefcase"
    assert menu_registry._items["workgroups_admin"].section == "admin"
