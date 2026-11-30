# 17. Territory scope for "my territory" questions

Found: Oct 2026, employee sales agent on Enterprise Territory Management, with Data 360 access
policies that use the territory tree. Checked in a sandbox on 21 Oct 2026.

## Rule

- "My territory" means the user's assigned territories **plus every territory below them**, whatever
  the user's role in the territory. Use the same scope in every action, the Data 360 access policies
  and CRM Analytics, so that figures agree.
- Don't decide the scope from `UserTerritory2Association.RoleInTerritory2`. Role values are
  customer-defined and many: "Territory Manager", "Manager", "Manager Deputy", "DSO Key Account
  Manager", "DSO Customer Success Manager", "Clinical Advisor", "Inside Sales", or empty. Use the role
  only for extras, such as ranking the Territory Managers under a manager.
- Test with a user assigned to a parent territory, not only with leaf-territory reps.

## Why

- **The bug:** the territory action expanded to child territories only when the role started with
  "Manager".
- **Who it hit:** a DSO account manager assigned to the country's top territory with the role "DSO
  Customer Success Manager". She was treated as the owner of that node alone.
- **The numbers:** 903 accounts on the node itself, against 29,847 in the node plus its 21
  descendants (4 levels). The agent answered "one territory, 887 accounts" and "nothing is
  declining", while the Data 360 policies gave her the whole tree.
- **Why testing missed it:** testing with a leaf-territory rep and a manager looked fine. That user
  shape had never been tested.
- **The scale:** the org had about 370 active assignments with a role outside "Territory Manager" and
  "Manager".

## How

Collect the scope, then expand it down the tree:

```apex
Set<Id> assigned = new Map<Id, UserTerritory2Association>(...).keySet(); // or collect Territory2Id
Set<Id> scope = new Set<Id>(assigned), level = new Set<Id>(assigned);
for (Integer depth = 0; depth < 10 && !level.isEmpty(); depth++) {
    level = new Map<Id, Territory2>([SELECT Id FROM Territory2
        WHERE ParentTerritory2Id IN :level AND Territory2ModelId = :activeModelId]).keySet();
    scope.addAll(level);
}
```

- Filter on the active territory model, and expand until no children are left. Use a loop bound
  well above the real depth, not a guessed one.
- For large scopes (tens of thousands of accounts), aggregate in Data 360 or with aggregate SOQL, not
  by loading account rows.
- Report the scope back in the answer ("<Country> and 21 territories below it, 29,847 accounts"), so a
  wrong scope is visible to the user.

Check a user's scope by hand before and after a change:

```apex
// assigned territories, depth, and accounts directly vs. in the tree
UserTerritory2Association a = [SELECT Territory2Id, RoleInTerritory2 FROM UserTerritory2Association
    WHERE UserId = :userId AND IsActive = true LIMIT 1];
// ... expand as above, then:
[SELECT COUNT() FROM ObjectTerritory2Association WHERE Territory2Id = :a.Territory2Id];
[SELECT COUNT_DISTINCT(ObjectId) n FROM ObjectTerritory2Association WHERE Territory2Id IN :scope];
```

The count for the whole tree should equal what the Data 360 policy returns for the same user (see the
governance toolkit).
