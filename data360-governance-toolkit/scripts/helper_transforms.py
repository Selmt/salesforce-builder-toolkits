#!/usr/bin/env python3
"""Helper tables for data governance, built as Data 360 SQL batch transforms (DCSQL) that write a DLO. Map each DLO
to a custom DMO afterwards (join blocks in the Policy Builder only list DMOs).

Tables:
  territory_ancestor        territory x every ancestor territory incl. itself (core territory roll-up in one join)
  role_ancestor             role x every ancestor role incl. itself
  customer_territory        external customer key (e.g. SAP sold-to) x every territory at or above its account
  noncrm_customer           customer keys in a fact table without a CRM account
  country_role_access       country x the mapped role and every role ABOVE it (CRM Analytics Country2Role pattern)

    python3 helper_transforms.py -o <org> sql territory_ancestor           # print SQL, test it with query-sql first
    python3 helper_transforms.py -o <org> create territory_ancestor --schedule 05:00
    python3 helper_transforms.py -o <org> run|status|update territory_ancestor
    python3 helper_transforms.py -o <org> map territory_ancestor           # custom DMO + DLO->DMO mapping (after first run)

DMO/field names below are the standard SSOT ones plus the custom DMOs this toolkit creates; adjust TABLES for an org.
Org-specific names come from the environment:
  DG_ACCOUNT_KEY_FIELD   external customer key on ssot__Account__dlm   (default SAP_ID__c)
  DG_FACT_DMO            fact table                                    (default Sales_Data__dlm)
  DG_FACT_KEY_FIELD      customer key on the fact table                (default SOLD_TO__c)
  DG_TIMEZONE            time zone for `schedule`                      (default Europe/Zurich)
"""
import argparse, json, os, re, subprocess, sys

MAX_LEVELS = 9   # check the deepest chain first; unused levels cost nothing
ACCOUNT_KEY = os.environ.get('DG_ACCOUNT_KEY_FIELD', 'SAP_ID__c')
FACT_DMO = os.environ.get('DG_FACT_DMO', 'Sales_Data__dlm')
FACT_KEY = os.environ.get('DG_FACT_KEY_FIELD', 'SOLD_TO__c')
TIMEZONE = os.environ.get('DG_TIMEZONE', 'Europe/Zurich')


def label_of(field):
    """TerritoryId__c -> 'Territory Id' (capture specs match these labels)."""
    return re.sub(r'(?<!^)(?=[A-Z])', ' ', field[:-3])


def chain(table, idcol, parentcol, k, prefix):
    joins = ''.join(f' JOIN {table} {prefix}{i} ON {prefix}{i}.{idcol} = {prefix}{i - 1}.{parentcol}' for i in range(1, k + 1))
    return f'FROM {table} {prefix}0{joins}'


def territory_ancestor_sql():
    t = 'ssot__SalesTerritory__dlm'
    return ' UNION ALL '.join(
        f"SELECT CONCAT(t0.ssot__Id__c, '_', t{k}.ssot__Id__c) AS Id__c, t0.ssot__Id__c AS TerritoryId__c, "
        f"t{k}.ssot__Id__c AS AncestorTerritoryId__c, {k} AS Level__c {chain(t, 'ssot__Id__c', 'ssot__ParentTerritoryId__c', k, 't')}"
        for k in range(MAX_LEVELS + 1))


def role_ancestor_sql():
    t = 'ssot__UserRole__dlm'
    return ' UNION ALL '.join(
        f"SELECT CONCAT(r0.ssot__Id__c, '_', r{k}.ssot__Id__c) AS Id__c, r0.ssot__Id__c AS RoleId__c, "
        f"r{k}.ssot__Id__c AS AncestorRoleId__c, {k} AS Level__c {chain(t, 'ssot__Id__c', 'ssot__ParentRoleId__c', k, 'r')}"
        for k in range(MAX_LEVELS + 1))


