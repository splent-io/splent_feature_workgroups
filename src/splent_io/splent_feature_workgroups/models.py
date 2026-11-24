"""A workgroup: people who work on the same thing, and what each of them is
in it. Times are UTC without the zone, like auth's."""

from flask_babel import gettext
from splent_framework.db import db

from splent_io.splent_feature_auth.models import utcnow

LEAD = "lead"
MEMBER = "member"
ROLES = (LEAD, MEMBER)


def _role_labels():
    # Marked for the catalogue here, translated when shown.
    return {LEAD: gettext("Lead"), MEMBER: gettext("Member")}


class Workgroup(db.Model):
    __tablename__ = "workgroup"

    id = db.Column(db.Integer, primary_key=True)
    #: Lower case letters, digits and hyphens: what other features name
    #: things after (a folder, a mount), so it never changes once made.
    slug = db.Column(db.String(40), nullable=False, unique=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    memberships = db.relationship(
        "WorkgroupMember",
        back_populates="workgroup",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="WorkgroupMember.id",
    )

    @property
    def leads(self):
        return [m.user for m in self.memberships if m.role == LEAD]

    def membership_of(self, user):
        if user is None or not getattr(user, "id", None):
            return None
        return next((m for m in self.memberships if m.user_id == user.id), None)

    def __repr__(self):
        return f"Workgroup<{self.slug}>"


class WorkgroupMember(db.Model):
    __tablename__ = "workgroup_member"
    __table_args__ = (
        db.UniqueConstraint("workgroup_id", "user_id", name="uq_workgroup_member"),
    )

    id = db.Column(db.Integer, primary_key=True)
    workgroup_id = db.Column(
        db.Integer,
        db.ForeignKey("workgroup.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role = db.Column(db.String(12), nullable=False, default=MEMBER)
    added_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    workgroup = db.relationship("Workgroup", back_populates="memberships")
    user = db.relationship("User")

    @property
    def role_label(self) -> str:
        return _role_labels().get(self.role, self.role)

    def __repr__(self):
        return f"WorkgroupMember<{self.workgroup_id}:{self.user_id}:{self.role}>"
