#!/usr/bin/env python3
"""Call the Data 360 Data Governance controller (the Aura actions behind the Policy Builder UI).

Use this when the public /ssot/data-governance/access-policies API returns NOT_FOUND (it does in most orgs). It logs in
through `sf org open --url-only`, opens the Data Governance page in headless Chromium, captures one real getPolicies
request for the session's aura.context/aura.token, and then posts any DataGovernanceController action.

Actions seen: getPolicies, getPolicyById(policyId), createPolicy(policyUi), updatePolicy(policyUi),
deletePolicyById(policyId), getAvailableHierarchiesForDataSpace(dataSpace), retryPolicySync(policyId),
getSingleElementOffCoreSyncStatus(elementId).

    python3 dg_session.py -o <org> list
    python3 dg_session.py -o <org> get <policyId|apiName>
    python3 dg_session.py -o <org> hierarchies            # role / territory / manager hierarchy ids
    python3 dg_session.py -o <org> call <action> '<json params>'
"""
import argparse, json, subprocess, sys, urllib.parse
from playwright.sync_api import sync_playwright

CONTROLLER = 'serviceComponent://ui.cdp.components.controllers.dataGovernance.DataGovernanceController/ACTION$'


def org_urls(org):
    """(frontdoor url, lightning base url) for an sf CLI org alias."""
    d = json.loads(subprocess.run(['sf', 'org', 'open', '-o', org, '--url-only', '--json'],
                                  capture_output=True, text=True).stdout)['result']
    host = urllib.parse.urlparse(d['url']).netloc
    light = 'https://' + host.replace('.my.salesforce.com', '.lightning.force.com')
    return d['url'], light


class Session:
    def __init__(self, org):
        self.org = org

    def __enter__(self):
        url, self.light = org_urls(self.org)
        self._p = sync_playwright().start()
        self._b = self._p.chromium.launch(headless=True)
        self.ctx = self._b.new_context()
        page = self.ctx.new_page()
        self.form = None

        def grab(req):
            body = req.post_data or ''
            # The action name is in the POST body. The policies page URL does not contain it.
            if self.form is None and 'aura.context' in body and 'getPolicies' in body:
                self.form = dict(urllib.parse.parse_qsl(body))
        page.on('request', grab)
        page.goto(url, wait_until='domcontentloaded')
        page.wait_for_timeout(4000)
        page.goto(f'{self.light}/lightning/n/standard-DataGovernance?c__selectedNavItem=policies', wait_until='domcontentloaded')
        for _ in range(20):
            if self.form:
                break
            page.wait_for_timeout(1000)
        if not self.form:
            # Some orgs never call getPolicies from that tab. The policy builder does send Aura on load.
            page.goto(f'{self.light}/runtime_cdp/dataGovernancePolicyBuilderApp.app?mode=create&policyType=Security',
                      wait_until='domcontentloaded')
            def grab_any(req):
                body = req.post_data or ''
                if self.form is None and 'aura.context' in body and 'aura.token' in body:
                    self.form = dict(urllib.parse.parse_qsl(body))
            page.on('request', grab_any)
            for _ in range(25):
                if self.form:
                    break
                page.wait_for_timeout(1000)
        if not self.form:
            raise SystemExit('could not capture the Data Governance session (is Data Governance enabled for this user?)')
        return self

    def call(self, action, params):
        form = dict(self.form)
        form['message'] = json.dumps({'actions': [{'id': '1;a', 'descriptor': CONTROLLER + action,
                                                   'callingDescriptor': 'UNKNOWN', 'params': params}]})
        r = self.ctx.request.post(f'{self.light}/aura?r=99&aura.DataGovernance.{action}=1',
                                  form=form, headers={'Content-Type': 'application/x-www-form-urlencoded'})
        body = r.text()
        try:
            act = json.loads(body.replace('while(1);', '', 1))['actions'][0]
        except Exception:
            return {'state': 'PARSE_ERROR', 'status': r.status, 'body': body[:1500]}
        return {'state': act.get('state'), 'returnValue': act.get('returnValue'), 'error': act.get('error')}

    def policies(self):
        return self.call('getPolicies', {'searchString': '', 'offset': 0, 'limit': 2000})['returnValue'] or []

    def policy_id(self, id_or_api):
        if id_or_api.startswith('9ga'):
            return id_or_api
        return next((p['id'] for p in self.policies() if p['apiName'] == id_or_api), None)

    def __exit__(self, *exc):
        self._b.close()
        self._p.stop()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('-o', '--org', required=True)
    ap.add_argument('cmd', choices=['list', 'get', 'hierarchies', 'call'])
    ap.add_argument('args', nargs='*')
    a = ap.parse_args()
    with Session(a.org) as s:
        if a.cmd == 'list':
            for p in s.policies():
                print(p['apiName'], p['id'], p.get('label'))
        elif a.cmd == 'get':
            print(json.dumps(s.call('getPolicyById', {'policyId': s.policy_id(a.args[0])}), indent=1))
        elif a.cmd == 'hierarchies':
            print(json.dumps(s.call('getAvailableHierarchiesForDataSpace', {'dataSpace': 'default'}), indent=1))
        else:
            print(json.dumps(s.call(a.args[0], json.loads(a.args[1]) if len(a.args) > 1 else {}), indent=1))
