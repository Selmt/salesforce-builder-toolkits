# Data 360 Connect REST API — endpoint index

Generated from `cdp-connect-api-Swagger.yaml` (API version 68.0, published Wed, 23 Dec 2026 01:07:44 GMT, fetched 2026-12-23T08:32:19Z). 444 operations in 35 groups. Paths are relative to `/services/data/v{version}`.

Refresh with `python3 refresh_spec.py`. For request and response bodies, look up the operation in the YAML.

## Activation External Platforms

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/activation-external-platforms` | Get activation external platforms |
| GET | `/ssot/activation-external-platforms/{idOrName}` | Get activation external platform |

## Activation Platforms

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/activation-platforms` | Get activation platforms |
| POST | `/ssot/activation-platforms` | Create activation platform |
| DELETE | `/ssot/activation-platforms/{idOrName}` | Delete activation platform |
| GET | `/ssot/activation-platforms/{idOrName}` | Get activation platform |
| PATCH | `/ssot/activation-platforms/{idOrName}` | Update activation platform |
| POST | `/ssot/activation-platforms/{idOrName}/actions/disable` | Disable activation platform |
| POST | `/ssot/activation-platforms/{idOrName}/actions/enable` | Enable activation platform |
| POST | `/ssot/activation-platforms/{idOrName}/actions/publish` | Publish activation platform |
| POST | `/ssot/activation-platforms/{idOrName}/actions/retry-sync` | Retry activation platform sync |
| POST | `/ssot/activation-platforms/{idOrName}/actions/set-privacy-type` | Set activation platform privacy type |
| GET | `/ssot/activation-platforms/{idOrName}/metadata/action-sources` | Get action sources for an event |
| GET | `/ssot/activation-platforms/{idOrName}/metadata/events` | Get events for an activation platform |
| GET | `/ssot/activation-platforms/{idOrName}/metadata/partner-object-types` | Get partner-object types for an activation platform |

## Activation Targets

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/activation-targets` | Get activation targets |
| POST | `/ssot/activation-targets` | Create activation target |
| POST | `/ssot/activation-targets/actions/{activationTargetId}/assign-ad-account` | Assign ad account |
| POST | `/ssot/activation-targets/actions/{activationTargetId}/disable` | Disable activation target |
| POST | `/ssot/activation-targets/actions/{activationTargetId}/enable` | Enable activation target |
| POST | `/ssot/activation-targets/actions/{activationTargetId}/retry-sync` | Retry activation target sync |
| GET | `/ssot/activation-targets/metadata/activation-platforms` | Get activation platform metadata |
| GET | `/ssot/activation-targets/metadata/communication-capping-data-spaces` | Get communication capping data spaces |
| GET | `/ssot/activation-targets/metadata/dataspace-account-validation` | Validate data space account for target |
| GET | `/ssot/activation-targets/metadata/mc-enterprises` | Get Marketing Cloud enterprises |
| GET | `/ssot/activation-targets/metadata/target-platform-fields` | Get activation target platform fields |
| DELETE | `/ssot/activation-targets/{activationTargetId}` | Delete activation target |
| GET | `/ssot/activation-targets/{activationTargetId}` | Get activation target |
| PATCH | `/ssot/activation-targets/{activationTargetId}` | Update activation target |
| GET | `/ssot/activation-targets/{activationTargetId}/available-ad-accounts` | Get available ad accounts |
| GET | `/ssot/activation-targets/{activationTargetId}/partner-objects` | Get partner objects |

## Activations

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/activations` | Get activations |
| POST | `/ssot/activations` | Create activation |
| POST | `/ssot/activations/actions/{activationId}/disable` | Disable activation |
| POST | `/ssot/activations/actions/{activationId}/enable` | Enable activation |
| POST | `/ssot/activations/actions/{activationId}/full-refresh` | Trigger activation full refresh |
| POST | `/ssot/activations/actions/{activationId}/retry-sync` | Retry activation sync |
| GET | `/ssot/activations/metadata/activatable-data-object-categories` | Get data object categories available for activation |
| GET | `/ssot/activations/metadata/channel-preferences` | Get channel preferences |
| GET | `/ssot/activations/metadata/channels` | Get channels |
| GET | `/ssot/activations/metadata/consent-data-model-objects` | Get consent data model objects |
| GET | `/ssot/activations/metadata/data-sources` | Get data sources |
| GET | `/ssot/activations/metadata/limits/related-attribute-activation-quota` | Get related attribute activation quota |
| GET | `/ssot/activations/metadata/limits/related-attribute-configuration-limits` | Get related attribute configuration limits |
| GET | `/ssot/activations/metadata/match-boost-identity-providers` | Get identity providers for match boost |
| GET | `/ssot/activations/metadata/streaming-eligibility` | Get streaming eligibility |
| DELETE | `/ssot/activations/{activationId}` | Delete activation |
| GET | `/ssot/activations/{activationId}` | Get activation |
| PUT | `/ssot/activations/{activationId}` | Update activation |
| POST | `/ssot/activations/{activationId}/actions/publish` | Publish a Batch DMO activation |
| GET | `/ssot/activations/{activationId}/data` | Get Audience DMO activation records |
| GET | `/ssot/activations/{activationId}/history` | Get activation history |

