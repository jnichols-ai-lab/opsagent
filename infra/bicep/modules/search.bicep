// Azure AI Search, free tier, keyless.
//
// The free tier is the binding constraint on the whole retrieval design: one
// service per subscription, 50 MB, 3 indexes, 3 indexers, shared hardware. At
// 1536 dimensions a float32 vector is ~6 KB, so 800 chunks is ~5 MB of vectors
// plus text — comfortably inside 50 MB, and the reason not to index 5,000
// chunks or enable duplicate copies.

param name string
param location string
param sku string

param deployerObjectId string
@allowed([
  'User'
  'ServicePrincipal'
])
param deployerPrincipalType string

param tags object

// Search roles are not affected by the Foundry rename.
// Search Service Contributor:     7ca78c08-252a-4471-8644-bb5ff32d4ba0
// Search Index Data Contributor:  8ebe5a00-799e-43f5-93ac-243d3dce84a7
var searchServiceContributorRoleId = '7ca78c08-252a-4471-8644-bb5ff32d4ba0'
var searchIndexDataContributorRoleId = '8ebe5a00-799e-43f5-93ac-243d3dce84a7'

resource service 'Microsoft.Search/searchServices@2024-06-01-preview' = {
  name: name
  location: location
  sku: {
    name: sku
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    replicaCount: 1
    partitionCount: 1
    hostingMode: 'default'
    // Semantic ranker, free plan: 1,000 requests/month at no charge. The next
    // request returns a quota error, not a charge. One search request with
    // queryType=semantic uses one request, whatever the candidate count.
    semanticSearch: 'free'
    // Keyless. Queries and indexing use Entra ID tokens; no admin or query keys.
    disableLocalAuth: true
    authOptions: {
      aadOrApiKey: {
        aadAuthFailureMode: 'http401WithBearerChallenge'
      }
    }
    networkRuleSet: {
      ipRules: []
      bypass: 'None'
    }
  }
  tags: tags
}

resource serviceContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(service.id, deployerObjectId, searchServiceContributorRoleId)
  scope: service
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', searchServiceContributorRoleId)
    principalId: deployerObjectId
    principalType: deployerPrincipalType
  }
}

resource indexDataContributor 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(service.id, deployerObjectId, searchIndexDataContributorRoleId)
  scope: service
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', searchIndexDataContributorRoleId)
    principalId: deployerObjectId
    principalType: deployerPrincipalType
  }
}

output name string = service.name
output endpoint string = 'https://${service.name}.search.windows.net'
output id string = service.id
