# Data 360 SSOT DMO Catalog

Quick reference for the standard data model objects (DMOs) that Data 360 ships. Use it when designing a
data model: check here for a standard DMO before creating a custom one.

Source: [Salesforce DMO mapping guide — SSOT DMOs](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-datamodelobjects.html).
API names and categories were verified against a live org (a customer POC org, API v66.0, 2026-10-03).

## Naming

| Pattern | Meaning |
|---|---|
| `ssot__<Name>__dlm` | Standard SSOT DMO (released before January 2026) |
| `<Name>_std__dlm` | Standard DMO released after January 2026 (new suffix, no `ssot__` prefix) |
| `<Name>__dlm` | Custom DMO you create |
| `ssot__<Field>__c` | Standard field on a standard DMO; custom fields you add are `<Field>__c` |

## How to use this list

- **Category** is fixed for Profile DMOs such as Individual. Most others show `—` (unassigned) until the
  first mapping, which sets Engagement or Other. Engagement needs an event-time field.
- **A DMO in this list is not necessarily populated.** A DMO only exists as a queryable table after
  something is mapped to it. `GET /services/data/v66.0/ssot/data-model-objects/<name>__dlm` returns the
  field list either way. `SELECT COUNT(*) FROM <name>__dlm` fails with "table does not exist" until a
  mapping exists.
- **You can add custom fields to standard DMOs.** Prefer extending a standard DMO that fits the grain over
  creating a near-duplicate custom DMO.
- **The org has far more standard DMOs than this page lists** (about 890 in a typical org, including
  industry clouds). `GET /ssot/data-model-objects?limit=200&offset=N` pages through them; offset is capped
  at 800, so look up the rest by name.

## Useful standard DMOs that are not on the doc page

All verified in a live org.

| DMO | API name | Typical use |
|---|---|---|
| Digital Content | `ssot__DigitalContent__dlm` | Content asset, document, video (Id, Name, Type, IsManaged) |
| Media Engagement | `ssot__MediaEngagement__dlm` | Individual consumed digital content or media (DigitalContentId, IndividualId, EngagementDateTime, EngagementType, device and page fields) |
| Activity | `ssot__Activity__dlm` | Sales activity: Task, Event, email, meeting (Account, Contact, Lead, ActivityType, ActivityDateTime, Subject) |
| Activity Participant | `ssot__ActivityParticipant__dlm` | Who took part in an activity |
| User Group Relationship | `ssot__UserGroupRelationship__dlm` | User ↔ user group membership |
| Electronic Media | `ssot__ElectronicMedia__dlm` | Media item (URL, type, provider, content category) |
| Content Document | `ssot__ContentDocument__dlm` | Salesforce Files style document |
| Engagement Channel | `ssot__EngagementChannel__dlm` | A channel instance (Name, Type, Country) |
| Engagement Channel Action | `ssot__EngagementChannelAction__dlm` | Action vocabulary (open, click, view …) |
| In Person Engagement | `ssot__InPersonEngagement__dlm` | Attendance at an in-person meeting |
| Channel Engagement | `ssot__ChannelEngagement__dlm` | Outbound communication (email, voice, social …) |
| Engagement Action | `ssot__EngagementAction__dlm` | Generic engagement action with device, browser, link fields |
| Enterprise User | `ssot__EntpUser__dlm` | Enterprise identity for a user |
| Unified Individual / Link | `UnifiedssotIndividual<RulesetId>__dlm`, `UnifiedLinkssotIndividual<RulesetId>__dlm` (e.g. `…Main__dlm`) | Identity-resolution output, named per ruleset ID and created by the ruleset rather than mapped. Account follows the same pattern. |

## SSOT DMOs on the doc page

### A

