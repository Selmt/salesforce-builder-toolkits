# Templates

Payloads that worked in a live org, with ids replaced by `{PLACEHOLDERS}`. Unified object names carry the
identity-resolution ruleset suffix of the target org (`Unifiedssot<Object>{RULESET}__dlm`); replace `{ACCOUNT_RULESET}`
and `{INDIVIDUAL_RULESET}` with yours (e.g. `Abc3`, `Abc2`), or drop the suffix for the default ruleset.

| File | Use |
|---|---|
| `activation_ua_to_ui.json` | `POST ssot/activations`: segment on Unified Account, activate on Unified Individual (6-hop membership path, Unified Individual → Contact Point Email contact path). One row per account × person. |
| `activation_ua_to_ua_email_order.json` | `POST ssot/activations`: Unified Account activation whose contact point is chosen by `filterLimit` on `ssot__EmailAddress__c` DESC (no `entityFilter`). |
| `send_flow_activation_hydration_probe.flow` | Activation-triggered Flow (Metadata API, package 68.0) with a Start-element Data Graph, a hydration decision and one Send Email per branch. Add a long Wait before the decision to test graph timing; add a guard decision before any real send. |
| `form_flow_tooling_version.json` | `POST /services/data/v68.0/tooling/sobjects/Flow` body creating a new version (`FullName <ApiName>-<n>`) of a Form-Triggered Flow that saves the answers as a Task via `{!$Form.<field>}`. |
| `subflow_find_contact.flow` | Autolaunched subflow returning `recordId` — the required first element of a Form-Triggered Flow that sends email. |
| `graph_on_custom_dmo.json` | `POST ssot/data-graphs` rooted on a custom Profile DMO (account × person) with Unified Account and Individual hops. |

CMS expression and data-provider snippets are inline in `runbook/02-data-graph-personalization.md`.
