from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

DOCUMENTATION = """
    lookup: local_inventory
    description:
      - Serialize inventory with hosts defaulting to localhost.
      - Similar to `ansible-inventory --list --export --yaml`.
"""

RETURN = """
  _list:
    description:
      - Inventory with hosts replaced with localhost.
"""

from ansible.errors import AnsibleUndefinedVariable
from ansible.cli.inventory import InventoryCLI
from ansible.plugins.lookup import LookupBase
from ansible.inventory.manager import InventoryManager
from ansible.parsing.dataloader import DataLoader

class LookupModule(LookupBase):
    def __init__(self, **kwargs):
        super(LookupModule, self).__init__(**kwargs)
        self.hosts_seen = []
        self.variables = {}

    def run(self, terms, variables, **kwargs):
        self.variables = variables
        inventory = InventoryManager(loader=DataLoader(), sources=variables['inventory_file'])

        return [{
            # Parsed by the inventory plugin of the same name, which applies the vars as host vars.
            'plugin': 'romank8k.developer.local_inventory',
            'all': self._serialize_group(inventory.groups, inventory.groups['all'])
        }]

    def _resolve_vars(self, vars):
        # Evaluate vars that use lookups so secrets are fetched at generation time.
        # Vars referencing variables unknown here stay as templates.
        templar = self._templar.copy_with_new_env(available_variables=self.variables)
        resolved = {}
        for name, value in vars.items():
            if 'lookup(' in str(value):
                try:
                    value = templar.template(value)
                except AnsibleUndefinedVariable:
                    pass
            resolved[name] = value
        return resolved

    def _serialize_group(self, inventory_groups, curr_group):
        group = {}
        if curr_group.child_groups:
            group['children'] = {}
            for child_group in curr_group.child_groups:
                if child_group.name == 'ungrouped' and not child_group.child_groups:
                    continue
                group['children'][child_group.name] = self._serialize_group(inventory_groups, child_group)

        if curr_group.hosts:
            group['hosts'] = {
                'localhost': {}
            }
            for host in curr_group.hosts:
                if host.name in self.hosts_seen:
                    # Similar to 'ansible/cli/inventory.py',
                    # avoid defining host vars more than once.
                    continue
                self.hosts_seen.append(host.name)

                hostvars = host.get_vars()
                InventoryCLI._remove_internal(hostvars)
                if hostvars:
                    group['hosts']['localhost'] = self._resolve_vars(hostvars)

        groupvars = curr_group.get_vars()
        InventoryCLI._remove_internal(groupvars)
        if groupvars:
            group['vars'] = self._resolve_vars(groupvars)

        return group
