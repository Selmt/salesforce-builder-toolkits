# BYOC Customer Profile — <CUSTOMER / USE CASE>

Fill this in per engagement before building. Keep it next to the package.

## Target org

| | |
|---|---|
| Org tag / alias | `<tag>` |
| Username | `<user@example.com>` |
| Org ID | `<00D...>` |
| My Domain | `<...my.salesforce.com>` |
| Instance / edition | `<POD · edition · prod|sandbox>` |
| Data space | `default` |

Confirm against `.sf/config.json` before any deploy. State the org explicitly in
chat before the first write: "Deploying to **<alias>** (`<username>`). Proceeding."

## Package

| | |
|---|---|
| Package dir | `code-extensions/<package>/` |
| Code Extension name | `<Name>` |
| Transform name | `<Name>` |
| Read pattern | `DLO-to-DLO` \| `DMO-to-DMO` |
| Output object | `<Name>__dlm` \| `<Name>__dll` |
| CPU size | `CPU_L` \| `CPU_XL` \| `CPU_2XL` \| `CPU_4XL` |
| Write mode | `OVERWRITE` |

## Decision universe

| | |
|---|---|
| Universe object | `<Unified Link / Unified Individual DMO>` |
| Universe key | `<UnifiedRecordId__c>` |
| Approx size | `<n>` members |
| FK to profile | `<UnifiedIndividualId__c>` (must stay `Transform`) |
| PK field | `<UnifiedIndividualId__c>` |
| PK key qualifier → | `<DecisionFactId__c>` (redundant/throwaway; becomes `System`) |

## Sources

| Source object | Grain | Join path to universe | Time window | Match rule |
|---|---|---|---|---|
| `<...>` | `<...>` | `<...>` | `<...>` | `<exact / prefix-N>` |

## Categories / rules (source of truth: `payload/files/decision_rules.json`)

| Category | SKUs / keys | Email name |
|---|---|---|
| `<...>` | `<...>` | `<...>` |

## Downstream

| | |
|---|---|
| Relationship | `<FK> → <UnifiedIndividual__dlm>.<key>` · OneToOne |
| Data graph | `<name>` |
| Flow / segment | `<name>` (`<version id>`) |
| Retained-for-rollback assets | `<CIs, segments, graph, flow>` |
| Snapshot path | `data360-backup/<ts>_<tag>_<usecase>_pre/` |

## Schedule + acceptance

- Schedule slot: `<cron / dependency order>`
- Acceptance fixtures (known individuals + expected branch): `<...>`
