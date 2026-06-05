# Multi-Stage Generation Pipeline Design

## Overview
The system converts natural language requirements into production-ready configuration through 4 modular stages.

---

## Stage 1: Intent Extraction

### Purpose
Parse unstructured user input into a structured intermediate representation.

### Input
- Free-form text (e.g., "Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments.")

### Output
```json
{
  "intent": {
    "summary": "string - concise project description",
    "features": ["list of feature names"],
    "audiences": ["list of user types"],
    "complexity": "low | medium | high"
  },
  "assumptions": [
    {"key": "feature_name", "assumption": "what we're assuming", "confidence": 0-1}
  ],
  "ambiguities": [
    {"area": "description", "options": ["option1", "option2"]}
  ],
  "clarificationNeeded": boolean
}
```

### Algorithm
1. **Tokenize** the input into feature mentions
2. **Classify** features (auth, data, UI, business logic, integrations)
3. **Extract** implicit assumptions (e.g., "premium plan" → payment system, subscription model)
4. **Identify** ambiguities and flag for clarification
5. **Assign confidence scores** to each extracted item

### Error Handling
- Vague input → Flag ambiguities, ask for clarification
- Conflicting requirements → Document, ask user to prioritize
- Missing critical info → Make documented assumptions

---

## Stage 2: System Design Layer

### Purpose
Convert parsed intent into logical application architecture.

### Input
- Intermediate Representation from Stage 1

### Output
```json
{
  "entities": [
    {
      "name": "User",
      "role": "core | supporting",
      "relationships": ["Contact", "Organization"],
      "businessRules": ["unique email", "password hashed"]
    }
  ],
  "userFlows": [
    {
      "name": "UserSignUp",
      "steps": ["input email/password", "validate", "create account", "login"],
      "actors": ["Guest"],
      "endpoints": ["POST /auth/signup"]
    }
  ],
  "roles": [
    {
      "id": "admin",
      "capabilities": ["view analytics", "manage users", "access premium"],
      "restrictions": []
    }
  ],
  "constraints": [
    {"type": "authorization", "rule": "only admins see analytics"},
    {"type": "payment", "rule": "premium features need active subscription"}
  ]
}
```

### Algorithm
1. **Identify core entities** (nouns in requirements)
2. **Map relationships** between entities
3. **Define user flows** (verbs = actions in requirements)
4. **Extract roles** (implied from requirements or explicit)
5. **Infer constraints** (authorization, payment, workflow rules)
6. **Cross-check** with intent for consistency

### Error Handling
- Missing entity → Infer from context or flag
- Conflicting roles → Ask user for clarification
- Circular dependencies → Restructure or reject

---

## Stage 3: Schema Generation

### Purpose
Generate concrete, executable configurations for each layer.

### Input
- System Design from Stage 2

### Output
4 parallel configurations:

#### A. Database Schema
```json
{
  "entities": [
    {
      "id": "user",
      "name": "User",
      "attributes": {
        "id": {"type": "string", "required": true},
        "email": {"type": "string", "required": true, "unique": true},
        "password_hash": {"type": "string", "required": true},
        "role": {"type": "enum", "enumValues": ["admin", "user"], "required": true}
      },
      "relationships": [
        {"type": "one-to-many", "target": "Contact", "cascade": true}
      ]
    }
  ]
}
```

#### B. API Schema
```json
{
  "endpoints": [
    {
      "path": "/auth/signup",
      "method": "POST",
      "entity": "User",
      "action": "create",
      "auth": {"required": false, "roles": []},
      "validation": {
        "requestSchema": {"email": "string", "password": "string"},
        "responseSchema": {"id": "string", "email": "string"}
      }
    }
  ]
}
```

#### C. UI Schema
```json
{
  "pages": [
    {
      "id": "dashboard",
      "path": "/dashboard",
      "name": "Dashboard",
      "auth": {"required": true, "roles": ["admin", "user"]},
      "components": [
        {
          "id": "contact_list",
          "type": "table",
          "bindings": {"dataSource": "GET /contacts", "fields": ["name", "email"]}
        }
      ]
    }
  ]
}
```

