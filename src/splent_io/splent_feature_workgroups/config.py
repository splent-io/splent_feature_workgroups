"""
workgroups feature configuration.

Reads this feature's environment variables into Flask app.config, which is
what templates and services see.

Every variable read here belongs under [tool.splent.config] in
pyproject.toml as well, with the same default. That block is how a product
learns the knob exists and what happens if it leaves it alone, and the two
disagreeing means behaviour depends on whether product:env --merge has run.

To regenerate from source code: splent feature:inject-config splent_feature_workgroups
"""

# Used once the feature reads environment variables below.
import os  # noqa: F401


def inject_config(app):
    app.config.update(
        {
            # Who makes groups: "everyone" signed in (they lead what they
            # make) or "admins" only. Anything else counts as everyone.
            "WORKGROUPS_CREATORS": os.getenv("WORKGROUPS_CREATORS", "everyone"),
        }
    )
