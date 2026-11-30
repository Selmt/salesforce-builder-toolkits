# Policy patterns

Proven designs for "Data 360 should show each user what they see in core / CRM Analytics". Every pattern is one
policy per object with one rule, plus the full-access policy for admins and integration users on the same object.

## 0. Full access (always, per restricted object)

- Record, Allow, object X; record condition: primary key Has Value.
- Users: any of Profile ID = System Administrator / integration profiles (Platform Integration, Analytics Cloud
  Integration and Security, Sales Insights, SalesforceIQ…). List active profiles first:
  `SELECT Profile.Name, ProfileId, COUNT(Id) FROM User WHERE IsActive = true GROUP BY Profile.Name, ProfileId`.
- Built by `policies.py` (`full_access_policy`).

## 1. Account: territory roll-up OR role hierarchy (core sharing)

- OR of:
  - `Account > Owner` Is Hierarchically Above In Role Hierarchy (own + subordinates' accounts);
  - join block: Account Territory (AT.AccountId = Account.Id) → Territory Ancestor (TA.TerritoryId = AT.Territory2Id)
    → User Sales Territory (UT.SalesTerritoryId = TA.AncestorTerritoryId), filter UT.User = `User > User Id`.
- Helper: `territory_ancestor` (territory × every ancestor incl. itself). Without it, managers whose accounts sit in
  child territories see nothing (3-join limit, no hierarchy operator in joins).
- Spec: `templates/capture-specs/account_territory_role.json`.

## 2. Account-linked objects (Opportunity, Case, Visit, Account Contact)

- Same as 1 with the object's owner field (Opportunity OwnerUser, Case Assigned User, Visit Visitor Record, Account
  Contact Owner) and the object's account field in JOIN 1 (Opportunity CustomerAccount, others Account).
- Not covered: "account owned by a subordinate" for child records (would need the hierarchy operator inside a join).
- Spec: `templates/capture-specs/child_object_territory_role.json`.

## 3. Fact table keyed by an external customer number (e.g. SAP sales)

- Territory branch: Customer Territory (CT.CustomerKey = fact key) → User Sales Territory (UT.SalesTerritoryId =
  CT.TerritoryId), filter UT.User = current user. Helper `customer_territory` pre-joins Account + Account Territory +
  Territory Ancestor to stay within 3 joins.
- Spec: `templates/capture-specs/fact_customer_territory.json`.

## 4. Country by role (CRM Analytics Country2Role pattern)

- CRM Analytics: `('Country2Ro.role.Roles' == "$User.UserRoleId" || 'Country2Ro.RoleId' == "$User.UserRoleId")` =
  users in the mapped role **or above it**. On sales datasets it often applies only when `inSFDC == "0"` (customer not
  in CRM); the main branch is territory (pattern 3).
- Data 360: join Non-CRM Customer (fact key) → Country Role Access (country), filter CR.RoleId = `User > User Role Id`.
  Helpers `noncrm_customer` and `country_role_access` (mapping embedded in SQL from a JSON export of the CRM Analytics
  mapping dataset; rerun `update` after a mapping change).
- Separate policy from pattern 3 (one join block per rule).
- Spec: `templates/capture-specs/fact_noncrm_country_role.json`.

## Not reproducible (state it to the customer)

- CRM Analytics "rep territory role" branches (`repTerr.userTerr…sec.Roles`) need the rep's territory on the fact row.
- Sharing rules to specific roles/groups (e.g. "all accounts for role X"): Users tab cannot filter on role; use a
  profile, permission set ("Assigned Permission") or department marker instead.
- Objects without an account or owner link (e.g. the Individual DMO) stay open unless restricted separately.

## Choosing the design

1. Read the CRM sharing model (OWD, role hierarchy, territories, sharing rules) and the CRM Analytics predicates of
   the datasets actually queried (`crma_predicates.py`).
2. Count what each test persona sees in core, then reproduce the same numbers with Data 360 SQL **as admin** using the
   planned joins. Only build the policy when the SQL matches core.
3. Check hierarchy depth (territory and role) to size the helper tables, and check the territory/user-territory
   streams for stale rows.
4. Keep user-side values in join filters to `User > User Id` and `User > User Role Id`, which the patterns above
   use and which worked in October 2026. Other user attributes (Company Name, for example) inside a join filter of a
   record-level policy are not evaluated, per bugs (Oct 2026).
