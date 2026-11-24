"""workgroups: people who work on the same thing.

Anyone signed in makes a group and leads it (WORKGROUPS_CREATORS=admins
leaves it to administrators, who may name another lead); the leads add and
take out people by the address of their account, and edit or delete it. Each group has a page with its
people, where other features hang what the group has (a folder of data, an
environment): see services.register_group_section. Other features ask
WorkgroupsService.groups_of(user) whom a group has, and listen to
``workgroup-member-added`` / ``-removed`` (signals.py).
"""

from flask_babel import lazy_gettext as _l
from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.nav.menu_registry import register_menu_item
from splent_framework.services.service_locator import register_service

from splent_io.splent_feature_workgroups.services import WorkgroupsService

workgroups_bp = create_blueprint(__name__)


def init_feature(app):
    register_service(app, "WorkgroupsService", WorkgroupsService)
    register_menu_item(
        "workgroups_mine",
        _l("My groups"),
        endpoint="workgroups.mine",
        icon="briefcase",
        section="account",
        order=40,
        match=("workgroups.mine", "workgroups.group", "workgroups.new"),
    )
    register_menu_item(
        "workgroups_admin",
        _l("Workgroups"),
        endpoint="workgroups.admin",
        icon="briefcase",
        section="admin",
        order=40,
    )


def inject_context_vars(app):
    return {}
