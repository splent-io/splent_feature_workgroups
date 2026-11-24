"""Workgroups: who is in each, who leads it, and the sections other features
add to a group's page.

An administrator makes a group and says who leads it. The leads (and the
administrators) add and remove people by their address; a group never
runs out of leads that way. Other features hang what a group has on its
page (register_group_section) and ask whom a group has (groups_of).
"""

import re

from flask import current_app
from flask_babel import gettext as _
from markupsafe import Markup
from splent_framework.db import db
from splent_framework.roles import ADMIN_ROLES
from splent_framework.services.BaseService import BaseService

from splent_io.splent_feature_auth.models import User
from splent_io.splent_feature_workgroups.models import (
    LEAD,
    MEMBER,
    ROLES,
    Workgroup,
    WorkgroupMember,
)
from splent_io.splent_feature_workgroups.repositories import WorkgroupRepository

#: What a slug may be: lower case letters, digits and single hyphens, 2 to
#: 40 characters, starting and ending with a letter or a digit.
SLUG = re.compile(r"^[a-z0-9](?:[a-z0-9]|-(?=[a-z0-9])){1,39}$")

_sections: list[tuple[int, object]] = []


def register_group_section(render, order=100):
    """Add a section to every group's page: ``render(group, viewer)``
    returns the HTML to show (Markup or a template's output) or nothing.
    A section that fails is left out and logged; the page still shows."""
    if all(r is not render for _o, r in _sections):
        _sections.append((order, render))
        _sections.sort(key=lambda pair: pair[0])


def remove_group_section(render):
    _sections[:] = [(o, r) for o, r in _sections if r is not render]


def group_sections(group, viewer) -> list:
    out = []
    for _order, render in list(_sections):
        try:
            html = render(group, viewer)
        except Exception:
            current_app.logger.exception("a workgroup section failed")
            continue
        if html:
            # A template's output (a str) is HTML too: features are trusted
            # to render theirs with autoescaping, as render_template does.
            out.append(html if isinstance(html, Markup) else Markup(html))
    return out


def is_admin(user) -> bool:
    return bool(user and user.is_authenticated and user.has_role(*ADMIN_ROLES))


def slug_from(name: str) -> str:
    """A slug suggested by a name: «Patología computacional» → patologia-computacional."""
    import unicodedata

    plain = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore")
    words = re.findall(r"[a-z0-9]+", plain.decode().lower())
    return "-".join(words)[:40].strip("-")


