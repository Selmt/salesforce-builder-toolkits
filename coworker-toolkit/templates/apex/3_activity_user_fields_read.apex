// Event, Task and User have no grantable object permission row; grant Read on their fields only.
Id ps = [SELECT Id FROM PermissionSet WHERE Name = 'sfdc_a360_sfcrm_data_extract' LIMIT 1].Id;
List<String> slice = new List<String>{ 'Event', 'Task', 'User' };
Set<String> have = new Set<String>();
for (FieldPermissions fp : [SELECT Field FROM FieldPermissions WHERE ParentId = :ps AND SobjectType IN :slice]) have.add(fp.Field.toLowerCase());
Map<String, Schema.SObjectType> g = Schema.getGlobalDescribe();
List<FieldPermissions> ins = new List<FieldPermissions>();
for (String o : slice) {
    Schema.SObjectType t = g.get(o);
    if (t == null) continue;
    for (Schema.SObjectField f : t.getDescribe().fields.getMap().values()) {
        Schema.DescribeFieldResult d = f.getDescribe();
        if (!d.isPermissionable()) continue;
        String key = o + '.' + d.getName();
        if (have.contains(key.toLowerCase())) continue;
        ins.add(new FieldPermissions(ParentId = ps, SobjectType = o, Field = key, PermissionsRead = true, PermissionsEdit = false));
    }
}
Integer ok = 0; Map<String, Integer> errs = new Map<String, Integer>();
for (Database.SaveResult r : Database.insert(ins, false)) {
    if (r.isSuccess()) ok++; else { String m = r.getErrors()[0].getMessage().left(70); errs.put(m, (errs.containsKey(m) ? errs.get(m) : 0) + 1); }
}
System.debug('@@R fields ' + ins.size() + ' ok ' + ok + ' errs ' + JSON.serialize(errs).left(400));