| DMO | API name | Category in a live org |
|---|---|---|
| [Account](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-account-dmo.html) | `ssot__Account__dlm` | Profile |
| [Account Contact](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-account-contact-dmo.html) | `ssot__AccountContact__dlm` | Profile |
| [Affiliation](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-affiliation-dmo.html) | `ssot__Affiliation__dlm` | Other |
| [Agent Service Presence](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-agent-service-presence-dmo.html) | `ssot__AgentServicePresence__dlm` | — |
| [Agent Work](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-agent-work-dmo.html) | `ssot__AgentWork__dlm` | — |
| [Agent Work Skill](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-agent-work-skill-dmo.html) | `ssot__AgentWorkSkill__dlm` | — |
| [Applicant](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-applicant-dmo.html) | `ssot__Applicant__dlm` | — |
| [Asset Service Level Objective](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-asset-service-level-objective-dmo.html) | `ssot__AssetServiceLevelObjective__dlm` | — |
| [Asset Service Level Objective Consequence](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-asset-service-level-objective-consequence-dmo.html) | `ssot__AssetServiceLevelObjectiveConsequence__dlm` | — |
| [Authorization Form](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-authorization-form-dmo.html) | `ssot__AuthorizationForm__dlm` | — |
| [Authorization Form Consent](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-authorization-form-consent-dmo.html) | `ssot__AuthorizationFormConsent__dlm` | — |
| [Authorization Form Data Use](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-authorization-form-data-use-dmo.html) | `ssot__AuthorizationFormDataUse__dlm` | — |
| [Authorization Form Text](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-authorization-form-text-dmo.html) | `ssot__AuthorizationFormText__dlm` | — |

### B

| DMO | API name | Category in a live org |
|---|---|---|
| [Benefit Action](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-benefit-action-dmo.html) | `ssot__BenefitAction__dlm` | — |
| [Benefit Type](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-benefit-type-dmo.html) | `ssot__BenefitType__dlm` | — |
| [Brand](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-brand-dmo.html) | `ssot__Brand__dlm` | — |

### C

| DMO | API name | Category in a live org |
|---|---|---|
| [Card Account](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-card-account-dmo.html) | `ssot__CardAccount__dlm` | — |
| [Case](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-case.html) | `ssot__Case__dlm` | Engagement |
| [Case Update](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-case-update-dmo.html) | `ssot__CaseUpdate__dlm` | — |
| [Communication Subscription](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-communication-subscription-dmo.html) | `ssot__CommunicationSubscription__dlm` | Other |
| [Communication Subscription Channel Type](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-communication-subscription-channel-type-dmo.html) | `ssot__CommunicationSubscriptionChannelType__dlm` | Other |
| [Communication Subscription Consent](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-communication-subscription-consent-dmo.html) | `ssot__CommunicationSubscriptionConsent__dlm` | Other |
| [Communication Subscription Timing](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-communication-subscription-timing-dmo.html) | `ssot__CommunicationSubscriptionTiming__dlm` | — |
| [Consent Action](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-consent-action-dmo.html) | `ssot__ConsentAction__dlm` | — |
| [Consent Status](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-consent-status-dmo.html) | `ssot__ConsentStatus__dlm` | — |
| [Contact Point Address](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-contact-point-address-dmo.html) | `ssot__ContactPointAddress__dlm` | Other |
| [Contact Point App](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-contact-point-app-dmo.html) | `ssot__ContactPointApp__dlm` | Other |
| [Contact Point Consent](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-contact-point-consent-dmo.html) | `ssot__ContactPointConsent__dlm` | — |
| [Contact Point Digital ID](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-contact-point-digitalId-dmo.html) | `ssot__ContactPointDigitalId__dlm` | Other |
| [Contact Point Email](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-contact-point-email-dmo.html) | `ssot__ContactPointEmail__dlm` | Other |
| [Contact Point Phone](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-contact-point-phone-dmo.html) | `ssot__ContactPointPhone__dlm` | Other |
| [Contact Point Social](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-contact-point-social-dmo.html) | `ssot__ContactPointSocial__dlm` | Other |
| [Conversation Entry Transcript Excerpt](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-conversation-entry-transcript-excerpt-dmo.html) | `ssot__ConversationEntryTranscriptExcerpt__dlm` | — |
| [Conversation Reason](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-conversation-reason-dmo.html) | `ssot__ConversationReason__dlm` | — |
| [Conversation Reason Category](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-conversation-reason-category-dmo.html) | `ssot__ConversationReasonCategory__dlm` | — |
| [Conversation Reason Report Definition](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-conversation-reason-report-definition-dmo.html) | `ssot__ConvReasonReportDefinition__dlm` | — |
| [Conversation Reason Report Segment Def](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-conversation-reason-report-segment-def-dmo.html) | `ssot__ConvReasonReportSegmentDef__dlm` | — |

