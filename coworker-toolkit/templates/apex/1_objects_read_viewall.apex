// Grants Read + View All Records on every queryable CRM object to the Data Cloud Salesforce Connector
// permission set. Sandbox / POC use only. Run twice: child objects need their parent granted first.
Id ps = [SELECT Id FROM PermissionSet WHERE Name = 'sfdc_a360_sfcrm_data_extract' LIMIT 1].Id;
Map<String, ObjectPermissions> existing = new Map<String, ObjectPermissions>();
for (ObjectPermissions op : [SELECT Id, SobjectType, PermissionsRead, PermissionsViewAllRecords FROM ObjectPermissions WHERE ParentId = :ps]) existing.put(op.SobjectType.toLowerCase(), op);
List<ObjectPermissions> toInsert = new List<ObjectPermissions>();
List<ObjectPermissions> toUpdate = new List<ObjectPermissions>();
for (Schema.SObjectType t : Schema.getGlobalDescribe().values()) {
    Schema.DescribeSObjectResult d = t.getDescribe(SObjectDescribeOptions.DEFERRED);
    String n = d.getName();
    if (!d.isQueryable() || d.isDeprecatedAndHidden() || n.endsWith('Share') || n.endsWith('History') || n.endsWith('Feed') || n.endsWith('ChangeEvent') || n.endsWith('__e') || n.endsWith('__mdt') || n.endsWith('__x') || n.endsWith('__b') || n.endsWith('__dlm') || n.endsWith('__dll') || n.endsWith('__chn')) continue;
    ObjectPermissions op = existing.get(n.toLowerCase());
    if (op != null) {
        if (!op.PermissionsRead || !op.PermissionsViewAllRecords) { op.PermissionsRead = true; op.PermissionsViewAllRecords = true; toUpdate.add(op); }
    } else {
        toInsert.add(new ObjectPermissions(ParentId = ps, SobjectType = n, PermissionsRead = true, PermissionsViewAllRecords = true));
    }
}
Integer ok = 0; Map<String, Integer> errs = new Map<String, Integer>(); List<String> sample = new List<String>();
List<Database.SaveResult> res = Database.insert(toInsert, false);
for (Integer i = 0; i < res.size(); i++) {
    if (res[i].isSuccess()) ok++;
    else { String m = res[i].getErrors()[0].getMessage().left(80); errs.put(m, (errs.containsKey(m) ? errs.get(m) : 0) + 1); if (sample.size() < 25 && !m.contains('restricted picklist')) sample.add(toInsert[i].SobjectType + ': ' + m); }
}
Integer updOk = 0;
List<Database.SaveResult> ures = Database.update(toUpdate, false);
for (Integer i = 0; i < ures.size(); i++) {
    if (ures[i].isSuccess()) updOk++;
    else System.debug('@@ UPD ' + toUpdate[i].SobjectType + ': ' + ures[i].getErrors()[0].getMessage().left(160));
}
System.debug('@@ candidates ' + toInsert.size() + ' inserted ' + ok + ' updated ' + updOk + '/' + toUpdate.size());
for (String m : errs.keySet()) System.debug('@@ ERR x' + errs.get(m) + ' ' + m);
System.debug('@@ sample ' + String.join(sample, ' | '));
