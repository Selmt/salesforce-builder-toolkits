# Gotchas: loading data into Life Sciences Cloud

Found while loading a legacy-CRM pilot into an LSC4CE v264 (Winter '27) sandbox with the Bulk API 2.0 via
`sf data upsert bulk` (project run 2026-11-26). Dated; re-check anything older than about three months.

## Before the load

| Symptom | Cause | Fix |
|---|---|---|
| `HealthcareProvider`, `CareSpecialty` and other LSC objects are invisible to the API user | The user has no LSC permission sets | Assign `LifeSciencesCore`, `HealthCloudPRM` and `LifeSciencesCommercialAdmin` (`sf org assign permset -n <Name> -b <user>`) |
| A plan lists a custom field (an MDM ID, a legacy account number, a status flag) that is not in the target | Plans are written from memory or another org | Describe the object in the target; drop absent fields from the load when no schema change is allowed, and list them as "not migrated" |
| Mapped picklist values are rejected | The target may have a single active value, for example `ProviderAffiliation.Role` had only `Affiliated Practice-Doctor-AAR` (2026-11-26) | Read the picklist from the describe; map every source value to an active one |
| Sharing differs from the plan | `ProviderAffiliation` was Private/Private while the plan expected Public Read/Write (2026-11-26) | Report it; changing OWD is a setup change that needs approval |

## During the load

| Symptom | Cause | Fix |
|---|---|---|
| `LineEnding is invalid on user data. Current LineEnding setting is LF` | Python's `csv` writes CRLF; `sf data * bulk` defaults to LF | Write CSVs with `lineterminator="\n"` (or pass `--line-ending CRLF`) |
| `Field name not found : <Field>` | The CSV header names a field the target does not have | Compare every header with the describe before the live run |
| `type must be specified for polymorphic foreign key field: Parent` | `ContactPointAddress.ParentId` points to Account or Individual | Header form `Account:Parent.SourceSystemIdentifier` (the dotted `Parent.Account.<field>` form was rejected) |
| `Foreign key external ID ... not found` for a whole object | The parent wave failed, so every child fails | Fix the first failing wave, then rerun; judge a run by its first failing wave |
| `HealthcareProviderSpecialty` has no account-style practitioner key | `PractitionerId` points to `Contact`, `AccountId` to `Account` | Load through `Account.<external id>`; resolving the practitioner contact needs the person account's `PersonContactId` |
| `You can't update the fields on a record that has Related Contact Point Address value set` | Creating a `ContactPointAddress` that sets `RelatedContactPointAddressId` and its own address fields in one upsert | Create standalone addresses, or create then link in a separate step |
| `ContactPointAddress.SourceSystemIdentifier` is only 40 characters | Standard field length | Keep key prefixes short or fall back to a hash |
| The summary says "dry-run" for loaded steps | The script skips its own post-load verification for insert-only steps | Query the org for counts; never trust the status column alone |
| `Account.SourceSystemIdentifier` is an ID lookup but not unique | Platform does not enforce uniqueness | Enforce uniqueness in the load script and quarantine duplicates |

## Choosing what to load

| Finding | Detail |
|---|---|
| `EngagementTopic` is not a general topic table | It requires `EngagementId` (`EngagementInteraction`, `MessagingSession` or `VoiceCall`); do not use it for visit topics |
| `Visit` needs a place | `PlaceId` (an address) and `PlannedVisitStartTime` are required; an HCP without a `ContactPointAddress` cannot get a visit |
| `ProviderVisitProdDetailing` needs a product | `ProductId` points to `LifeSciMarketableProduct` or `Product2`, and `ProviderVisitId` is required |
| `LifeSciMarketableProduct.Type` | Values: Brand, Market, Indication, TherapeuticArea, BrandIndication, Product. Seeded data builds Market, then TherapeuticArea and Brand under it, then Product (linked to a `Product2`) under a Brand |
| A pilot slice may have no visits | Selecting HCPs by market and recency gave 0 visit events; a visit pilot needs HCPs picked because they have visits |
| The legacy product catalog may be the wrong thing | In a diagnostics company the `Product2` catalog was instruments and SKUs; the product hierarchy referenced by call records matched what reps discuss and sell |

| Symptom | Cause | Fix |
|---|---|---|
| `ProviderVisit.Status` and `Channel` cannot be written | Bulk load fails with "Unable to create/update fields: Status" (then Channel); only `SourceSystemIdentifier` and `VisitId` are writable on create (2026-11-26) | Load the link only (`SourceSystemIdentifier` + `VisitId`); keep status and channel on `Visit` |
| `Individual` has no external id | Bulk results cannot map new Ids back to rows | Create with the sObject Collections REST call (results come back in input order), then set `Account.PersonIndividualId` for person accounts |
| `Event` cannot be used in a SOQL semi-join | "Entity 'Event' is not supported for semi join inner selects" when selecting HCPs that have events | Aggregate `WhoId` from `Event` first, then pass the ids as `Id IN (...)` |
| `DataUsePurpose` insert with `IsActive = true` fails | "You can only edit an inactive Data Use Purpose" | Leave `IsActive` out on create |
| Campaign blank `Type` becomes "Event" in the target | A match key that includes Type creates duplicate campaigns on every rerun | Match on name plus start date |
| `Campaign` is not creatable | The user lacks the Marketing User permission | Set `UserPermissionsMarketingUser` on the loading user (a user setting, no schema change) |
| `CampaignMember.Status` accepts only Responded and Sent | Source statuses are free text in many languages | Map from the source `HasResponded` flag |
| `Task.Status` has only Open and Completed | Cancelled and other states have no equivalent | Exclude them rather than forcing them into one of the two |