### D

| DMO | API name | Category in a live org |
|---|---|---|
| [Data Use Legal Basis](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-data-use-legal-basis-dmo.html) | `ssot__DataUseLegalBasis__dlm` | — |
| [Data Use Purpose](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-data-use-purpose-dmo.html) | `ssot__DataUsePurpose__dlm` | — |
| [Data Use Purpose Consent Action](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-data-use-purpose-consent-action-dmo.html) | `ssot__DataUsePurposeConsentAction__dlm` | — |
| [Deposit Account](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-deposit-account-dmo.html) | `ssot__DepositAccount__dlm` | — |
| [Device](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-device-dmo.html) | `ssot__Device__dlm` | Other |
| [Device Application Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-device-application-engagement-dmo.html) | `ssot__DeviceApplicationEngagement__dlm` | — |
| [Device Application Template](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-device-application-template-dmo.html) | `ssot__DeviceApplicationTemplate__dlm` | — |

### E

| DMO | API name | Category in a live org |
|---|---|---|
| [Email Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-email-engagement-dmo.html) | `ssot__EmailEngagement__dlm` | Engagement |
| [Email Message](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-email-message-dmo.html) | `ssot__EmailMessage__dlm` | Engagement |
| [Email Publication](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-email-publication-dmo.html) | `ssot__EmailPublication__dlm` | — |
| [Email Template](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-email-template-dmo.html) | `ssot__EmailTemplate__dlm` | — |
| [Engagement Analysis Text](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-engagement-analysis-text-dmo.html) | `ssot__EngagementAnalysisText__dlm` | — |
| [Engagement Analysis Text Direct Feedback](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-engagement-analysis-text-direct-feedback-dmo.html) | `ssot__EngagementAnalysisTextDirectFeedback__dlm` | — |
| [Engagement Analysis Text Participant](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-engagement-analysis-text-participant-dmo.html) | `ssot__EngagementAnalysisTextParticipant__dlm` | — |
| [Engagement Analysis Text Session](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-engagement-analysis-text-session-dmo.html) | `ssot__EngagementAnalysisTextSession__dlm` | — |
| [Engagement Channel Type](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-engagement-channel-type-dmo.html) | `ssot__EngagementChannelType__dlm` | Other |
| [Engagement Channel Type Consent](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-engagement-channel-type-consent-dmo.html) | `ssot__EngagementChannelTypeConsent__dlm` | — |
| [Engagement Topic](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-engagement-topic-dmo.html) | `ssot__EngagementTopic__dlm` | — |

### F