## Agent Configuration

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/agentic/agent` | Create agent |
| DELETE | `/ssot/agentic/agent/{agentIdOrApiName}` | Delete agent |
| GET | `/ssot/agentic/agent/{agentIdOrApiName}` | Get agent |
| GET | `/ssot/agentic/agent/{agentIdOrApiName}/context-pack-definition-associations` | Get agent context pack definition associations |
| PUT | `/ssot/agentic/agent/{agentIdOrApiName}/context-pack-definition-associations` | Replace agent context pack definition associations |
| GET | `/ssot/agentic/agents` | Get agents |
| GET | `/ssot/agentic/context-pack-definitions` | Get context pack definitions |
| POST | `/ssot/agentic/context-pack-definitions` | Create draft context pack |
| DELETE | `/ssot/agentic/context-pack-definitions/{contextPackIdOrName}` | Delete context pack definition |
| GET | `/ssot/agentic/context-pack-definitions/{contextPackIdOrName}` | Get context pack definition |
| PUT | `/ssot/agentic/context-pack-definitions/{contextPackIdOrName}` | Update context pack definition |
| POST | `/ssot/agentic/context-pack-definitions/{contextPackIdOrName}/actions/activate` | Activate context pack |
| POST | `/ssot/agentic/context-pack-definitions/{contextPackIdOrName}/actions/validate` | Validate context pack |

## Calculated Insights

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/calculated-insights` | Get calculated insights |
| POST | `/ssot/calculated-insights` | Create calculated insights |
| DELETE | `/ssot/calculated-insights/{apiName}` | Delete calculated insight |
| GET | `/ssot/calculated-insights/{apiName}` | Get calculated insight |
| PATCH | `/ssot/calculated-insights/{apiName}` | Update calculated insight |
| POST | `/ssot/calculated-insights/{apiName}/actions/run` | Run calculated insight |

## Catalog Metadata

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/catalog-metadata/bulk-fetch` | Bulk fetch catalog metadata |
| GET | `/ssot/catalog-metadata/by-key/{metadataType}/{name}` | Lookup catalog metadata |
| GET | `/ssot/catalog-metadata/by-key/{metadataType}/{name}/relationships` | Get catalog metadata relationships by composite key |
| POST | `/ssot/catalog-metadata/children/bulk-fetch` | Bulk fetch catalog metadata children |
| GET | `/ssot/catalog-metadata/lastExtractionInfo` | Get last extraction info |
| GET | `/ssot/catalog-metadata/refreshStatus` | Get refresh status |
| GET | `/ssot/catalog-metadata/relationships/{edgeIdentifier}/children` | Get catalog metadata relationship children |
| POST | `/ssot/catalog-metadata/search` | Search catalog metadata |
| POST | `/ssot/catalog-metadata/triggerFullExtraction` | Trigger full extraction |
| GET | `/ssot/catalog-metadata/types` | Get catalog metadata types |
| GET | `/ssot/catalog-metadata/types/{typeName}` | Describe catalog metadata type |
| GET | `/ssot/catalog-metadata/{identifier}` | Get catalog metadata |
| GET | `/ssot/catalog-metadata/{identifier}/children` | Get catalog metadata children |
| GET | `/ssot/catalog-metadata/{identifier}/relationships` | Get catalog metadata relationships |

## Clean Rooms

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-clean-room/collaborations` | Get collaborations |
| POST | `/ssot/data-clean-room/collaborations` | Create a collaboration |
| POST | `/ssot/data-clean-room/collaborations/{collaborationIdOrApiName}/actions/accept-invitation` | Accept a collaboration invitation |
| POST | `/ssot/data-clean-room/collaborations/{collaborationIdOrApiName}/actions/disable` | Disable a collaboration |
| PUT | `/ssot/data-clean-room/collaborations/{collaborationIdOrApiName}/actions/refresh-metadata` | Refresh collaboration metadata |
| POST | `/ssot/data-clean-room/collaborations/{collaborationIdOrApiName}/actions/reject-invitation` | Reject a collaboration invitation |
| POST | `/ssot/data-clean-room/collaborations/{collaborationIdOrApiName}/actions/run` | Run a query |
| GET | `/ssot/data-clean-room/collaborations/{collaborationIdOrApiName}/jobs` | Get query jobs |
| GET | `/ssot/data-clean-room/collaborations/{collaborationIdOrApiName}/result-data-objects` | Get collaboration result objects |
| GET | `/ssot/data-clean-room/providers` | Get providers |
| POST | `/ssot/data-clean-room/providers` | Create a provider |
| GET | `/ssot/data-clean-room/providers/{providerIdOrName}` | Get a provider |
| GET | `/ssot/data-clean-room/providers/{providerIdOrName}/templates` | Get provider templates |
| GET | `/ssot/data-clean-room/specifications` | Get specifications |
| POST | `/ssot/data-clean-room/specifications` | Create a specification |
| DELETE | `/ssot/data-clean-room/specifications/{specificationIdOrApiName}` | Delete a specification |
| GET | `/ssot/data-clean-room/templates` | Get templates |
| GET | `/ssot/data-clean-room/templates/{useCaseTemplateType}/collaborations` | Get template collaborations |
| POST | `/ssot/data-clean-room/test-connection` | Test connection |

