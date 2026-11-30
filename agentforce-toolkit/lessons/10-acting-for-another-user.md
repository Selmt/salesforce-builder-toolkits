# 10. Acting for another user, and the running user's access

Found: Oct 2026, employee sales agent used by reps, key account managers and their managers.

## Rule

An employee agent runs as the logged-in user. Write every action so it is correct for that user, and
explicit when it works on behalf of someone else.

1. **Time zones.** When an action books or plans for a named person, build datetimes in that person's
   `TimeZoneSidKey`, not the running user's and not GMT.
2. **Ownership.** When booking for someone else, set the owner (or assignee) explicitly to that
   person. Records default to the running user.
3. **Field access.** Before reading any field that some profiles can't see, check it with
   `isAccessible()` and degrade, or compute the value another way. Never let one unreadable field fail
   the whole action.
4. **Test as each persona.** The admin who builds the agent sees every field and record (lesson 06).
5. **Static SOQL is not safe either.** Agent actions run with the user's field access: a static query on a field the
   user can't read fails at runtime with `No such column '<Field>' on entity '<Object>'`, even though it compiled.
   Typical culprits are roll-up summaries and admin-only fields (seen Oct 2026 on an opportunity product count). Build
   the query dynamically and add the field only when `isAccessible()`; list the hidden fields per persona with
   `SELECT FieldDefinition.QualifiedApiName FROM UserFieldAccess WHERE User.Id = '<userId>' AND
   FieldDefinition.EntityDefinition.QualifiedApiName = '<Object>' AND IsAccessible = false`.

## Why

- Visits a user booked for a named colleague were owned by the user who asked, so they didn't appear
  in the colleague's calendar. Times built in the running user's zone land at the wrong hour for a
  colleague in another zone.
- A territory analysis worked for the admin and failed for every rep: it queried
  `Opportunity.LastStageChangeInDays`, which the rep profiles couldn't read, and the whole answer
  failed instead of just that column.
- Some rep profiles can't create Cases. An agent that offers "raise a ticket" to them promises a step
  that will fail.

## How

Wall-clock time in a given user's time zone:

```apex
public static TimeZone userTimeZone(Id userId) {
    return TimeZone.getTimeZone([SELECT TimeZoneSidKey FROM User WHERE Id = :userId].TimeZoneSidKey);
}

/** The instant at which the wall clock in tz shows day + t. */
public static Datetime atLocal(Date day, Time t, TimeZone tz) {
    Datetime asGmt = Datetime.newInstanceGmt(day, t);
    Datetime guess = asGmt.addSeconds(-tz.getOffset(asGmt) / 1000);
    return asGmt.addSeconds(-tz.getOffset(guess) / 1000);   // second pass handles DST boundaries
}
```

Book for the named person:

```apex
Id ownerId = targetUserId != null ? targetUserId : UserInfo.getUserId();
TimeZone tz = userTimeZone(ownerId);
insert new Event(OwnerId = ownerId, WhatId = accountId,
                 StartDateTime = atLocal(day, Time.newInstance(9, 0, 0, 0), tz), DurationInMinutes = 60);
```

Degrade on field access instead of failing:

```apex
Boolean activityVisible = Schema.SObjectType.Opportunity.fields.LastActivityDate.isAccessible();
String soql = 'SELECT Id, Name, StageName' + (activityVisible ? ', LastActivityDate' : '') + ' FROM Opportunity WHERE ...';
// Days in stage: computed from a stage-change date (here from Data 360) rather than LastStageChangeInDays.
```

Tell the agent what the user can do. Have the context action return a short "what this user can do"
section (for example "can't raise new tickets"), and instruct the agent never to offer a step the
context says the user can't perform, and to offer an alternative (a task, a note on an existing
record) instead.

When the agent resolves "my territory" or "my team", derive it in Apex from the running user
(territory assignments, role, or ownership), and pass it explicitly to any query surface that doesn't
apply CRM sharing itself (lesson 08).
