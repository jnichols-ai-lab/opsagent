targetScope = 'resourceGroup'

// Deployment entry point for the opsagent resource group.
//
//   azd provision                      # azd creates rg-<env name> and deploys this
//   az deployment group create -g rg-opsagent-dev -f infra/bicep/main.bicep
//
// Resource-group scope, not subscription scope: azd provisions into an existing
// (or auto-created) group, and everything below is group-scoped. A
// subscription-scope budget module is deliberately not here — the US$20 alert is
// a portal/CLI step because Microsoft.Consumption/budgets cannot be deployed at
// group scope.

@description('Short environment name. Drives naming and tags; azd supplies it from AZURE_ENV_NAME.')
@minLength(3)
@maxLength(20)
param environmentName string = 'opsagent-dev'

@description('Region for every resource. Australia East is the data-residency choice recorded in the ADR.')
param location string = 'australiaeast'

@description('Foundry (AIServices) account name. GLOBALLY UNIQUE: it becomes <name>.services.ai.azure.com and the subdomain stays reserved after deletion. Cannot be renamed.')
@minLength(2)
@maxLength(64)
param foundryName string = 'aif-opsagent-dev'

@description('Foundry project name. No hyphens: the portal rejects them inconsistently even though ARM allows them. Cannot be renamed after creation.')
@minLength(2)
@maxLength(33)
param projectName string = 'opsagent'

@description('Project display name shown in the Foundry portal.')
param projectDisplayName string = 'OpsAgent'

@description('Azure AI Search service name. GLOBALLY UNIQUE.')
@minLength(2)
@maxLength(60)
param searchName string = 'srch-opsagent-dev'

@description('Search tier. free = one per subscription, 50 MB, 3 indexes. basic only if the free service is already taken (roughly US$75/month) — tag it with an expiry and delete it after the W3 milestone.')
@allowed([
  'free'
  'basic'
])
param searchSku string = 'free'

@description('Object id that receives the data-plane role assignments. Defaults to the identity running the deployment, which is what makes DefaultAzureCredential work locally.')
param deployerObjectId string = deployer().objectId

@description('Principal type of the deploying identity. azd run by a human gives User; a CI service connection must set ServicePrincipal or the role assignments fail.')
@allowed([
  'User'
  'ServicePrincipal'
])
param deployerPrincipalType string = 'User'

@description('Chat model deployment. Must exist in the chosen region — confirm with: az cognitiveservices account list-models -n <foundry> -g <rg> -o table')
param chatModelName string = 'gpt-4o'

param chatModelVersion string = '2024-11-20'

@description('GlobalStandard has the widest default quota. Switch to Standard if the residency ADR requires in-region processing and quota allows it.')
@allowed([
  'GlobalStandard'
  'Standard'
  'DataZoneStandard'
])
param chatModelSku string = 'GlobalStandard'

@description('Capacity units (1 unit = 1,000 TPM).')
@minValue(1)
param chatModelCapacity int = 10

@description('Embedding model. One provider only: vectors from different models do not share a space (ADR-0007).')
param embeddingModelName string = 'text-embedding-3-small'

param embeddingModelVersion string = '1'

@minValue(1)
param embeddingModelCapacity int = 10

var tags = {
  project: 'opsagent'
  environment: environmentName
  managedBy: 'bicep'
  workload: 'opsagent'
}

module foundry 'modules/foundry.bicep' = {
  name: 'foundry'
  params: {
    name: foundryName
    location: location
    projectName: projectName
    projectDisplayName: projectDisplayName
    chatModelName: chatModelName
    chatModelVersion: chatModelVersion
    chatModelSku: chatModelSku
    chatModelCapacity: chatModelCapacity
    embeddingModelName: embeddingModelName
    embeddingModelVersion: embeddingModelVersion
    embeddingModelCapacity: embeddingModelCapacity
    deployerObjectId: deployerObjectId
    deployerPrincipalType: deployerPrincipalType
    tags: tags
  }
}

module search 'modules/search.bicep' = {
  name: 'search'
  params: {
    name: searchName
    location: location
    sku: searchSku
    deployerObjectId: deployerObjectId
    deployerPrincipalType: deployerPrincipalType
    tags: tags
  }
}

output foundryResourceName string = foundry.outputs.name
output foundryProjectName string = foundry.outputs.projectName
output foundryProjectEndpoint string = foundry.outputs.projectEndpoint
output foundryAccountEndpoint string = foundry.outputs.accountEndpoint
output searchServiceName string = search.outputs.name
output searchEndpoint string = search.outputs.endpoint
output resourceGroupName string = resourceGroup().name
output location string = location
