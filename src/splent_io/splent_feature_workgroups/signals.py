"""What happens to a workgroup's people, for other features to act on.

``workgroup-member-added``
    Sent after someone is added to a group and committed, with
    ``workgroup``, ``user`` and ``role``. A receiver may tell them (a mail)
    or give them what the group has (a folder on the machines).

``workgroup-member-removed``
    Sent after someone leaves a group, with ``workgroup`` and ``user``.

A receiver that fails never undoes the change.
"""

from splent_framework.signals.signal_utils import connect_signal, define_signal

from splent_io.splent_feature_workgroups.models import WorkgroupMember

member_added = define_signal("workgroup-member-added", "splent_feature_workgroups")
member_removed = define_signal("workgroup-member-removed", "splent_feature_workgroups")


@connect_signal("user-deleting", "splent_feature_workgroups")
def on_user_deleting(sender, user, session, **kwargs):
    """An account that goes leaves its groups (the groups stay)."""
    with session.no_autoflush:
        for m in session.query(WorkgroupMember).filter_by(user_id=user.id).all():
            session.delete(m)
