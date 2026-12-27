# Plugins

| Plugin | Type | Purpose |
|---|---|---|
| [`localhost`](inventory/localhost.py) | inventory | Defines `localhost` with a local connection. |
| [`local_inventory`](lookup/local_inventory.py) | lookup | Generates a personal inventory for the current machine. |
| [`local_inventory`](inventory/local_inventory.py) | inventory | Loads the generated inventory so its vars override `group_vars`. |

The two `local_inventory` plugins work together:

```
personal settings --(lookup, run once)--> ~/.ansible/inventory/<name>.yml --(inventory plugin, every run)--> host vars
```

## `localhost` (inventory)

Adds `localhost` to the inventory, with `ansible_connection: local` and `ansible_python_interpreter` set to the
interpreter running Ansible.

The file must be named `localhost.yml`:

```yaml
plugin: romank8k.developer.localhost
```

## `local_inventory` (lookup)

Serializes the current inventory file, similar to `ansible-inventory --list --export --yaml`, except that:

* Every host is replaced with `localhost`.
* Vars that use `lookup(...)` are resolved, so secrets are fetched once, at generation time.
  Other templates are kept as they are and are evaluated when a playbook runs.
* `plugin: romank8k.developer.local_inventory` is added, so the inventory plugin below loads the result.

It is used by the `local_inventory` role, which writes the result to `~/.ansible/inventory/{{ local_inventory_name }}`
(`local.yml` by default):

```
ansible-playbook -c local romank8k.developer.inventory.yml -i inventory/me.yml
```

Run this again whenever the source file changes.

A lookup that fails stops the playbook. On a machine where some lookups can't work (e.g. a secrets manager is not
available), keep their templates and show a warning instead:

```
ansible-playbook -c local romank8k.developer.inventory.yml -i inventory/me.yml -e local_inventory_ignore_lookup_errors=true
```

A kept template is evaluated when a playbook uses the var, and only fails if it still can't be resolved.

**Resolved secrets are written to the generated file in plain text.** Do not commit it, and restrict who can read it.

## `local_inventory` (inventory)

Ansible gives group vars in an inventory file a lower precedence than `group_vars/all`, so personal settings would lose
to the defaults of a project. This plugin loads a standard YAML inventory, then also sets its group vars as host vars on
the hosts of each group. Host vars override all `group_vars`.

For example:

```yaml
plugin: romank8k.developer.local_inventory
all:
  vars:
    editor: vim
    projects_root: ~/projects
  children:
    macos:
      hosts:
        localhost:
          projects_root: /Volumes/Projects
    work:
      vars:
        projects_root: ~/git
```

| Host | `editor` | `projects_root` |
|---|---|---|
| `localhost` | `vim` | `/Volumes/Projects` |
| Hosts in `work` | `vim` | `~/git` |
| Other hosts | `vim` | `~/projects` |

From highest to lowest precedence:

1. Vars set directly on a host, in this file or an earlier inventory source.
2. Vars of the most specific group in this file.
3. Vars of its parent groups in this file, ending with `all`.
4. All `group_vars`.

Play vars, role `vars/` and extra vars (`-e`) still override these.

### Inventory order

The plugin only sees hosts from its own file and from earlier inventory sources, so list it **last**:

```
ansible-playbook -i inventory/remote.yml -i ~/.ansible/inventory/local.yml playbook.yml
```

If it is listed first, hosts from later sources silently fall back to the `group_vars` values.