## Code Extension

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-custom-code` | Get code extension deployments |
| POST | `/ssot/data-custom-code` | Create code extension deployment |
| DELETE | `/ssot/data-custom-code/{customCodeNameOrId}` | Delete code extension deployment |
| GET | `/ssot/data-custom-code/{customCodeNameOrId}` | Get code extension deployment |
| PATCH | `/ssot/data-custom-code/{customCodeNameOrId}` | Update code extension deployment |
| GET | `/ssot/data-custom-code/{customCodeNameOrId}/executions` | Get code extension executions |
| GET | `/ssot/data-custom-code/{customCodeNameOrId}/executions/{customCodeExecutionId}` | Get code extension execution |

## Communication Capping

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/communication-capping` | Create communication capping configuration |
| DELETE | `/ssot/communication-capping/activation-target-capping-metadata/{activationTargetId}` | Delete activation target metadata |
| GET | `/ssot/communication-capping/activation-target-capping-metadata/{activationTargetId}` | Get activation target dimension metadata |
| POST | `/ssot/communication-capping/activation-target-capping-metadata/{activationTargetId}` | Map dimension metadata to activation target |
| GET | `/ssot/communication-capping/dimensions` | Get communication capping dimensions |
| POST | `/ssot/communication-capping/dimensions` | Create communication capping dimension |
| PATCH | `/ssot/communication-capping/dimensions/actions/swap-priority` | Update communication capping dimension priority |
| PATCH | `/ssot/communication-capping/dimensions/{dimensionId}` | Update communication capping dimension |
| DELETE | `/ssot/communication-capping/rules/{ruleIdOrName}` | Delete communication capping rule |
| GET | `/ssot/communication-capping/{id}` | Get communication capping configuration |
| PATCH | `/ssot/communication-capping/{id}` | Update communication capping configuration |
| POST | `/ssot/communication-capping/{id}/actions/disable` | Disable communication capping |
| POST | `/ssot/communication-capping/{id}/actions/enable` | Enable communication capping |
| GET | `/ssot/communication-capping/{id}/activation-targets` | Get communication capping activation targets |
| GET | `/ssot/communication-capping/{id}/rules` | Get communication capping rules |
| POST | `/ssot/communication-capping/{id}/rules` | Create communication capping rule |
| PATCH | `/ssot/communication-capping/{id}/rules/{ruleIdOrName}` | Update communication capping rule |

## Connections

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/connections` | Get connections |
| POST | `/ssot/connections` | Create connection |
| POST | `/ssot/connections/actions/test` | Test connection action |
| POST | `/ssot/connections/actions/{command}` | Run connection action |
| DELETE | `/ssot/connections/{connectionId}` | Delete connection |
| GET | `/ssot/connections/{connectionId}` | Get connection |
| PATCH | `/ssot/connections/{connectionId}` | Update connection |
| PUT | `/ssot/connections/{connectionId}` | Replace connection |
| POST | `/ssot/connections/{connectionId}/actions/test` | Test existing connection action |
| POST | `/ssot/connections/{connectionId}/actions/{command}` | Run existing connection action |
| POST | `/ssot/connections/{connectionId}/database-schemas` | Get connection database schemas |
| POST | `/ssot/connections/{connectionId}/databases` | Get connection databases |
| GET | `/ssot/connections/{connectionId}/endpoints` | Get connection endpoints |
| POST | `/ssot/connections/{connectionId}/objects` | Get connection objects |
| POST | `/ssot/connections/{connectionId}/objects/{resourceName}/fields` | Get connection fields |
| POST | `/ssot/connections/{connectionId}/objects/{resourceName}/preview` | Get connection preview |
| GET | `/ssot/connections/{connectionId}/schema` | Get connection schema |
| PUT | `/ssot/connections/{connectionId}/schema` | Upsert connection schema |
| POST | `/ssot/connections/{connectionId}/schema/actions/test` | Test existing connection schema action |
| GET | `/ssot/connections/{connectionId}/sitemap` | Get connection site map |
| PUT | `/ssot/connections/{connectionId}/sitemap` | Upsert connection site map |
| GET | `/ssot/connectors` | Get connectors |
| GET | `/ssot/connectors/{connectorType}` | Get connector metadata |

## Data Action Targets

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-action-targets` | Get data action targets |
| POST | `/ssot/data-action-targets` | Create data action target |
| DELETE | `/ssot/data-action-targets/{apiName}` | Delete data action target |
| GET | `/ssot/data-action-targets/{apiName}` | Get data action target |
| POST | `/ssot/data-action-targets/{apiName}/signing-key` | Generate data action target signing key |