def customer_territory_sql(key=ACCOUNT_KEY):
    return (f"SELECT CONCAT(a.{key}, '_', ta.AncestorTerritoryId__c) AS Id__c, a.{key} AS CustomerKey__c, "
            f"ta.AncestorTerritoryId__c AS TerritoryId__c FROM ssot__Account__dlm a "
            f"JOIN Account_Territory__dlm t ON t.AccountId__c = a.ssot__Id__c "
            f"JOIN Territory_Ancestor__dlm ta ON ta.TerritoryId__c = t.Territory2Id__c "
            f"WHERE a.{key} IS NOT NULL AND a.{key} <> '' GROUP BY a.{key}, ta.AncestorTerritoryId__c")


def noncrm_customer_sql(fact=FACT_DMO, fact_key=FACT_KEY, key=ACCOUNT_KEY):
    return (f"SELECT s.{fact_key} AS Id__c, s.{fact_key} AS CustomerKey__c FROM {fact} s "
            f"LEFT JOIN (SELECT DISTINCT {key} FROM ssot__Account__dlm WHERE {key} IS NOT NULL) a ON a.{key} = s.{fact_key} "
            f"WHERE a.{key} IS NULL AND s.{fact_key} IS NOT NULL GROUP BY s.{fact_key}")


def country_role_access_sql(mapping_file=os.environ.get('COUNTRY_ROLE_MAPPING', 'country_role_mapping.json')):
    """mapping_file: JSON list of {"Country": "GB", "RoleId": "00E..."} (e.g. the CRM Analytics Country2RoleId dataset)."""
    mapping = ' UNION ALL '.join(f"SELECT '{m['Country']}' AS Country, '{m['RoleId']}' AS MappedRoleId"
                                 for m in json.load(open(mapping_file)))
    anc = ' UNION ALL '.join(f"SELECT r0.ssot__Id__c AS RoleId, r{k}.ssot__Id__c AS AncestorRoleId "
                             f"{chain('ssot__UserRole__dlm', 'ssot__Id__c', 'ssot__ParentRoleId__c', k, 'r')}"
                             for k in range(MAX_LEVELS + 1))
    return (f"SELECT CONCAT(m.Country, '_', ra.AncestorRoleId) AS Id__c, m.Country AS Country__c, ra.AncestorRoleId AS RoleId__c "
            f"FROM ({mapping}) m JOIN ({anc}) ra ON ra.RoleId = m.MappedRoleId GROUP BY m.Country, ra.AncestorRoleId")


T, N = 'Text', 'Number'
TABLES = {
    'territory_ancestor': ('Territory_Ancestor', 'Territory Ancestor', territory_ancestor_sql,
                           [('Id__c', T, True), ('TerritoryId__c', T, False), ('AncestorTerritoryId__c', T, False), ('Level__c', N, False)]),
    'role_ancestor': ('Role_Ancestor', 'Role Ancestor', role_ancestor_sql,
                      [('Id__c', T, True), ('RoleId__c', T, False), ('AncestorRoleId__c', T, False), ('Level__c', N, False)]),
    'customer_territory': ('Customer_Territory', 'Customer Territory', customer_territory_sql,
                           [('Id__c', T, True), ('CustomerKey__c', T, False), ('TerritoryId__c', T, False)]),
    'noncrm_customer': ('NonCRM_Customer', 'Non-CRM Customer', noncrm_customer_sql,
                        [('Id__c', T, True), ('CustomerKey__c', T, False)]),
    'country_role_access': ('Country_Role_Access', 'Country Role Access', country_role_access_sql,
                            [('Id__c', T, True), ('Country__c', T, False), ('RoleId__c', T, False)]),
}


def api(org, path, body=None, method='POST'):
    cmd = ['sf', 'api', 'request', 'rest', '-o', org, '--method', method, f'/services/data/v64.0/ssot/{path}']
    if body is not None:
        open('/tmp/dg_transform.json', 'w').write(json.dumps(body))
        cmd[8:8] = ['--body', '@/tmp/dg_transform.json']
    out = subprocess.run(cmd, capture_output=True, text=True).stdout
    try:
        return json.loads(out)
    except ValueError:
        return out


