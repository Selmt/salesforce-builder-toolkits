// Sets View All Fields on every object the Data Cloud Salesforce Connector permission set can read.
// Run after 1_objects_read_viewall.apex, repeatedly until "pending" stops falling; each run updates at most 150 rows.
// Objects that keep failing with LicenselessIntegrationPermConstrainer (ContractLineItem, Entitlement,
// EntitlementContact, ServiceContract, 2026-11-08) need their fields granted by 3_activity_user_fields_read.apex.
Id ps = [SELECT Id FROM PermissionSet WHERE Name = 'sfdc_a360_sfcrm_data_extract' LIMIT 1].Id;
List<ObjectPermissions> todo = [SELECT Id, SobjectType, PermissionsViewAllFields FROM ObjectPermissions
                                WHERE ParentId = :ps AND PermissionsRead = true AND PermissionsViewAllFields = false
                                ORDER BY SobjectType LIMIT 150];
for (ObjectPermissions op : todo) op.PermissionsViewAllFields = true;
Integer ok = 0; Map<String, Integer> errs = new Map<String, Integer>(); List<String> failed = new List<String>();
List<Database.SaveResult> res = Database.update(todo, false);
for (Integer i = 0; i < res.size(); i++) {
    if (res[i].isSuccess()) ok++;
    else { String m = res[i].getErrors()[0].getMessage().left(90); errs.put(m, (errs.containsKey(m) ? errs.get(m) : 0) + 1); if (failed.size() < 40) failed.add(todo[i].SobjectType); }
}
System.debug('@@V batch ' + todo.size() + ' ok ' + ok + ' errs ' + JSON.serialize(errs).left(500));
System.debug('@@V failed ' + String.join(failed, ','));
System.debug('@@V pending ' + [SELECT COUNT() FROM ObjectPermissions WHERE ParentId = :ps AND PermissionsRead = true AND PermissionsViewAllFields = false]);