## Data Actions

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-actions` | Get data actions |
| POST | `/ssot/data-actions` | Create data action |

## Data Governance

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-governance/access-policies` | Get access policies |
| POST | `/ssot/data-governance/access-policies` | Create access policy |
| DELETE | `/ssot/data-governance/access-policies/{name}` | Delete access policy |
| GET | `/ssot/data-governance/access-policies/{name}` | Get access policy |
| PATCH | `/ssot/data-governance/access-policies/{name}` | Update access policy |
| GET | `/ssot/data-governance/access-policies/{name}/rules/{ruleName}` | Get access policy rule |
| PUT | `/ssot/data-governance/access-policies/{name}/rules/{ruleName}` | Replace access policy rule |
| GET | `/ssot/data-governance/auto-tagging-jobs` | Get auto-tagging jobs |
| GET | `/ssot/data-governance/auto-tagging-jobs/{id}` | Get auto-tagging job |
| GET | `/ssot/data-governance/classification-assignments` | Get classification assignments |
| POST | `/ssot/data-governance/classification-assignments` | Create classification assignment |
| POST | `/ssot/data-governance/classification-assignments/actions/bulk-create` | Bulk create classification assignments |
| POST | `/ssot/data-governance/classification-assignments/actions/bulk-delete` | Bulk delete classification assignments |
| DELETE | `/ssot/data-governance/classification-assignments/{id}` | Delete classification assignment |
| GET | `/ssot/data-governance/classification-assignments/{id}` | Get classification assignment |
| GET | `/ssot/data-governance/classification-taxonomies` | Get classification taxonomies |
| POST | `/ssot/data-governance/classification-taxonomies` | Create classification taxonomy |
| POST | `/ssot/data-governance/classification-taxonomies/actions/bulk-create` | Bulk create classification taxonomies |
| POST | `/ssot/data-governance/classification-taxonomies/actions/bulk-delete` | Bulk delete classification taxonomies |
| POST | `/ssot/data-governance/classification-taxonomies/actions/bulk-update` | Bulk update classification taxonomies |
| DELETE | `/ssot/data-governance/classification-taxonomies/{name}` | Delete classification taxonomy |
| GET | `/ssot/data-governance/classification-taxonomies/{name}` | Get classification taxonomy |
| PATCH | `/ssot/data-governance/classification-taxonomies/{name}` | Update classification taxonomy |
| GET | `/ssot/data-governance/classifications` | Get classifications |
| POST | `/ssot/data-governance/classifications` | Create classification |
| POST | `/ssot/data-governance/classifications/actions/bulk-create` | Bulk create classifications |
| POST | `/ssot/data-governance/classifications/actions/bulk-delete` | Bulk delete classifications |
| POST | `/ssot/data-governance/classifications/actions/bulk-update` | Bulk update classifications |
| DELETE | `/ssot/data-governance/classifications/{fullyQualifiedName}` | Delete classification |
| GET | `/ssot/data-governance/classifications/{fullyQualifiedName}` | Get classification |
| PATCH | `/ssot/data-governance/classifications/{fullyQualifiedName}` | Update classification |
| GET | `/ssot/data-governance/classifications/{fullyQualifiedName}/assignments` | Get classification assignments on a classification |
| GET | `/ssot/data-governance/object-access-grants` | Get object access grants |
| POST | `/ssot/data-governance/object-access-grants` | Create object access grant |
| POST | `/ssot/data-governance/object-access-grants/actions/bulk-create` | Bulk create object access grants |
| POST | `/ssot/data-governance/object-access-grants/actions/bulk-delete` | Bulk delete object access grants |
| DELETE | `/ssot/data-governance/object-access-grants/{objectApiName}` | Delete object access grant |
| GET | `/ssot/data-governance/object-access-grants/{objectApiName}` | Get object access grant |
| GET | `/ssot/data-governance/tag-assignments` | Get tag assignments |
| POST | `/ssot/data-governance/tag-assignments` | Create tag assignment |
| POST | `/ssot/data-governance/tag-assignments/actions/bulk-create` | Bulk create tag assignments |
| POST | `/ssot/data-governance/tag-assignments/actions/bulk-delete` | Bulk delete tag assignments |
| DELETE | `/ssot/data-governance/tag-assignments/{id}` | Delete tag assignment |
| GET | `/ssot/data-governance/tag-assignments/{id}` | Get tag assignment |
| GET | `/ssot/data-governance/tag-suggestions` | Get tag suggestions |
| POST | `/ssot/data-governance/tag-suggestions/actions/approve` | Approve tag suggestions |
| POST | `/ssot/data-governance/tag-suggestions/actions/generate` | Generate tag suggestions |
| POST | `/ssot/data-governance/tag-suggestions/actions/reject` | Reject tag suggestions |
| GET | `/ssot/data-governance/tag-suggestions/{id}` | Get tag suggestion |
| GET | `/ssot/data-governance/tag-taxonomies` | List tag taxonomies |
| POST | `/ssot/data-governance/tag-taxonomies` | Create tag taxonomy |
| POST | `/ssot/data-governance/tag-taxonomies/actions/bulk-create` | Bulk create tag taxonomies |
| POST | `/ssot/data-governance/tag-taxonomies/actions/bulk-delete` | Bulk delete tag taxonomies |
| POST | `/ssot/data-governance/tag-taxonomies/actions/bulk-update` | Bulk update tag taxonomies |
| DELETE | `/ssot/data-governance/tag-taxonomies/{fullyQualifiedName}` | Delete tag taxonomy |
| GET | `/ssot/data-governance/tag-taxonomies/{fullyQualifiedName}` | Get tag taxonomy |
| PATCH | `/ssot/data-governance/tag-taxonomies/{fullyQualifiedName}` | Update tag taxonomy |
| POST | `/ssot/data-governance/tag-taxonomies/{fullyQualifiedName}/detection-instructions/actions/bulk-create` | Bulk create tag detection instructions |
| GET | `/ssot/data-governance/tag-taxonomies/{fullyQualifiedName}/tags-with-active-detection-instructions` | Get tags with active detection instructions |
| GET | `/ssot/data-governance/tags` | Get tags |
| POST | `/ssot/data-governance/tags` | Create tag |
| POST | `/ssot/data-governance/tags/actions/bulk-create` | Bulk create tags |
| POST | `/ssot/data-governance/tags/actions/bulk-delete` | Bulk delete tags |
| POST | `/ssot/data-governance/tags/actions/bulk-update` | Bulk update tags |
| POST | `/ssot/data-governance/tags/actions/propagate` | Propagate tags |
| DELETE | `/ssot/data-governance/tags/{fullyQualifiedName}` | Delete tag |
| GET | `/ssot/data-governance/tags/{fullyQualifiedName}` | Get tag |
| PATCH | `/ssot/data-governance/tags/{fullyQualifiedName}` | Update tag |
| GET | `/ssot/data-governance/tags/{fullyQualifiedName}/assignments` | Get tag assignments on a tag |
| POST | `/ssot/data-governance/tags/{fullyQualifiedName}/detection-instructions` | Create tag detection instruction |
| DELETE | `/ssot/data-governance/tags/{fullyQualifiedName}/detection-instructions/active` | Delete tag detection instruction |
| GET | `/ssot/data-governance/tags/{fullyQualifiedName}/detection-instructions/active` | Get tag detection instruction |

