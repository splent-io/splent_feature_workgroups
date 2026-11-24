"""Alembic migration environment for splent_feature_workgroups."""

from splent_io.splent_feature_workgroups import models  # noqa
from splent_framework.migrations.feature_env import run_feature_migrations

FEATURE_NAME = "splent_feature_workgroups"
FEATURE_TABLES = {"workgroup", "workgroup_member"}

run_feature_migrations(FEATURE_NAME, FEATURE_TABLES)