| DMO | API name | Category in a live org |
|---|---|---|
| [Financial Account](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-account-dmo.html) | `ssot__FinancialAccount__dlm` | — |
| [Financial Account Balance](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-account-balance-dmo.html) | `ssot__FinancialAccountBalance__dlm` | — |
| [Financial Account Fee](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-account-fee-dmo.html) | `ssot__FinancialAccountFee__dlm` | — |
| [Financial Account Interest Rate](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-account-interest-rate-dmo.html) | `ssot__FinancialAccountInterestRate__dlm` | — |
| [Financial Account Limit](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-account-limit-dmo.html) | `ssot__FinancialAccountLimit__dlm` | — |
| [Financial Account Party](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-account-party-dmo.html) | `ssot__FinancialAccountParty__dlm` | — |
| [Financial Account Transaction](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-account-transaction-dmo.html) | `ssot__FinancialAccountTransaction__dlm` | — |
| [Financial Application](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-application-dmo.html) | `ssot__FinancialApplication__dlm` | — |
| [Financial Application Item](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-application-item-dmo.html) | `ssot__FinancialApplicationItem__dlm` | — |
| [Financial Application Item Proposal](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-application-item-proposal-dmo.html) | `ssot__FinancialApplicationItemProposal__dlm` | — |
| [Financial Customer](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-customer-dmo.html) | `ssot__FinancialCustomer__dlm` | — |
| [Financial Goal](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-goal-dmo.html) | `ssot__FinancialGoal__dlm` | — |
| [Financial Goal Funding](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-goal-funding-dmo.html) | `ssot__FinancialGoalFunding__dlm` | — |
| [Financial Goal Party](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-goal-party-dmo.html) | `ssot__FinancialGoalParty__dlm` | — |
| [Financial Holding](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-holding-dmo.html) | `ssot__FinancialHolding__dlm` | — |
| [Financial Plan](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-plan-dmo.html) | `ssot__FinancialPlan__dlm` | — |
| [Financial Security](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-financial-security-dmo.html) | `ssot__FinancialSecurity__dlm` | — |
| [Flow](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-flow-dmo.html) | `ssot__Flow__dlm` | Other |
| [Flow Element](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-flow-element-dmo.html) | `ssot__FlowElement__dlm` | Other |
| [Flow Element Run](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-flow-element-run-dmo.html) | `ssot__FlowElementRun__dlm` | Engagement |
| [Flow Run](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-flow-run-dmo.html) | `ssot__FlowRun__dlm` | Engagement |
| [Flow Version](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-flow-version-dmo.html) | `ssot__FlowVersion__dlm` | Other |
| [Flow Version Occurrence](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-flow-version-occurrence-dmo.html) | `ssot__FlowVersionOccurrence__dlm` | Other |

### G

| DMO | API name | Category in a live org |
|---|---|---|
| [Goods Product](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-goods-product-dmo.html) | `ssot__GoodsProduct__dlm` | — |

### I

| DMO | API name | Category in a live org |
|---|---|---|
| [Individual](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-individual-dmo.html) | `ssot__Individual__dlm` | Profile |
| [Insurance Policy](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-insurance-policy-dmo.html) | `ssot__InsurancePolicy__dlm` | — |
| [Interest Tag Definition](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-interest-tag-definition-dmo.html) | `ssot__InterestTagDefinition__dlm` | — |
| [Investment Account](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-investment-account-dmo.html) | `ssot__InvestmentAccount__dlm` | — |

### K

| DMO | API name | Category in a live org |
|---|---|---|
| [Knowledge Article Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-knowledge-article-engagement-dmo.html) | `ssot__KnowledgeArticleEngagement__dlm` | — |

### L

| DMO | API name | Category in a live org |
|---|---|---|
| [Lead](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-lead-dmo.html) | `ssot__Lead__dlm` | Profile |
| [Loan Account](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loan-account-dmo.html) | `ssot__LoanAccount__dlm` | — |
| [Loyalty Benefit](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-benefit-dmo.html) | `ssot__LoyaltyBenefit__dlm` | — |
| [Loyalty Benefit Type](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-benefit-type-dmo.html) | `ssot__LoyaltyBenefitType__dlm` | — |
| [Loyalty Journal Subtype](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-journal-subtype-dmo.html) | `ssot__LoyaltyJournalSubtype__dlm` | — |
| [Loyalty Journal Type](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-journal-type-dmo.html) | `ssot__LoyaltyJournalType__dlm` | — |
| [Loyalty Ledger](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-ledger-dmo.html) | `ssot__LoyaltyLedger__dlm` | — |
| [Loyalty Member Currency](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-member-currency-dmo.html) | `ssot__LoyaltyMemberCurrency__dlm` | — |
| [Loyalty Member Tier](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-member-tier-dmo.html) | `ssot__LoyaltyMemberTier__dlm` | — |
| [Loyalty Partner Product](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-partner-product-dmo.html) | `ssot__LoyaltyPartnerProduct__dlm` | — |
| [Loyalty Program](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-program-dmo.html) | `ssot__LoyaltyProgram__dlm` | — |
| [Loyalty Program Currency](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-program-currency-dmo.html) | `ssot__LoyaltyProgramCurrency__dlm` | — |
| [Loyalty Program Member](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-program-member-dmo.html) | `ssot__LoyaltyProgramMember__dlm` | — |
| [Loyalty Program Member Promotion](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-program-member-promotion-dmo.html) | `ssot__LoyaltyProgramMemberPromotion__dlm` | — |
| [Loyalty Program Partner](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-program-partner-dmo.html) | `ssot__LoyaltyProgramPartner__dlm` | — |
| [Loyalty Tier](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-tier-dmo.html) | `ssot__LoyaltyTier__dlm` | — |
| [Loyalty Tier Benefit](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-tier-benefit-dmo.html) | `ssot__LoyaltyTierBenefit__dlm` | — |
| [Loyalty Tier Group](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-tier-group-dmo.html) | `ssot__LoyaltyTierGroup__dlm` | — |
| [Loyalty Transaction Journal](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-loyalty-transaction-journal-dmo.html) | `ssot__LoyaltyTransactionJournal__dlm` | — |

