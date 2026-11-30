# 12. Recording customer visits for an employee agent

Found: Oct 2026, employee sales agent in the Salesforce Mobile App. Researched with field reports, Salesforce
Help and a read-only sandbox inspection on 21 Oct 2026. Licences and permissions were then assigned to
three sandbox users. **No recording has been tested on a phone yet**, so treat the setup steps as
unconfirmed until one is.

## Rule

- To record a rep's conversation with a customer, or the rep's own debrief after a visit, use the
  **In-Person Meeting Assistant** and **Post-Meeting Voice Notes** in the Salesforce Mobile App. Both
  are part of Conversation Insights (Einstein Conversation Insights).
- The transcript lands in `VideoCall` / `VideoCallTranscript`, linked to the visit `Event`. The agent
  reads it with a small Apex action and then proposes updates through the usual "propose, then
  confirm" flow.
- Agentforce Voice is not a recorder: it's a live conversation with the agent and stores no audio.
  Salesforce Meetings is the Zoom/Teams integration and isn't needed for visits in person.

## Why

- **In-Person Meeting Assistant:** live recording of the meeting, with a mandatory consent checkbox and
  speaker separation.
- **Post-Meeting Voice Notes:** a single-speaker debrief, so no consent step. It works from 1 hour
  before the meeting until 24 hours after it ends. GA on iOS and Android since app version 262.030
  (Jul 2026).