def payload(key):
    name, label, sql, fields = TABLES[key]
    dlo = name + '__dll'
    return {'name': name, 'label': label, 'type': 'BATCH', 'dataSpaceName': 'default', 'description': label + ' (data governance helper)',
            'definition': {'type': 'DCSQL', 'version': '64.0', 'name': name, 'label': label,
                           'outputDataObjects': [{'name': dlo, 'label': label, 'dataspaceName': 'default', 'type': 'dataLakeObject',
                                                  'category': 'Other', 'recordModifiedFieldName': '',
                                                  'fields': [{'name': n, 'label': label_of(n), 'type': t, 'isPrimaryKey': pk} for n, t, pk in fields]}],
                           'manifest': {'nodes': {f'model.{name.lower()}': {'name': name.lower(), 'compiled_code': sql(),
                                                                             'config': {'materialized': 'table'}, 'relation_name': dlo}}}}}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--org', required=True)
    ap.add_argument('cmd', choices=['sql', 'validate', 'create', 'update', 'run', 'status', 'schedule', 'map'])
    ap.add_argument('table', choices=list(TABLES))
    ap.add_argument('--schedule', help='HH:MM daily, in DG_TIMEZONE')
    a = ap.parse_args()
    name = TABLES[a.table][0]
    if a.cmd == 'sql':
        print(TABLES[a.table][2]())
    elif a.cmd == 'validate':
        print(json.dumps(api(a.org, 'data-transforms-validation', payload(a.table)), indent=1)[:2000])
    elif a.cmd == 'create':
        r = api(a.org, 'data-transforms', payload(a.table))
        print({k: r.get(k) for k in ('name', 'status')} if isinstance(r, dict) else r)
        print(api(a.org, 'data-spaces/default/members', {'members': {'members': [{'memberName': name + '__dll'}]}}, 'PUT'))
        print('Wait until status ACTIVE, then: run, schedule, and map the DLO to a custom DMO.')
    elif a.cmd == 'update':
        r = api(a.org, f'data-transforms/{name}', payload(a.table), 'PUT')
        print({k: r.get(k) for k in ('name', 'status')} if isinstance(r, dict) else r)
    elif a.cmd == 'run':
        print(api(a.org, f'data-transforms/{name}/actions/run', {}))
    elif a.cmd == 'status':
        r = api(a.org, f'data-transforms/{name}', method='GET')
        print({k: r.get(k) for k in ('status', 'lastRunStatus', 'lastRunDate', 'lastRunErrorMessage')} if isinstance(r, dict) else r)
    elif a.cmd == 'map':
        _, label, _, fields = TABLES[a.table]
        r = api(a.org, 'data-model-objects', {'name': name, 'label': label, 'category': 'Other', 'dataSpaceName': 'default',
                                              'description': label + ' (data governance helper)',
                                              'fields': [{'name': n, 'label': label_of(n), 'dataType': t, 'isPrimaryKey': pk} for n, t, pk in fields]})
        print('DMO', name + '__dlm', 'ok' if isinstance(r, dict) and 'name' in r else r)
        r = api(a.org, 'data-model-object-mappings?dataspace=default', {
            'sourceEntityDeveloperName': name + '__dll', 'targetEntityDeveloperName': name + '__dlm',
            'fieldMapping': [{'sourceFieldDeveloperName': n, 'targetFieldDeveloperName': n} for n, _, _ in fields]})
        print('mapping', 'ok' if isinstance(r, dict) else r)
    elif a.cmd == 'schedule':
        h, m = (a.schedule or '05:00').split(':')
        print(api(a.org, f'data-transforms/{name}/schedule', {'definitionName': name, 'frequency': 'Daily', 'interval': 1,
                                                              'time': {'hour': int(h), 'minute': int(m), 'timeZone': TIMEZONE}}, 'PUT'))
