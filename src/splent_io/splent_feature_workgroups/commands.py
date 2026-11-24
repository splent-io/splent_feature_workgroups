"""
CLI commands contributed by splent_feature_workgroups.

These commands are auto-discovered by the framework and exposed in the
SPLENT CLI under the ``feature:workgroups`` group.

Usage::

    splent feature:workgroups hello
"""

import click


@click.command("hello")
def hello():
    """An example command. Replace it with your own."""
    click.echo("  Hello from splent_feature_workgroups!")


cli_commands = [hello]