### M

| DMO | API name | Category in a live org |
|---|---|---|
| [Market Journey Activity](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-market-journey-activity-dmo.html) | `ssot__MarketJourneyActivity__dlm` | — |
| [Market Segment](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-market-segment-dmo.html) | `ssot__MarketSegment__dlm` | Other |
| [Master Product](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-base-product-dmo.html) | `ssot__MasterProduct__dlm` | — |
| [Member Benefit](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-member-benefit-dmo.html) | `ssot__MemberBenefit__dlm` | — |
| [Message Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-message-engagement-dmo.html) | `ssot__MessageEngagement__dlm` | — |

### N

| DMO | API name | Category in a live org |
|---|---|---|
| [Network Usage](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-network-usage-dmo.html) | `ssot__NetworkUsage__dlm` | — |

### O

| DMO | API name | Category in a live org |
|---|---|---|
| [Operating Hours](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-operating-hours-dmo.html) | `ssot__OperatingHours__dlm` | — |
| [Opportunity](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-opportunity-dmo.html) | `ssot__Opportunity__dlm` | Other |
| [Opportunity Product](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-opportunity-product-dmo.html) | `ssot__OpportunityProduct__dlm` | Other |
| [Order Delivery Method](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-order-delivery-method-dmo.html) | `ssot__OrderDeliveryMethod__dlm` | — |

### P

| DMO | API name | Category in a live org |
|---|---|---|
| [Party](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-party-dmo.html) | `ssot__Party__dlm` | Profile |
| [Party Consent](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-party-consent-dmo.html) | `ssot__PartyConsent__dlm` | — |
| [Party Expense](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-party-expense-dmo.html) | `ssot__PartyExpense__dlm` | — |
| [Party Financial Asset](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-party-financial-asset-dmo.html) | `ssot__PartyFinancialAsset__dlm` | — |
| [Party Financial Liability](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-party-financial-liability-dmo.html) | `ssot__PartyFinancialLiability__dlm` | — |
| [Party Identification](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-party-identification-dmo.html) | `ssot__PartyIdentification__dlm` | Other |
| [Party Income](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-party-income-dmo.html) | `ssot__PartyIncome__dlm` | — |
| [Party Interest Tag](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-party-interest-tag-dmo.html) | `ssot__PartyInterestTag__dlm` | — |
| [Payment Method](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-payment-method-dmo.html) | `ssot__PaymentMethod__dlm` | — |
| [Person Life Event](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-person-life-event-dmo.html) | `ssot__PersonLifeEvent__dlm` | — |
| [Privacy Consent Log](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-privacy-consent-log-dmo.html) | `ssot__PrivacyConsentLog__dlm` | — |
| [Product Browse Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-product-browse-engagement-dmo.html) | `ssot__ProductBrowseEngagement__dlm` | Engagement |
| [Product Catalog](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-product-catalog-dmo.html) | `ssot__ProductCatalog__dlm` | — |
| [Product Catalog Category](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-product-catalog-category-dmo.html) | `ssot__ProductCatalogCategory__dlm` | — |
| [Product Category](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-product-category-dmo.html) | `ssot__ProductCategory__dlm` | — |
| [Product Category Product](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-product-category-product-dmo.html) | `ssot__ProductCategoryProduct__dlm` | — |
| [Product Order Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-product-order-engagement-dmo.html) | `ssot__ProductOrderEngagement__dlm` | — |
| [Promotion](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-promotion-dmo.html) | `ssot__Promotion__dlm` | — |
| [Promotion Loyalty Partner Product](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-promotion-loyalty-partner-product-dmo.html) | `ssot__PromotionLoyaltyPartnerProduct__dlm` | — |