## Data Graphs

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/data-graphs` | Create data graph |
| GET | `/ssot/data-graphs/data/{dataGraphEntityName}` | Get data graph data by entity name |
| GET | `/ssot/data-graphs/data/{dataGraphEntityName}/{id}` | Get data graph data by ID |
| GET | `/ssot/data-graphs/metadata` | Get data graph metadata |
| DELETE | `/ssot/data-graphs/{dataGraphName}` | Delete data graph |
| GET | `/ssot/data-graphs/{dataGraphName}` | Get data graph |
| POST | `/ssot/data-graphs/{dataGraphName}/actions/activate` | Activate data graph |
| POST | `/ssot/data-graphs/{dataGraphName}/actions/refresh` | Refresh data graph |

## Data Kits

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-kits` | Get data kits |
| POST | `/ssot/data-kits` | Create data kit |
| GET | `/ssot/data-kits/available-components` | Get data kit available components |
| DELETE | `/ssot/data-kits/{dataKitDevName}` | Delete data kit |
| PATCH | `/ssot/data-kits/{dataKitDevName}` | Update data kit components |
| POST | `/ssot/data-kits/{dataKitDevName}` | Deploy data kit components |
| GET | `/ssot/data-kits/{dataKitName}/components/{componentName}/dependencies` | Get data kit component dependency |
| GET | `/ssot/data-kits/{dataKitName}/components/{componentName}/deployment-status` | Get data kit component status |
| POST | `/ssot/data-kits/{dataKitName}/undeploy` | Undeploy data kit component |
| GET | `/ssot/datakit/{dataKitDevName}/manifest` | Get data kit manifest |

## Data Lake Objects

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-lake-objects` | Get data lake objects |
| POST | `/ssot/data-lake-objects` | Create data lake object |
| DELETE | `/ssot/data-lake-objects/{recordIdOrDeveloperName}` | Delete data lake object |
| GET | `/ssot/data-lake-objects/{recordIdOrDeveloperName}` | Get data lake object |
| PATCH | `/ssot/data-lake-objects/{recordIdOrDeveloperName}` | Update data lake object |

## Data Model Objects

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-model-object-mappings` | Get data model object mappings |
| POST | `/ssot/data-model-object-mappings` | Create data model object mapping |
| DELETE | `/ssot/data-model-object-mappings/{objectSourceTargetMapDeveloperName}` | Delete data model object mapping |
| GET | `/ssot/data-model-object-mappings/{objectSourceTargetMapDeveloperName}` | Get data model object mapping |
| DELETE | `/ssot/data-model-object-mappings/{objectSourceTargetMapDeveloperName}/field-mappings` | Delete data model object field mapping |
| PATCH | `/ssot/data-model-object-mappings/{objectSourceTargetMapDeveloperName}/field-mappings/{fieldSourceTargetMapDeveloperName}` | Delete data model object field mapping |
| GET | `/ssot/data-model-objects` | Get data model objects |
| POST | `/ssot/data-model-objects` | Create data model object |
| DELETE | `/ssot/data-model-objects/relationships/{name}` | Delete field source target relationship |
| DELETE | `/ssot/data-model-objects/{dataModelObjectName}` | Delete data model object |
| GET | `/ssot/data-model-objects/{dataModelObjectName}` | Get data model object |
| PATCH | `/ssot/data-model-objects/{dataModelObjectName}` | Update data model object |
| GET | `/ssot/data-model-objects/{dataModelObjectName}/relationships` | Get field source target relationships |
| POST | `/ssot/data-model-objects/{dataModelObjectName}/relationships` | Create field source target relationships |

## Data Shares

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/data-share` | Create data share |
| POST | `/ssot/data-share-target` | Create data share target |
| DELETE | `/ssot/data-share-target/{nameOrId}` | Delete data share target |
| GET | `/ssot/data-share-target/{nameOrId}` | Get data share target |
| GET | `/ssot/data-share-targets/{targetType}` | Get data share targets |
| DELETE | `/ssot/data-share/{nameOrId}` | Delete data share |
| GET | `/ssot/data-share/{nameOrId}` | Get data share |
| PATCH | `/ssot/data-share/{nameOrId}` | Update data share |
| POST | `/ssot/data-share/{nameOrId}/actions/link` | Link data share with target |
| POST | `/ssot/data-share/{nameOrId}/actions/unlink` | Unlink data share with target |
| GET | `/ssot/data-shares` | Get data shares |

## Data Spaces

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-spaces` | Get data spaces |
| POST | `/ssot/data-spaces` | Create data space |
| DELETE | `/ssot/data-spaces/{idOrName}` | Delete data space |
| GET | `/ssot/data-spaces/{idOrName}` | Get data space |
| PATCH | `/ssot/data-spaces/{idOrName}` | Update data space |
| POST | `/ssot/data-spaces/{idOrName}/actions/retry` | Sync data space |
| DELETE | `/ssot/data-spaces/{idOrName}/members` | Delete data space members |
| GET | `/ssot/data-spaces/{idOrName}/members` | Get data space members |
| PUT | `/ssot/data-spaces/{idOrName}/members` | Upsert data space members |
| GET | `/ssot/data-spaces/{idOrName}/members/{dataSpaceMemberObjectName}` | Get data space member |
| POST | `/ssot/data-spaces/{idOrName}/members/{dataSpaceMemberObjectName}/actions/retry` | Sync data space member |

