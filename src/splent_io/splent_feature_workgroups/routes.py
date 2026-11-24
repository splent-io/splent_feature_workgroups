"""My groups, a group's page (its people, and what other features hang on
it) and the administrators' list, where groups are made."""

from flask import abort, flash, redirect, render_template, request, url_for
from flask_babel import gettext as _
from flask_login import current_user, login_required
from splent_framework.decorators.decorators import role_required
from splent_framework.roles import ADMIN_ROLES
from splent_framework.services.service_locator import service_proxy

from splent_io.splent_feature_workgroups import workgroups_bp
from splent_io.splent_feature_workgroups.forms import ActionForm
from splent_io.splent_feature_workgroups.models import LEAD, MEMBER
from splent_io.splent_feature_workgroups.services import group_sections, is_admin

workgroups = service_proxy("WorkgroupsService")


def _flash_all(errors):
    for e in errors:
        flash(e, "danger")


def _group_or_404(slug, manage=False):
    group = workgroups.by_slug(slug)
    if group is None or not workgroups.can_see(current_user, group):
        abort(404)
    if manage and not workgroups.can_manage(current_user, group):
        abort(403)
    return group


def _checked():
    if not ActionForm().validate_on_submit():
        abort(400)


@workgroups_bp.route("/workgroups", methods=["GET"])
@login_required
def mine():
    return render_template(
        "workgroups/mine.html",
        groups=workgroups.groups_of(current_user),
        admin=is_admin(current_user),
        can_create=workgroups.can_create(current_user),
        action_form=ActionForm(),
    )


@workgroups_bp.route("/workgroups/<slug>", methods=["GET"])
@login_required
def group(slug):
    g = _group_or_404(slug)
    return render_template(
        "workgroups/group.html",
        group=g,
        mine=g.membership_of(current_user),
        manage=workgroups.can_manage(current_user, g),
        admin=is_admin(current_user),
        sections=group_sections(g, current_user),
        roles=(MEMBER, LEAD),
        action_form=ActionForm(),
    )


@workgroups_bp.route("/workgroups/<slug>/members", methods=["POST"])
@login_required
def add_member(slug):
    g = _group_or_404(slug, manage=True)
    _checked()
    role = request.form.get("role", MEMBER)
    m, errors = workgroups.add_member(g, request.form.get("email", ""), role)
    if errors:
        _flash_all(errors)
    else:
        flash(
            _(
                "%(email)s is in %(group)s now.",
                email=m.user.email,
                group=g.name,
            ),
            "success",
        )
    return redirect(url_for("workgroups.group", slug=g.slug))


@workgroups_bp.route(
    "/workgroups/<slug>/members/<int:user_id>/remove", methods=["POST"]
)
@login_required
def remove_member(slug, user_id):
    g = _group_or_404(slug)
    leaving = user_id == current_user.id
    # Anyone may leave a group; taking others out is for those who manage it.
    if not leaving and not workgroups.can_manage(current_user, g):
        abort(403)
    _checked()
    errors = workgroups.remove_member(g, user_id)
    if errors:
        _flash_all(errors)
        return redirect(url_for("workgroups.group", slug=g.slug))
    if leaving and not is_admin(current_user):
        flash(_("You have left %(group)s.", group=g.name), "success")
        return redirect(url_for("workgroups.mine"))
    flash(_("Taken out of the group."), "success")
    return redirect(url_for("workgroups.group", slug=g.slug))


@workgroups_bp.route("/workgroups/<slug>/members/<int:user_id>/role", methods=["POST"])
@login_required
def set_role(slug, user_id):
    g = _group_or_404(slug, manage=True)
    _checked()
    errors = workgroups.set_role(g, user_id, request.form.get("role", ""))
    if errors:
        _flash_all(errors)
    else:
        flash(_("Role changed."), "success")
    return redirect(url_for("workgroups.group", slug=g.slug))


@workgroups_bp.route("/workgroups/new", methods=["GET", "POST"])
@login_required
def new():
    """Make a group, as its lead (WORKGROUPS_CREATORS says who may)."""
    if not workgroups.can_create(current_user):
        abort(403)
    values = {"name": "", "slug": "", "description": ""}
    status = 200
    if request.method == "POST":
        _checked()
        values = {k: request.form.get(k, "") for k in values}
        g, errors = workgroups.create(
            values["name"],
            values["slug"],
            values["description"],
            creator=current_user._get_current_object(),
        )
        if not errors:
            flash(_("Group %(group)s created.", group=g.name), "success")
            return redirect(url_for("workgroups.group", slug=g.slug))
        _flash_all(errors)
        status = 400
    return render_template(
        "workgroups/new.html", values=values, action_form=ActionForm()
    ), status


@workgroups_bp.route("/workgroups/<slug>/edit", methods=["POST"])
@login_required
def edit(slug):
    g = _group_or_404(slug, manage=True)
    _checked()
    errors = workgroups.update(
        g, request.form.get("name", ""), request.form.get("description", "")
    )
    if errors:
        _flash_all(errors)
    else:
        flash(_("Group saved."), "success")
    return redirect(url_for("workgroups.group", slug=g.slug))


@workgroups_bp.route("/workgroups/<slug>/delete", methods=["POST"])
@login_required
def delete(slug):
    g = _group_or_404(slug, manage=True)
    _checked()
    name = g.name
    workgroups.delete(g)
    flash(_("Group %(group)s deleted.", group=name), "success")
    if is_admin(current_user):
        return redirect(url_for("workgroups.admin"))
    return redirect(url_for("workgroups.mine"))


@workgroups_bp.route("/admin/workgroups", methods=["GET", "POST"])
@role_required(*ADMIN_ROLES)
def admin():
    values = {"name": "", "slug": "", "description": "", "lead": ""}
    status = 200
    if request.method == "POST":
        _checked()
        values = {k: request.form.get(k, "") for k in values}
        g, errors = workgroups.create(
            values["name"],
            values["slug"],
            values["description"],
            values["lead"],
            creator=current_user._get_current_object(),
        )
        if not errors:
            flash(_("Group %(group)s created.", group=g.name), "success")
            return redirect(url_for("workgroups.group", slug=g.slug))
        _flash_all(errors)
        status = 400
    return render_template(
        "workgroups/admin.html",
        groups=workgroups.all(),
        values=values,
        action_form=ActionForm(),
    ), status
