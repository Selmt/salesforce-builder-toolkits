# Rollout checklist: Data 360 row-level security

Copy into the project and fill in.

## Before

- [ ] Target org confirmed: `<alias>` (`<username>`), sandbox: yes / no
- [ ] Customer agreed the design per object (who sees what, who keeps full access)
- [ ] CRM Analytics predicates read for the datasets in use (`crma_predicates.py`), logic written down
- [ ] Allow-all policy backed up (`dg_session.py get AllDataAccessRuleset > backup.json`)
- [ ] Territory2 / UserTerritory2Association streams full-refreshed, 10-day full refresh set, counts = CRM
- [ ] Hierarchy depth checked (territory: ___ levels, role: ___ levels)
- [ ] Full-access profiles listed (ids): ___
- [ ] Personas and expected counts per object (SQL as admin = core):

| Persona | Object | Expected (SQL) | Core |
|---|---|---|---|
| | | | |

## Helper tables

| Table | Rows | Unique Id | Schedule | DMO mapped |
|---|---|---|---|---|
| Territory_Ancestor | | | | |

## Per object

| Object | Captured payload file | Full-access created | Restricted created | Admin count unchanged after 4 min |
|---|---|---|---|---|
| | | | | |

## After

- [ ] Each persona tested as the user (agent panel / query) = expectation
- [ ] Every new policy opens in the Policy Builder without error
- [ ] Effects communicated (e.g. reps no longer see country-wide figures; objects left open)
- [ ] Payloads, scripts and a status note committed to the project repo