#### D. Auth Schema
```json
{
  "roles": [
    {
      "id": "admin",
      "name": "Administrator",
      "permissions": [
        {"resource": "analytics", "action": "read"},
        {"resource": "users", "action": "read"},
        {"resource": "users", "action": "delete"}
      ]
    }
  ],
  "gating": {
    "premiumFeatures": ["advanced_analytics", "bulk_export"],
    "requiredPlan": "premium"
  }
}
```

### Algorithm
1. **For each entity** → Generate DB table definition
2. **For each flow** → Generate API endpoints
3. **For each UI requirement** → Generate page + component definitions
4. **For each role** → Generate permission matrix
5. **Cross-reference** all layers (validated in Stage 4)

### Error Handling
- Orphaned entities → Flag and remove
- Unused endpoints → Flag and remove
- Missing field mappings → Infer or reject

---

## Stage 4: Refinement Layer

### Purpose
Validate consistency across all layers and auto-repair where possible.

### Input
- Database Schema
- API Schema
- UI Schema
- Auth Schema

### Output
- Validated, consistent configuration (or repair report)

### Validation Rules

#### Cross-Layer Consistency
1. **API → DB**: Every endpoint's response field must exist in DB entity
2. **UI → API**: Every UI data binding must map to valid API endpoint
3. **Auth → API**: Every endpoint's required roles must exist in auth schema
4. **Auth → UI**: Every page's restricted roles must exist in auth schema

#### Within-Layer Consistency
1. **DB**: No orphaned relationships, no circular dependencies
2. **API**: No duplicate paths+methods, all entities referenced
3. **UI**: No orphaned components, all bindings valid
4. **Auth**: No duplicate permissions, roles are defined

#### Logic Consistency
1. **Payment gating**: All premium-gated features have gating rules
2. **Authorization**: All protected endpoints match role definitions
3. **Workflows**: All workflows are achievable with available endpoints

### Algorithm
1. **Collect all validation errors** (see ValidationResult schema)
2. **Classify errors**: syntax, schema, consistency, logic
3. **Auto-repair where safe** (e.g., add missing fields, remove orphans)
4. **Flag errors requiring human input** (e.g., conflicting requirements)
5. **Return validation result with repair report**

### Repair Strategy
- **Syntax errors** → Auto-fix (valid JSON)
- **Missing required fields** → Add defaults or flag
- **Orphaned items** → Remove
- **Type mismatches** → Coerce if safe, flag if ambiguous
- **Conflicting logic** → Flag for user decision

### Error Handling
- Critical errors → Reject and return detailed error
- Warnings → Allow with annotation
- Repairable → Auto-repair and document

---

## Cross-Layer Validation Map

```
Database Entities
    ↓
API Endpoints (must reference existing entities)
    ↓
UI Components (must bind to valid endpoints)
    ↓
Auth Roles (must exist for all protected endpoints/pages)
    ↓
Business Logic (must be achievable with available flows)
```

---

## Error Categories

| Category | Layer | Auto-Fixable | Example |
|----------|-------|-------------|---------|
| Syntax | All | Yes | Invalid JSON |
| Schema Mismatch | All | No | Missing required field |
| Orphaned Reference | Cross | Yes | Endpoint references non-existent entity |
| Type Mismatch | Cross | Yes/No | API response type ≠ DB type |
| Authorization Conflict | Auth/API | No | Role required but not defined |
| Logic Error | Business | No | Circular permission dependency |

---

## Design Principles

1. **Modularity**: Each stage is independent and can be tested/debugged separately
2. **Determinism**: Same input → consistent output (within variance)
3. **Auditability**: Every decision is traceable (assumptions logged)
4. **Repairability**: Errors are fixed where safe, escalated where not
5. **Explainability**: Every generated item has justification from input

---

## Next Steps: Implementation

1. Implement each stage as a separate module
2. Build validation engine (detect errors)
3. Build repair engine (targeted fixes)
4. Build runtime simulator (prove it works)
5. Create test suite with real prompts + edge cases
6. Evaluate and iterate