## Data Streams

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-streams` | Get data streams |
| POST | `/ssot/data-streams` | Create data stream |
| DELETE | `/ssot/data-streams/{recordIdOrDeveloperName}` | Delete data stream |
| GET | `/ssot/data-streams/{recordIdOrDeveloperName}` | Get data stream |
| PATCH | `/ssot/data-streams/{recordIdOrDeveloperName}` | Update data stream |
| POST | `/ssot/data-streams/{recordIdOrDeveloperName}/actions/run` | Run data streams |

## Data Transforms

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/data-transforms` | Get data transforms |
| POST | `/ssot/data-transforms` | Create data transform |
| POST | `/ssot/data-transforms-validation` | Validate data transform |
| DELETE | `/ssot/data-transforms/{dataTransformNameOrId}` | Delete data transform |
| GET | `/ssot/data-transforms/{dataTransformNameOrId}` | Get data transform |
| PUT | `/ssot/data-transforms/{dataTransformNameOrId}` | Update data transform |
| POST | `/ssot/data-transforms/{dataTransformNameOrId}/actions/cancel` | Cancel data transform |
| POST | `/ssot/data-transforms/{dataTransformNameOrId}/actions/rebuild` | Rebuild data transform |
| POST | `/ssot/data-transforms/{dataTransformNameOrId}/actions/refresh-status` | Refresh data transform status |
| POST | `/ssot/data-transforms/{dataTransformNameOrId}/actions/retry` | Retry data transform |
| POST | `/ssot/data-transforms/{dataTransformNameOrId}/actions/run` | Run data transform |
| GET | `/ssot/data-transforms/{dataTransformNameOrId}/run-history` | Get data transform run history |
| GET | `/ssot/data-transforms/{dataTransformNameOrId}/schedule` | Get data transform schedule |
| PUT | `/ssot/data-transforms/{dataTransformNameOrId}/schedule` | Update data transform schedule |

## Document AI

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/document-processing/actions/detect-schema` | Detect Document AI schema |
| POST | `/ssot/document-processing/actions/extract-data` | Extract Document AI configuration data |
| POST | `/ssot/document-processing/actions/generate-schema` | Generate Document AI schema |
| GET | `/ssot/document-processing/configurations` | Get Document AI configurations |
| POST | `/ssot/document-processing/configurations` | Create Document AI configuration |
| DELETE | `/ssot/document-processing/configurations/{idOrApiName}` | Delete Document AI configuration |
| GET | `/ssot/document-processing/configurations/{idOrApiName}` | Get Document AI configuration |
| PATCH | `/ssot/document-processing/configurations/{idOrApiName}` | Update Document AI configuration |
| POST | `/ssot/document-processing/configurations/{idOrApiName}/actions/run` | Run Document AI process |
| GET | `/ssot/document-processing/global-config` | Get Document AI global configuration |
| GET | `/ssot/document-processing/smart-fill/configurations` | Get SmartFill configurations |
| POST | `/ssot/document-processing/smart-fill/configurations` | Create SmartFill configuration |
| DELETE | `/ssot/document-processing/smart-fill/configurations/{sObjectName}` | Delete SmartFill configuration |
| GET | `/ssot/document-processing/smart-fill/configurations/{sObjectName}` | Get SmartFill configuration |
| PATCH | `/ssot/document-processing/smart-fill/configurations/{sObjectName}` | Update SmartFill configuration |
| POST | `/ssot/document-processing/smart-fill/extract-data` | Extract SmartFill data |
| POST | `/ssot/document-processing/smart-fill/generate-mappings` | Generate SmartFill mappings |

## Identity Resolutions

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/identity-resolutions` | Get identity resolution rulesets |
| POST | `/ssot/identity-resolutions` | Create identity resolution ruleset |
| DELETE | `/ssot/identity-resolutions/{identityResolution}` | Delete identity resolution ruleset |
| GET | `/ssot/identity-resolutions/{identityResolution}` | Get identity resolution ruleset |
| PATCH | `/ssot/identity-resolutions/{identityResolution}` | Update identity resolution ruleset |
| POST | `/ssot/identity-resolutions/{identityResolution}/actions/run-now` | Run identity resolution ruleset now |

