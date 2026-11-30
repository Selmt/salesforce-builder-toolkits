#!/usr/bin/env python3
"""Create, watch and remove Data 360 data governance policies from builder-captured payloads.

Every restricted record rule must go live together with a full-access rule for admins and integration users: a
record-level Allow rule hides every row of its object from anyone it does not match (the default "All Data Access
Ruleset" only covers objects and fields). `rollout` creates the full-access policy first, then the restricted ones,
then watches admin row counts and deletes everything it created if the admin count drops.

    # one object: full access (custom permission) + one or more captured restricted rules
    python3 policies.py -o <org> rollout --object-key <pkCfdId>:<pkApiName>:<pkLabel> \\
        --permission <CustomPermissionDeveloperName> --prefix Account_Access --label "Account Access" \\
        --rule Territory_Role="Territory and Role"=/tmp/captured_account.json \\
        --watch-dmo ssot__Account__dlm
    python3 policies.py -o <org> delete <apiName> [<apiName> ...]
    python3 policies.py -o <org> admin-count ssot__Account__dlm Sales_Data__dlm

Find the primary key cfd id with the Tooling API:
    sf data query -o <org> --use-tooling-api -q "SELECT Id, DeveloperName FROM CustomField WHERE TableEnumOrId = '<psed id from the captured payload>'"
(use the 15-character id, as the builder does).
"""
import argparse, json, subprocess, sys, time
from dg_session import Session


def shell(api, label, description, rule):
    rule = dict(rule, id='5', parentId='2', label='Rule 1', apiName=api + '_Rule_1')
    return {'id': '2', 'apiName': api, 'label': label, 'description': description, 'authLevel': 'INTERNAL',
            'replicated': False, 'syncToSpecificOrgs': False, 'targetOrgConnectionIds': [], 'createdBy': None,
            'createdDate': None, 'lastModifiedBy': None, 'lastModifiedDate': None, 'systemModStamp': None, 'rules': [rule]}


def full_access_policy(api, label, target_object, key_field, profile_ids):
    """All records for the given profiles. key_field = (cfd id, api name, label) of a field every record has (primary
    key), used as "has a value" because a Record rule needs at least one record condition. Shape = builder output."""
    ids = [str(20 + i) for i in range(len(profile_ids))]
    conds = [{'id': cid, 'parentId': '5', 'clause': 'When', 'principalPath': 'SCALAR_ATTRIBUTE', 'resourcePath': None,
              'contextPath': None, 'operator': 'EQUALS', 'valueDomain': None, 'valueResourcePath': None,
              'valuePrincipalPath': None, 'valueContextPath': None, 'principalExpression': {'select': 'ProfileId'},
              'values': [{'id': cid + '1', 'parentId': cid, 'apiName': None, 'label': None, 'value': None, 'valueString': pid}]}
             for cid, pid in zip(ids, profile_ids)]
    conds.append({'id': '12', 'parentId': '5', 'clause': 'When', 'principalPath': None, 'resourcePath': 'RECORDFIELD',
                  'contextPath': None, 'operator': 'NOT_EQUALS', 'valueResourcePath': None, 'valuePrincipalPath': None,
                  'valueContextPath': None,
                  'valueDomain': {'targetObjectType': 'DMO', 'targetObjectPsedId': target_object['id'],
                                  'targetObjectApiName': target_object['apiName'], 'targetObjectLabel': target_object['label'],
                                  'targetObjectFieldCfdId': key_field[0], 'targetObjectFieldApiName': key_field[1],
                                  'targetObjectFieldLabel': key_field[2], 'targetObjectFieldDataType': 'Text'},
                  'values': [{'id': '14', 'parentId': '12', 'apiName': None, 'label': None, 'value': None, 'valueString': None}]})
    rule = {'category': 'Record', 'consumer': 'DataCloud', 'enforcementRuleEffect': 'Permit', 'actions': ['Read'],
            'resourceScope': 'Record',
            'resourceDomains': [{'id': '13', 'parentId': '5', 'resourceDomainId': target_object['id'], 'targetObject': target_object}],
            'principalScope': 'Any', 'whenClauseConjunction': 'Custom',
            'whenClauseCustomConjunction': {'op': 'AND', 'params': [{'op': 'OR', 'params': ids}, {'op': 'AND', 'params': ['12']}]},
            'unlessClauseConjunction': 'And', 'unlessClauseCustomConjunction': None, 'conditions': conds, 'dataSpaceApiNames': None}
    return shell(api, label, f'All {target_object["label"]} records for admin and integration profiles.', rule)