### R

| DMO | API name | Category in a live org |
|---|---|---|
| [Record Alert](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-record-alert-dmo.html) | `ssot__RecordAlert__dlm` | — |

### S

| DMO | API name | Category in a live org |
|---|---|---|
| [Sales Order](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-sales-order-dmo.html) | `ssot__SalesOrder__dlm` | Engagement |
| [Sales Order Product](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-sales-order-product-dmo.html) | `ssot__SalesOrderProduct__dlm` | — |
| [Sales Store](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-sales-store-dmo.html) | `ssot__SalesStore__dlm` | — |
| [Service Presence Status](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-service-presence-status-dmo.html) | `ssot__ServicePresenceStatus__dlm` | — |
| [Shopping Cart Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-shopping-cart-engagement-dmo.html) | `ssot__ShoppingCartEngagement__dlm` | — |
| [Shopping Cart Event Type](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-shopping-cart-event-type-dmo.html) | `ssot__ShoppingCartEventType__dlm` | — |
| [Shopping Cart Product Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-shopping-cart-product-engagement-dmo.html) | `ssot__ShoppingCartProductEngagement__dlm` | — |
| [Skill](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-skill-dmo.html) | `ssot__Skill__dlm` | — |
| [SMS Publication](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-sms-publication-dmo.html) | `ssot__SMSPublication__dlm` | — |
| [SMS Template](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-sms-template-dmo.html) | `ssot__SMSTemplate__dlm` | — |
| [Software Application](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-software-application-dmo.html) | `ssot__SoftwareApplication__dlm` | — |
| [Survey](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-survey-dmo.html) | `ssot__Survey__dlm` | — |
| [Survey Invitation](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-survey-invitation-dmo.html) | `ssot__SurveyInvitation__dlm` | — |
| [Survey Question](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-survey-question-dmo.html) | `ssot__SurveyQuestion__dlm` | — |
| [Survey Question Response](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-survey-question-response-dmo.html) | `ssot__SurveyQuestionResponse__dlm` | — |
| [Survey Question Section](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-survey-question-section-dmo.html) | `ssot__SurveyQuestionSection__dlm` | — |
| [Survey Response](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-survey-response-dmo.html) | `ssot__SurveyResponse__dlm` | — |
| [Survey Subject](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-survey-subject-dmo.html) | `ssot__SurveySubject__dlm` | — |
| [Survey Version](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-survey-version-dmo.html) | `ssot__SurveyVersion__dlm` | — |

### U

| DMO | API name | Category in a live org |
|---|---|---|
| [User](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-user-dmo.html) | `ssot__User__dlm` | Profile |
| [User Group](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-user-group-dmo.html) | `ssot__UserGroup__dlm` | Other |

### V

| DMO | API name | Category in a live org |
|---|---|---|
| [Voucher](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-voucher-dmo.html) | `ssot__Voucher__dlm` | — |
| [Voucher Definition](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-voucher-definition-dmo.html) | `ssot__VoucherDefinition__dlm` | — |

### W

| DMO | API name | Category in a live org |
|---|---|---|
| [Web Search Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-web-search-engagement-dmo.html) | `ssot__WebSearchEngagement__dlm` | — |
| [Website Engagement](https://developer.salesforce.com/docs/data/data-cloud-dmo-mapping/guide/c360dm-website-engagement-dmo.html) | `ssot__WebsiteEngagement__dlm` | — |