## Insights

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/insight/calculated-insights/{ciName}` | Get calculated insight object |
| GET | `/ssot/insight/metadata` | Get insight metadata |
| GET | `/ssot/insight/metadata/{ciName}` | Get calculated insight object metadata |

## Machine Learning

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/machine-learning/alerts` | Create data alert |
| PATCH | `/ssot/machine-learning/alerts/{alertId}` | Update data alert |
| GET | `/ssot/machine-learning/configured-models` | Get configured models |
| DELETE | `/ssot/machine-learning/configured-models/{configuredModelIdOrName}` | Delete configured model |
| GET | `/ssot/machine-learning/configured-models/{configuredModelIdOrName}` | Get configured model |
| PATCH | `/ssot/machine-learning/configured-models/{configuredModelIdOrName}` | Update configured model |
| GET | `/ssot/machine-learning/jobs` | Get predict jobs |
| GET | `/ssot/machine-learning/jobs/{jobId}` | Get a predict job |
| GET | `/ssot/machine-learning/jobs/{jobId}/tasks` | Get predict job tasks |
| GET | `/ssot/machine-learning/jobs/{jobId}/tasks/{taskId}` | Get a predict job task |
| GET | `/ssot/machine-learning/model-artifacts` | Get model artifacts |
| DELETE | `/ssot/machine-learning/model-artifacts/{modelArtifactIdOrName}` | Delete model artifact |
| GET | `/ssot/machine-learning/model-artifacts/{modelArtifactIdOrName}` | Get model artifact |
| PATCH | `/ssot/machine-learning/model-artifacts/{modelArtifactIdOrName}` | Update model artifact |
| GET | `/ssot/machine-learning/model-setups/{modelSetupIdOrName}/setup-versions` | Get model setup versions |
| POST | `/ssot/machine-learning/model-setups/{modelSetupIdOrName}/setup-versions` | Create model setup version |
| GET | `/ssot/machine-learning/model-setups/{modelSetupIdOrName}/setup-versions/{modelSetupVersionId}` | Get model setup version |
| PATCH | `/ssot/machine-learning/model-setups/{modelSetupIdOrName}/setup-versions/{modelSetupVersionId}` | Update model setup version |
| GET | `/ssot/machine-learning/model-setups/{modelSetupIdOrName}/setup-versions/{modelSetupVersionId}/partitions` | Get model setup version partitions |
| GET | `/ssot/machine-learning/model-setups/{modelSetupIdOrName}/setup-versions/{modelSetupVersionId}/partitions/{modelSetupPartitionId}` | Get model setup version partition |
| POST | `/ssot/machine-learning/predict` | Get prediction |
| GET | `/ssot/machine-learning/prediction-job-definitions` | Get prediction job definitions |
| POST | `/ssot/machine-learning/prediction-job-definitions` | Create a prediction job definition |
| DELETE | `/ssot/machine-learning/prediction-job-definitions/{predictionJobDefIdOrName}` | Delete a prediction job definition |
| GET | `/ssot/machine-learning/prediction-job-definitions/{predictionJobDefIdOrName}` | Get a prediction job definition |
| PATCH | `/ssot/machine-learning/prediction-job-definitions/{predictionJobDefIdOrName}` | Update a prediction job definition |
| GET | `/ssot/machine-learning/retrievers` | Get retrievers |
| POST | `/ssot/machine-learning/retrievers` | Create retriever |
| POST | `/ssot/machine-learning/retrievers/actions/review` | Review retriever |
| DELETE | `/ssot/machine-learning/retrievers/{retrieverIdOrName}` | Delete retriever |
| GET | `/ssot/machine-learning/retrievers/{retrieverIdOrName}` | Get retriever |
| PATCH | `/ssot/machine-learning/retrievers/{retrieverIdOrName}` | Update retriever |
| GET | `/ssot/machine-learning/retrievers/{retrieverIdOrName}/configurations` | Get retriever configurations |
| POST | `/ssot/machine-learning/retrievers/{retrieverIdOrName}/configurations` | Create retriever configuration |
| DELETE | `/ssot/machine-learning/retrievers/{retrieverIdOrName}/configurations/{retrieverConfigurationIdOrName}` | Delete retriever configuration |
| GET | `/ssot/machine-learning/retrievers/{retrieverIdOrName}/configurations/{retrieverConfigurationIdOrName}` | Get retriever configuration |
| PATCH | `/ssot/machine-learning/retrievers/{retrieverIdOrName}/configurations/{retrieverConfigurationIdOrName}` | Update retriever configuration |

