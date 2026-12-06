// Microsoft Foundry: one AIServices account (the "resource") plus one project,
// two model deployments, and the data-plane role assignment that keeps auth
// keyless.
//
// Names matter more than usual here: both the account name and the project name
// are effectively permanent. The account name becomes the custom subdomain
// (<name>.services.ai.azure.com) and stays reserved after a soft delete until it
// is purged, so a typo costs a new name rather than an edit.

param name string
param location string
param projectName string
param projectDisplayName string

param chatModelName string
param chatModelVersion string
param chatModelSku string
param chatModelCapacity int

param embeddingModelName string
param embeddingModelVersion string
param embeddingModelCapacity int

param deployerObjectId string
@allowed([
  'User'
  'ServicePrincipal'
])
param deployerPrincipalType string

param tags object

// Foundry RBAC roles were renamed in 2026 (Azure AI User -> Foundry User). Role
// GUIDs are stable across the rename and are the only safe identifier to use in
// code, so use them instead of display names.
// Foundry User:              53ca6127-db72-4b80-b1b0-d745d6d5456d
// Foundry Project Manager:   eadc314b-1a2d-4efa-be10-5d325db5065e
// Foundry Account Owner:     e47c6f54-e4a2-4754-9501-8e0985b135e1
// Foundry Owner:             c883944f-8b7b-4483-af10-35834be79c4a
//
// Deliberately NOT used: "Azure AI Developer". Despite the name it is scoped to
// Azure Machine Learning workspaces and Foundry hubs, not to Foundry projects —
// the docs now say so explicitly. "Cognitive Services OpenAI User" also still
// works for inference but grants nothing project-level, so one precise role is
// better than two overlapping ones.
var foundryUserRoleId = '53ca6127-db72-4b80-b1b0-d745d6d5456d'

resource account 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: name
  location: location
  kind: 'AIServices'
  sku: {
    name: 'S0'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    customSubDomainName: name
    // Required to host Foundry projects. Immutable after creation: if projects
    // are unavailable in the portal, the account was created without it.
    allowProjectManagement: true
    // Keyless only. DefaultAzureCredential / managed identity, no keys in .env.
    disableLocalAuth: true
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      defaultAction: 'Allow'
    }
  }
  tags: tags
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: account
  name: projectName
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    displayName: projectDisplayName
  }
  tags: tags
}

// Week 2 needs exactly two deployments: a frontier chat model and the embedding
// model. The small tier from ADR-0007 is added with the routing experiment, not
// before — every extra deployment is another way for Monday to go wrong.
resource chatDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: account
  name: 'chat'
  sku: {
    name: chatModelSku
    capacity: chatModelCapacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: chatModelName
      version: chatModelVersion
    }
  }
}

resource embeddingDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: account
  name: 'embed'
  sku: {
    name: 'Standard'
    capacity: embeddingModelCapacity
  }
  properties: {
    model: {
      format: 'OpenAI'
      name: embeddingModelName
      version: embeddingModelVersion
    }
  }
  dependsOn: [
    chatDeployment
  ]
}

// Foundry User on the account scope: build and call models in the project with
// Entra ID. CI's managed identity gets the same role at project scope later.
resource foundryUserAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(account.id, deployerObjectId, foundryUserRoleId)
  scope: account
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', foundryUserRoleId)
    principalId: deployerObjectId
    principalType: deployerPrincipalType
  }
}

output name string = account.name
output projectName string = project.name
output accountEndpoint string = 'https://${account.name}.services.ai.azure.com'
output projectEndpoint string = 'https://${account.name}.services.ai.azure.com/api/projects/${project.name}'
output projectId string = project.id
