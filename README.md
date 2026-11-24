# splent_feature_workgroups

Workgroups: people who work on the same thing.

- An administrator makes a group (**Administration → Workgroups**) and names
  its lead by the address of their account.
- The leads add and take out people, and change who leads; a group never runs
  out of leads. Anyone may leave a group.
- **Account → My groups** lists the groups a person is in; each group has a
  page with its people.

## For other features

- `WorkgroupsService().groups_of(user)`: the groups a person is in.
- `register_group_section(render, order=100)`: `render(group, viewer)` returns
  HTML to show on the group's page (what the group shares: a folder of data,
  an environment), or nothing.
- Signals `workgroup-member-added` (`workgroup`, `user`, `role`) and
  `workgroup-member-removed` (`workgroup`, `user`).

The group's short name (`slug`) never changes: other features name things
after it.
