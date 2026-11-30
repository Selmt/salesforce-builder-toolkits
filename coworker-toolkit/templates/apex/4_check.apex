// Read-only check: object access and missing field reads for the objects the agent depends on.
// Edit the list; add your custom objects (for example 'Customer_Satisfaction__c').
Id ps = [SELECT Id FROM PermissionSet WHERE Name = 'sfdc_a360_sfcrm_data_extract' LIMIT 1].Id;
Map<String, Schema.SObjectType> g = Schema.getGlobalDescribe();
for (String o : new List<String>{ 'Account', 'Contact', 'Opportunity', 'Case', 'Event', 'Task', 'User', 'Territory2', 'UserTerritory2Association', 'ObjectTerritory2Association', 'Order', 'DatedConversionRate' }) {
    if (!g.containsKey(o)) { System.debug('@@C ' + o + ' not in org'); continue; }
    Set<String> perm = new Set<String>();
    for (Schema.SObjectField f : g.get(o).getDescribe().fields.getMap().values()) if (f.getDescribe().isPermissionable()) perm.add((o + '.' + f.getDescribe().getName()).toLowerCase());
    Set<String> have = new Set<String>();
    for (FieldPermissions fp : [SELECT Field FROM FieldPermissions WHERE ParentId = :ps AND SobjectType = :o AND PermissionsRead = true]) have.add(fp.Field.toLowerCase());
    Set<String> missing = perm.clone(); missing.removeAll(have);
    List<ObjectPermissions> op = [SELECT PermissionsRead, PermissionsViewAllRecords FROM ObjectPermissions WHERE ParentId = :ps AND SobjectType = :o];
    System.debug('@@C ' + o + ' object=' + (op.isEmpty() ? 'NONE' : 'read ' + op[0].PermissionsRead + '/viewAll ' + op[0].PermissionsViewAllRecords) + ' fields ' + have.size() + '/' + perm.size() + ' missing ' + String.join(new List<String>(missing), ',').left(250));
}
System.debug('@@C totals objects ' + [SELECT COUNT() FROM ObjectPermissions WHERE ParentId = :ps] + ' fields ' + [SELECT COUNT() FROM FieldPermissions WHERE ParentId = :ps]);