def permission_full_access_policy(api, label, target_object, key_field, permission_id):
    """All records for holders of a custom permission ("Assigned Permission" in the builder). Use this, not profiles:
    Profile ID is not offered in production builders before end Nov 2026, and Data Q&A ignores Profile ID rules
    (admins got 0 rows there, Oct 2026). Condition shape captured from the builder: ASSIGNED_PERMISSIONS_PATH,
    CONTAINS_ANY, 15-char custom permission id."""
    policy = full_access_policy(api, label, target_object, key_field, [])
    rule = policy['rules'][0]
    rule['conditions'] = [c for c in rule['conditions'] if c.get('principalPath') != 'SCALAR_ATTRIBUTE']
    rule['conditions'].append({'id': '16', 'parentId': '5', 'clause': 'When', 'principalPath': 'ASSIGNED_PERMISSIONS_PATH',
                               'resourcePath': None, 'contextPath': None, 'operator': 'CONTAINS_ANY', 'valueDomain': None,
                               'valueResourcePath': None, 'valuePrincipalPath': None, 'valueContextPath': None,
                               'values': [{'id': '17', 'parentId': '16', 'apiName': None, 'label': None,
                                           'value': permission_id, 'valueString': None}]})
    rule['whenClauseCustomConjunction'] = {'op': 'AND', 'params': [{'op': 'AND', 'params': ['16']}, {'op': 'AND', 'params': ['12']}]}
    policy['description'] = f'All {target_object["label"]} records for holders of the full-access custom permission.'
    return policy


def custom_permission_id(org, developer_name):
    out = subprocess.run(['sf', 'data', 'query', '-o', org, '--json', '-q',
                          f"SELECT Id FROM CustomPermission WHERE DeveloperName = '{developer_name}'"],
                         capture_output=True, text=True).stdout
    records = json.loads(out)['result']['records']
    if not records:
        sys.exit(f'custom permission {developer_name} not found in {org}: deploy it (and a permission set granting it) first')
    return records[0]['Id'][:15]


def admin_count(org, dmo):
    body = '/tmp/dg_count.json'
    open(body, 'w').write(json.dumps({'sql': f'SELECT COUNT(*) FROM {dmo}'}))
    out = subprocess.run(['sf', 'api', 'request', 'rest', '-o', org, '--method', 'POST', '--body', '@' + body,
                          '/services/data/v64.0/ssot/query-sql'], capture_output=True, text=True).stdout
    return json.loads(out)['data'][0][0]


def rollout(a):
    rules = []
    for r in a.rule:
        suffix, label, path = r.split('=', 2)
        rules.append((suffix, label, json.load(open(path))))
    target = rules[0][2]['rules'][0]['resourceDomains'][0]['targetObject']
    pk = tuple(a.object_key.split(':', 2))
    if a.permission:
        policies = [permission_full_access_policy(f'{a.prefix}_Full_Data_Permission', f'{a.label} - Full Data Access Permission',
                                                  target, pk, custom_permission_id(a.org, a.permission))]
    else:
        policies = [full_access_policy(f'{a.prefix}_Admins_Integrations', f'{a.label} - Admins and Integrations', target, pk,
                                       a.profiles.split(','))]
    policies += [shell(f'{a.prefix}_{s}', f'{a.label} - {l}', p.get('description') or l, p['rules'][0]) for s, l, p in rules]
    before = {d: admin_count(a.org, d) for d in a.watch_dmo}
    print('admin baseline', before)
    created = []
    with Session(a.org) as s:
        existing = {p['apiName'] for p in s.policies()}
        for pol in policies:
            if pol['apiName'] in existing:
                print(pol['apiName'], 'exists, skipped'); continue
            r = s.call('createPolicy', {'policyUi': pol})
            print(pol['apiName'], r['state'], r.get('error') or '')
            if r['state'] == 'SUCCESS':
                created.append(pol['apiName'])
    for i in range(a.watch_minutes * 2):
        time.sleep(30)
        now = {d: admin_count(a.org, d) for d in a.watch_dmo}
        print(time.strftime('%T'), now, flush=True)
        if any(now[d] < before[d] for d in now):
            print('ADMIN LOST ROWS: removing the policies created in this run')
            with Session(a.org) as s:
                for api in reversed(created):
                    print(api, s.call('deletePolicyById', {'policyId': s.policy_id(api)})['state'])
            sys.exit(1)
    print('admin access unchanged; created:', created)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--org', required=True)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('rollout')
    r.add_argument('--object-key', required=True, help='pkCfdId:pkApiName:pkLabel of the restricted object')
    who = r.add_mutually_exclusive_group(required=True)
    who.add_argument('--permission', help='DeveloperName of the custom permission that grants full access (recommended)')
    who.add_argument('--profiles', help='comma-separated profile ids with full access (sandbox only; ignored by Data Q&A)')
    r.add_argument('--prefix', required=True)
    r.add_argument('--label', required=True)
    r.add_argument('--rule', action='append', required=True, help='Suffix=Label=captured.json (repeatable)')
    r.add_argument('--watch-dmo', action='append', default=[])
    r.add_argument('--watch-minutes', type=int, default=4)
    d = sub.add_parser('delete'); d.add_argument('api', nargs='+')
    c = sub.add_parser('admin-count'); c.add_argument('dmo', nargs='+')
    a = ap.parse_args()
    if a.cmd == 'rollout':
        rollout(a)
    elif a.cmd == 'delete':
        with Session(a.org) as s:
            for api in a.api:
                pid = s.policy_id(api)
                print(api, s.call('deletePolicyById', {'policyId': pid})['state'] if pid else 'not found')
    else:
        print({dmo: admin_count(a.org, dmo) for dmo in a.dmo})