- **Licensing:**
  - Available in Enterprise, Unlimited and Agentforce 1 editions with Conversation Insights. Support
    confirmed no separate add-on is needed (2026-10-08).
  - Transcription uses no AI credits with the Agentforce for Sales add-on or Agentforce 1
    ([Considerations](https://help.salesforce.com/s/articleView?id=sales.eci_in_person_transcription.htm&type=5)).
- **Cloud transcription** starts 26 Oct 2026, with GA on 9 Nov
  ([release note](https://help.salesforce.com/s/articleView?id=release-notes.rn_mobile_hybrid_transcription.htm&release=264&type=5)).
  - It fixes the weak on-device accuracy, and the admin chooses hybrid, cloud only or on-device only.
  - Cloud mode has no device hardware requirement, and no extra contract is needed.
  - Audio then leaves the device, so the customer's data protection officer must decide before go-live.
- **The Speech-to-Text action** needs an audio file stored as a `ContentDocument`. The mobile app has
  no native way to produce one, and it consumes Flex Credits unless the user has unmetered user-based
  AI (Aug–Oct 2026).
- **Docs:**
  [Set Up In-Person Meeting Assistant](https://help.salesforce.com/s/articleView?id=xcloud.salesforce_app_transcription.htm&type=5),
  [Post-Meeting Voice Notes](https://help.salesforce.com/s/articleView?id=xcloud.salesforce_app_post_meeting_notes.htm&type=5),
  admin blogs from
  [6 Apr 2026](https://admin.salesforce.com/blog/2026/turn-conversations-into-data-with-the-in-person-meeting-assistant)
  and [27 Aug 2026](https://admin.salesforce.com/blog/2026/post-meeting-voice-notes-what-admins-need-to-know).

## How

### Org setup

1. **Turn on Conversation Insights.** Its `ConversationalIntelligence` settings include
   `enableCallCoaching`.
2. **Turn on In-Person Meetings in the UI:** Setup → Salesforce Go → Einstein Conversation Insights →
   Turn On In-Person Meetings. This also enables Post-Meeting Voice Notes.
   - The toggle isn't visible in the settings metadata. Re-retrieve the settings afterwards to see
     whether it can be scripted.
   - If it fails, "Try again" worked for another team.
3. **Optional:** `enableCallSummarization` and `enableGenECI`. Without them the Android mobile digest
   failed (2026-10-20). The
   agent itself only needs the raw transcript.
4. **Check the seller mobile experience is on** (`enableEnhancedSalesMobileExp`). The recording button
   only shows in the new seller version of the standard Sales Cloud app (Jul 2026).

### Per user (CLI works)

```bash
sf org assign permsetlicense -o <ORG> --name CallCoachingPsl --on-behalf-of <username>
sf org assign permset       -o <ORG> --name CallCoachingUserPsl --on-behalf-of <username>
sf org assign permset       -o <ORG> --name SalesCloudMobileUser --on-behalf-of <username>
```

- **Run Flows:** the transcribe button is Flow-backed, so users need Run Flows. Check it, because
  restricted sales profiles often lack it:
  `SELECT Assignee.Username, PermissionSet.Name FROM PermissionSetAssignment WHERE PermissionSet.PermissionsRunFlow = true AND Assignee.Username IN (...)`.
  Grant it through the edition's seller permission set group (for example `SalesCloudSellerUnlimited`)
  or a one-permission set. To assign a group, create a `PermissionSetAssignment` with
  `PermissionSetGroupId`.
- **Licence choice:** prefer the Conversation Insights licence (`CallCoachingPsl`) plus
  `CallCoachingUserPsl` over the free "Included" permission set. Support said the included one alone
  may not be enough.
- **Shell gotcha:** in zsh, `for u in $LIST` doesn't split a space-separated string. Write the names
  out in the `for` line.

### Phones

- **iPhone:** no hardware gate, but field reports disagree. iPhone 15 and 17 worked;
  an iPhone 11 and an iPhone 14 couldn't launch it. Help mentions only M4 iPads.
- **Android:** version 13 or later; 8 GB RAM and 6 cores are recommended.
- **Language:** the device language and region set the transcription language. English, Italian,
  German and French are supported.
- **Managed phones:** on MDM/VPN-managed phones, allowlist the model download host. A large customer
  was blocked by this (2026-10-20).
- **Known issues** (Sep–Oct 2026):
  - recording stops on an incoming call;
  - recordings over about 1.5 hours fail;
  - the transcript is lost if the user logs out before it syncs;
  - speakers get over-split.

### Test

1. Create an Event linked to an Account and a Contact, within 1 hour of its start.
2. Open it on the phone → Launch Assistant → consent box → Start → Stop → assign speakers → Save
   Meeting Notes.
3. Also test Post-Meeting Voice Notes.
4. Verify with SOQL that `VideoCall` and `VideoCallTranscript` records exist and that the user can
   read them.

**Check early** whether the new seller version of the app still shows the Agentforce panel and voice
button the users rely on. This is the biggest open risk.

### Agent side

Fields on `VideoCall`:
- `EventId` links the recording to the visit; `RelatedRecordId` can point to an Account, Contact,
  Opportunity or Visit.
- `VendorName` is `InPerson`; `MeetingType` is `SINGLE_USER` for a voice note.
- `OwnerId`, `StartDateTime`, `TranscribedLanguage`.

Fields on `VideoCallTranscript`:
- `VideoCallId` and `TranscriptContent` (up to 350,000 characters).
- `IsTranscriptTruncated` and `TranscriptCreationTimestamp`.

```sql
SELECT Id, EventId, StartDateTime, MeetingType, TranscribedLanguage FROM VideoCall
WHERE OwnerId = :userId AND VendorName = 'InPerson'
  AND (RelatedRecordId = :accountId OR EventId IN :accountEventIds)
  AND StartDateTime = LAST_N_DAYS:7
ORDER BY StartDateTime DESC LIMIT 1
```

Then query the transcript in a second query, without a subquery. Return a trimmed transcript to the
model, and pass `EventId` on, so that logging the visit completes the same Event. The standard
`getConvTscpForRecord` action only covers VoiceCall, MessagingSession and LiveChatTranscript records,
not video calls.

## Conflicting guidance

- **Help** says In-Person Meeting Assistant needs recent devices (M4 iPads are named). The former product team
  says cloud transcription removes the hardware requirement. Test on the customer's actual phones.
