# Runbook: migrating legacy CRM data into LSC

Method used for a pilot with zero schema changes (2026-11-26). Placeholders in `<angle brackets>`.

## 1. Pre-flight (read-only)

1. `.sf/config.json` or `sf org display -o <TARGET>`: confirm the org and say it.
2. Permission sets for the load user (see `GOTCHAS.md`).
3. For each object to write: describe, required fields, picklists, row count (`AGENT_INSTRUCTIONS.md` step 2).
4. Active currencies (`SELECT IsoCode FROM CurrencyType WHERE IsActive=true`). A single-currency target needs
   the source currency normalised or the extra currencies activated first.
5. Sharing (OWD) for provider objects, Account-Based Sharing, and the Admin Console trigger handlers
   (`HealthcareProviderHandler`, `HealthcareProviderSpecialityHandler`).

## 2. Keys: use the standard external ID, no custom fields

| Object | Upsert key |
|---|---|
| Account, ContactPointAddress, HealthcareProvider, HealthcareProviderSpecialty, ProviderAffiliation, CommSubscriptionConsent, ProviderVisit | `SourceSystemIdentifier` (standard, ID lookup) |
| CareSpecialty | `SpecialtyCode` |
| BusinessLicense | `Identifier` |
| Territory2 | `DeveloperName` (natural key per model) |

Write the legacy business ID with a short prefix (`<PREFIX>:HCP:<id>`). The prefix lets you roll back with
`LIKE '<PREFIX>:%'`. The raw Salesforce ID is not stored when no custom field is allowed.

## 3. Load order

CareSpecialty, Territory2 (parent first), Account (organisations), Account (HCP person accounts),
HealthcareProvider, HealthcareProviderSpecialty, ProviderAffiliation, ContactPointAddress, ContactPointEmail,
ContactPointPhone, BusinessLicense, CommSubscriptionConsent, ObjectTerritory2Association. Then, as a second
phase: Visit, ProviderVisit, product objects, ProviderVisitProdDetailing. After the load run the Admin Console
job **Align Account to Territory** to create `ProviderAcctTerritoryInfo` and shares.

## 4. Pilot then scale

1. Dry run with a small `--limit`: staged CSVs, 0 pre-flight blockers.
2. Header check: every CSV header against the describe, before the live run.
3. Live run of the same slice. Read the reconciliation: find the **first failing wave**, fix it, rerun. Upserts
   are idempotent, so reruns are safe.
4. Query the target for counts per object and compare with staging.
5. Only then scale. Check duplicate rules at volume.

## 5. Products: options

The product hierarchy has to be decided with the business, not guessed.

| Evidence to gather in the source | Why |
|---|---|
| Product nodes referenced by call records (visit products), counted | What reps discuss |
| Product groups on opportunity lines, counted | What is sold |
| Share of mentions covered by the top 25 nodes | Shows whether a curated list of 25 to 50 is enough |

Possible mapping into `LifeSciMarketableProduct` (a proposal, confirm first): top-level groups to Market or
TherapeuticArea, product lines to Brand, instruments or reagents to Product with a `Product2`. Price books are
usually not needed for a field-engagement demo.
