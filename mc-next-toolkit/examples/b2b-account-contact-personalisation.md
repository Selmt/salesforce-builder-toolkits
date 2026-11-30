# Worked example — B2B account × contact personalisation, Oct 2026

A B2B consumer-goods foodservice portal. Requirement: a person linked to several accounts gets **one email per account**,
with account-specific content (at-risk score, programme sign-up), personalised from Data 360, and landing pages / forms
that recognise the visitor. Orgs: a dev sandbox and a preprod sandbox. Full logs live in the customer project (test logs
for the account-contact sends, Get Data Graph tests, the `sftoken` form test and the unified account-contact solution).

## Results by test

| Test | Setup | Result |
|---|---|---|
| Account Contact activation | segment UA, activate Account Contact | fans out, duplicates included; Flow typed as UA fails reading fields |
| Custom DMO `Unified_AccountContact__dlm` | transform: one row per UA × UI, key `UA|UI` | exactly one email per account; engagement id = composite key |
| UA → UI activation (Test 11) | segment UA, activate UI | 3 audience rows for a person on 3 accounts, same row key; MC Next sends one email per row |
| UA activation + UI graph (run 5) | Flow on UA with a product-recommendations graph | sent; **not hydrated**; engagement id = UA id |
| UI activation (run 4) | segment + activate UI | engagement / token id = source Individual → landing page recognises the visitor |
| Data Graph on custom DMO (run 7) | graph rooted on the account × person DMO | accepted as root; lookup by composite key returns the right account and person; page test pending |
| Activation data in email (run 7) | `sfdc_cms__activationDataDataProvider` key `Activation` | email rendered and sent; link values pending |
| Sign-up form copy (run 6) | dev form + page → preprod, Data Graph expressions in form text | page parses expressions (blank for anonymous); answers only saved once the Form Flow writes a Task |
| Form submissions in Data 360 | — | only device-to-known identity rows; no `form-submit` stream in either org |

## Decisions taken
- Recipient grain: custom account × person DMO (proven), with UA → UI activation as the candidate replacement once the
  Flow start-object fix lands.
- Personalisation: activation attributes first; landing pages from the person graph (person-keyed sends) or a graph rooted
  on the activated custom DMO (account context).
- At-risk fields: computed into one record per Unified Account in a transform (multiple ERP accounts per Unified Account
  make the raw relationship one-to-many).
- Sign-up forms: answers saved as a Task by the Form Flow; submitter via hidden id field + subflow `recordId`; pre-fill is not available.

## Defects found in customer configuration
- Sign-up Form Flow "Get Contact who submitted" filtered only `Id is not null` (arbitrary Contact); the account-team
  lookup compared `AccountTeamMember.Id` with the Account Id.
- An activation consent filter matched `Opt-Out` instead of `Opt-In` (found in a partner analysis, Sept 2026).

## Personalisation fixes (Oct 2026)

See `runbook/07-personalization-howto.md` for the rules. Concrete cases from the dev sandbox:

- **Programme sign-up invite email**, sent from a Unified Account activation:
  - added the activation data source;
  - first name, last name and HashedContactId read from the `Individual` list;
  - account name and Hashed Account Id read with **encoded** names: `"Account_32Name"`, `"Hashed_95AccountId"`.

  The plain names (`"Account Name"`, `"Hashed_AccountId"`) rendered empty; the encoded ones filled. The Flow's old
  content-variable mappings had to be removed.
- **At-risk customers email 1**:
  - It uses a lookup Data Graph source registered as `At_Risk_DG`, keyed by `{{$content.unifiedIndId}}`.
  - The handlebars read `@root "$dataGraph"`, which doesn't exist in that email, so the `{{#each}}` loop around the
    button produced nothing.
  - Fix: use `@root "At_Risk_DG"`, map `unifiedIndId` in the Flow, and keep the `concat 'https://' …` link
    workaround.
- **Preview** never fills activation data or lookup sources without a key. Real tests went through guarded Flows on
  dedicated "TEST" segments.
