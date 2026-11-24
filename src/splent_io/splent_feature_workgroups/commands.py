"""``splent feature:workgroups list``: the groups, their leads and size."""

import click


@click.command("list")
def list_groups():
    """List the workgroups with their leads and how many people each has."""
    from splent_io.splent_feature_workgroups.services import WorkgroupsService

    groups = WorkgroupsService().all()
    if not groups:
        click.echo("  No workgroup yet.")
        return
    for g in groups:
        leads = ", ".join(u.email or "?" for u in g.leads) or "-"
        click.echo(
            f"  {g.slug:<20} {g.name}  ({len(g.memberships)} people; lead: {leads})"
        )


cli_commands = [list_groups]