class WorkgroupsService(BaseService):
    def __init__(self):
        super().__init__(WorkgroupRepository())

    # -- reading ---------------------------------------------------------

    def all(self):
        return self.repository.all_by_name()

    def by_slug(self, slug):
        return self.repository.by_slug(slug)

    def groups_of(self, user):
        """The groups ``user`` is in, by name."""
        if user is None or not getattr(user, "id", None):
            return []
        return self.repository.of_user(user.id)

    def can_see(self, user, group) -> bool:
        return is_admin(user) or group.membership_of(user) is not None

    def can_create(self, user) -> bool:
        """WORKGROUPS_CREATORS: everyone signed in, or administrators only."""
        if user is None or not user.is_authenticated:
            return False
        who = str(current_app.config.get("WORKGROUPS_CREATORS") or "everyone")
        return is_admin(user) or who.strip().lower() != "admins"

    def can_manage(self, user, group) -> bool:
        """Administrators, and the group's leads."""
        if is_admin(user):
            return True
        m = group.membership_of(user)
        return m is not None and m.role == LEAD

    # -- groups ----------------------------------------------------------

    def create(self, name, slug, description="", lead_email="", creator=None):
        """Make a group led by ``lead_email`` (or by ``creator`` when it is
        empty). Returns (group, []) or (None, [reasons])."""
        name = (name or "").strip()
        slug = (slug or "").strip().lower() or slug_from(name)
        errors = self._group_errors(name, slug)
        lead = None
        lead_email = (lead_email or "").strip()
        if lead_email:
            lead = self._user_by_email(lead_email)
            if lead is None:
                errors.append(
                    _("Nobody has an account with %(email)s.", email=lead_email)
                )
        else:
            lead = creator
        if errors:
            return None, errors
        group = Workgroup(
            name=name[:120], slug=slug, description=(description or "").strip()
        )
        db.session.add(group)
        if lead is not None:
            db.session.add(WorkgroupMember(workgroup=group, user=lead, role=LEAD))
        db.session.commit()
        if lead is not None:
            self._announce_added(group, lead, LEAD)
        return group, []

    def update(self, group, name, description=""):
        name = (name or "").strip()
        if not name:
            return [_("Give the group a name.")]
        group.name = name[:120]
        group.description = (description or "").strip()
        db.session.commit()
        return []

    def delete(self, group):
        people = [m.user for m in group.memberships]
        db.session.delete(group)
        db.session.commit()
        for user in people:
            self._announce_removed(group, user)

    # -- people ----------------------------------------------------------

    def add_member(self, group, email, role=MEMBER):
        """Add the account with ``email``. Returns (membership, []) or
        (None, [reasons])."""
        email = (email or "").strip()
        if role not in ROLES:
            role = MEMBER
        user = self._user_by_email(email) if email else None
        if user is None:
            return None, [
                _("Nobody has an account with %(email)s.", email=email)
                if email
                else _("Write the address of their account.")
            ]
        if group.membership_of(user) is not None:
            return None, [_("%(email)s is already in the group.", email=user.email)]
        m = WorkgroupMember(workgroup=group, user=user, role=role)
        db.session.add(m)
        db.session.commit()
        self._announce_added(group, user, role)
        return m, []

    def remove_member(self, group, user_id):
        """Take someone out. Returns [] or [reasons]: never the last lead."""
        m = next((m for m in group.memberships if m.user_id == user_id), None)
        if m is None:
            return [_("That person is not in the group.")]
        if m.role == LEAD and len(group.leads) == 1:
            return [_("The group would be left without a lead: name another first.")]
        user = m.user
        db.session.delete(m)
        db.session.commit()
        self._announce_removed(group, user)
        return []

    def set_role(self, group, user_id, role):
        m = next((m for m in group.memberships if m.user_id == user_id), None)
        if m is None:
            return [_("That person is not in the group.")]
        if role not in ROLES:
            return [_("That role does not exist.")]
        if m.role == LEAD and role != LEAD and len(group.leads) == 1:
            return [_("The group would be left without a lead: name another first.")]
        m.role = role
        db.session.commit()
        return []

    # -- inside ----------------------------------------------------------

    def _group_errors(self, name, slug):
        errors = []
        if not name:
            errors.append(_("Give the group a name."))
        if not SLUG.match(slug or ""):
            errors.append(
                _(
                    "The short name takes lower case letters, digits and hyphens, "
                    "2 to 40 of them."
                )
            )
        elif self.repository.by_slug(slug) is not None:
            errors.append(_("There is a group called %(slug)s already.", slug=slug))
        return errors

    @staticmethod
    def _user_by_email(email):
        return User.query.filter(db.func.lower(User.email) == email.lower()).first()

    @staticmethod
    def _announce_added(group, user, role):
        from splent_io.splent_feature_workgroups.signals import member_added

        try:
            member_added.send(
                current_app._get_current_object(),
                workgroup=group,
                user=user,
                role=role,
            )
        except Exception:
            current_app.logger.exception("workgroup-member-added receiver failed")

    @staticmethod
    def _announce_removed(group, user):
        from splent_io.splent_feature_workgroups.signals import member_removed

        try:
            member_removed.send(
                current_app._get_current_object(), workgroup=group, user=user
            )
        except Exception:
            current_app.logger.exception("workgroup-member-removed receiver failed")
