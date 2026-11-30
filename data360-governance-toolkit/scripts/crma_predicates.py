#!/usr/bin/env python3
"""List the row-level security predicates of all CRM Analytics datasets, grouped by predicate. Read these before
designing Data 360 policies "like CRM Analytics": the dataset that is actually queried is the specification.

    python3 crma_predicates.py -o <org> [name-filter]

How to read the usual patterns ('X.Roles' is a flattened list of the ANCESTOR roles of X's role):
  'acct.sec.allTerr.userTerr.Global_All.Id' == "$User.Id"   users assigned to the account's territory or any parent
  'owner.Roles' == "$User.UserRoleId"                        users ABOVE the owner's role (managers)
  'Country2Ro.role.Roles' == "$User.UserRoleId" || 'Country2Ro.RoleId' == "$User.UserRoleId"
                                                              users in the mapped role or ABOVE it
"""
import argparse, collections, html, json, subprocess
from concurrent.futures import ThreadPoolExecutor


def get(org, path):
    out = subprocess.run(['sf', 'api', 'request', 'rest', '-o', org, f'/services/data/v64.0/wave/{path}'],
                         capture_output=True, text=True).stdout
    try:
        return json.loads(out)
    except ValueError:
        return {}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--org', required=True)
    ap.add_argument('filter', nargs='?', default='')
    a = ap.parse_args()
    datasets = [d for d in get(a.org, 'datasets?pageSize=200').get('datasets', [])
                if d.get('currentVersionId') and a.filter.lower() in d['name'].lower()]

    def predicate(d):
        v = get(a.org, f"datasets/{d['id']}/versions/{d['currentVersionId']}")
        v = v[0] if isinstance(v, list) and v else v
        return d, (v or {}).get('predicate')

    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(predicate, datasets))
    groups = collections.defaultdict(list)
    for d, p in results:
        if p:
            groups[html.unescape(p)].append(f"{d['name']} (last queried {str(d.get('lastQueriedDate'))[:10]})")
    print(f'{len(datasets)} datasets, {sum(1 for _, p in results if p)} with a predicate\n')
    for p, names in sorted(groups.items(), key=lambda x: -len(x[1])):
        print(f'[{len(names)}] ' + '; '.join(names[:5]))
        print('   ' + p + '\n')