## Metadata

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/metadata` | Get metadata |
| GET | `/ssot/metadata-entities` | Get metadata entities |

## Notebook AI

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/knowledge-space` | Get knowledge spaces |
| POST | `/ssot/knowledge-space` | Create knowledge space |
| GET | `/ssot/knowledge-space/config` | Get knowledge space configurations |
| POST | `/ssot/knowledge-space/config` | Create knowledge space configuration |
| DELETE | `/ssot/knowledge-space/config/{knowledgeSpaceConfigApiNameOrId}` | Delete knowledge space configuration |
| GET | `/ssot/knowledge-space/config/{knowledgeSpaceConfigApiNameOrId}` | Get knowledge space configuration |
| GET | `/ssot/knowledge-space/deep-research/{researchId}` | Get deep research status |
| PATCH | `/ssot/knowledge-space/deep-research/{researchId}` | Update deep research plan |
| POST | `/ssot/knowledge-space/deep-research/{researchId}/cancel` | Cancel running deep research job |
| POST | `/ssot/knowledge-space/deep-research/{researchId}/report` | Get deep research report |
| POST | `/ssot/knowledge-space/deep-research/{researchId}/run` | Run deep research |
| POST | `/ssot/knowledge-space/files/status` | Get file status |
| POST | `/ssot/knowledge-space/getKnowledgeForImport` | Get knowledge for import |
| POST | `/ssot/knowledge-space/importKnowledge` | Import knowledge |
| POST | `/ssot/knowledge-space/index-files` | Index files |
| GET | `/ssot/knowledge-space/library` | Get knowledge libraries |
| POST | `/ssot/knowledge-space/library` | Create knowledge library |
| POST | `/ssot/knowledge-space/library/remove-library` | Remove knowledge library |
| POST | `/ssot/knowledge-space/library/search` | Search knowledge libraries |
| PATCH | `/ssot/knowledge-space/library/{id}` | Update knowledge library |
| GET | `/ssot/knowledge-space/library/{libraryId}/details` | Get knowledge library details |
| POST | `/ssot/knowledge-space/presigned-urls` | Get presigned URLs |
| POST | `/ssot/knowledge-space/provision` | Provision knowledge space |
| POST | `/ssot/knowledge-space/remove-files` | Remove files |
| DELETE | `/ssot/knowledge-space/session/{knowledgeSpaceSessionId}` | Delete knowledge space session |
| GET | `/ssot/knowledge-space/session/{knowledgeSpaceSessionId}` | Get knowledge space session |
| POST | `/ssot/knowledge-space/space/{knowledgeSpaceApiNameOrId}/deep-research/source` | Add deep research as knowledge source |
| POST | `/ssot/knowledge-space/summary` | Get file chunks summary |
| DELETE | `/ssot/knowledge-space/{knowledgeSpaceApiNameOrId}` | Delete knowledge space |
| GET | `/ssot/knowledge-space/{knowledgeSpaceApiNameOrId}` | Get knowledge space |
| PATCH | `/ssot/knowledge-space/{knowledgeSpaceApiNameOrId}` | Update knowledge space |
| GET | `/ssot/knowledge-space/{knowledgeSpaceApiNameOrId}/details` | Get knowledge space details |
| GET | `/ssot/knowledge-space/{knowledgeSpaceApiNameOrId}/session/{knowledgeSpaceSessionId}/conversation` | Get session conversation |
| GET | `/ssot/knowledge-space/{knowledgeSpaceApiNameOrId}/sessions` | Get knowledge space sessions |
| POST | `/ssot/knowledge-space/{knowledgeSpaceApiNameOrId}/sessions` | Create knowledge space session |

## Private Network Routes

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/private-network-routes` | Get private network routes |
| POST | `/ssot/private-network-routes` | Create private network route |
| DELETE | `/ssot/private-network-routes/{routeIdOrName}` | Delete private network route |
| GET | `/ssot/private-network-routes/{routeIdOrName}` | Get private network route |

## Profile

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/profile/metadata` | Get profile metadata |
| GET | `/ssot/profile/metadata/{dataModelName}` | Get profile data model object metadata |
| GET | `/ssot/profile/{dataModelName}` | Get profile data model object |
| GET | `/ssot/profile/{dataModelName}/{id}` | Get profile data model object with search key |
| GET | `/ssot/profile/{dataModelName}/{id}/calculated-insights/{ciName}` | Get profile data model object and calculated insight with search key |
| GET | `/ssot/profile/{dataModelName}/{id}/{childDataModelName}` | Get profile data model object and child object with search key |

## Query (Data 360 SQL)

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/query-sql` | Submit SQL query |
| DELETE | `/ssot/query-sql/{queryId}` | Cancel SQL query |
| GET | `/ssot/query-sql/{queryId}` | Get SQL query status |
| GET | `/ssot/query-sql/{queryId}/rows` | Get SQL query rows |

## Query V1 & V2 (Legacy)

| Method | Path | Summary |
|---|---|---|
| POST | `/ssot/query` | Query data V1 |
| POST | `/ssot/queryv2` | Query data V2 |
| GET | `/ssot/queryv2/{nextBatchId}` | Query batch data V1 |

## Search Index

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/search-index` | Get semantic search definition details |
| POST | `/ssot/search-index` | Create semantic search |
| GET | `/ssot/search-index/config` | Get semantic search configuration |
| DELETE | `/ssot/search-index/{searchIndexApiNameOrId}` | Delete semantic search |
| GET | `/ssot/search-index/{searchIndexApiNameOrId}` | Get semantic search |
| PATCH | `/ssot/search-index/{searchIndexApiNameOrId}` | Update semantic search |

## Segments

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/segments` | Get segments |
| POST | `/ssot/segments` | Create segment |
| DELETE | `/ssot/segments/{segmentApiName}` | Delete segment |
| GET | `/ssot/segments/{segmentApiName}` | Get segments by API name |
| PATCH | `/ssot/segments/{segmentApiName}` | Update segment |
| POST | `/ssot/segments/{segmentApiName}/actions/count` | Count segment |
| POST | `/ssot/segments/{segmentApiName}/actions/deactivate` | Deactivate segment by name |
| GET | `/ssot/segments/{segmentApiName}/members` | Get segment members |
| GET | `/ssot/segments/{segmentId}` | Get segments by ID |
| POST | `/ssot/segments/{segmentId}/actions/deactivate` | Deactivate segment by ID |
| POST | `/ssot/segments/{segmentId}/actions/publish` | Publish segment |

## Universal ID Lookup

| Method | Path | Summary |
|---|---|---|
| GET | `/ssot/universalIdLookup/{entityName}/{dataSourceId}/{dataSourceObjectId}/{sourceRecordId}` | Lookup universal ID |
