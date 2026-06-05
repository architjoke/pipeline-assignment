# Schema Generation Stage Design

## Objective
Convert the System Design Document into 4 concrete, executable schemas:
1. **Database Schema** (tables, fields, relationships)
2. **API Schema** (endpoints, methods, validation)
3. **UI Schema** (pages, components, bindings)
4. **Auth Schema** (roles, permissions, gating)

## Algorithm Flow

```
System Design Document
   ↓
[1] Database Schema Generation (from entities)
   ↓
[2] API Schema Generation (from flows + entities)
   ↓
[3] UI Schema Generation (from flows + constraints)
   ↓
[4] Auth Schema Generation (from roles + constraints)
   ↓
[5] Field Mapping & Cross-Reference
   ↓
Concrete Schemas (ready for generation)
```

---

## Step 1: Database Schema Generation

### Goal
Convert entities into database table definitions.

### Input
- Entities list from System Design
- Entity relationships
- Attributes with types and constraints

### Methodology

#### 1.1 Table Generation

For each entity, create a table:

```json
Entity: User
  ↓
Table: users
  Columns:
    - id (PRIMARY KEY, UUID)
    - email (VARCHAR, UNIQUE, NOT NULL)
    - password_hash (VARCHAR, NOT NULL)
    - role (ENUM, NOT NULL, default: 'user')
    - created_at (TIMESTAMP, NOT NULL)
    - updated_at (TIMESTAMP, NOT NULL)
```

#### 1.2 Data Type Mapping

| Attribute Type | SQL Type | Validation |
|---|---|---|
| string | VARCHAR(255) | required, max_length |
| number | INT or DECIMAL | range, precision |
| boolean | BOOLEAN | none |
| date | TIMESTAMP | none |
| enum | ENUM or INT(FK) | fixed values |
| reference | FOREIGN KEY | referential integrity |
| array | JSON or separate table | depends on DB |

#### 1.3 Relationship Mapping

**One-to-Many:**
```
User 1--* Contact
  ↓ In DB:
  contacts table has:
    - id (PK)
    - user_id (FK → users.id)
    - ON DELETE CASCADE (if cascade: true)
```

**Many-to-Many:**
```
User *--* Team
  ↓ In DB:
  junction table: user_teams
    - user_id (FK → users.id)
    - team_id (FK → teams.id)
    - PRIMARY KEY (user_id, team_id)
```

#### 1.4 Constraint Generation

From entities and constraints:

```
Constraint: Email must be unique
  ↓ DB:
  ALTER TABLE users ADD CONSTRAINT uk_users_email UNIQUE (email);

Constraint: user_id not null
  ↓ DB:
  ALTER TABLE contacts
  ADD CONSTRAINT fk_contacts_user
  FOREIGN KEY (user_id) REFERENCES users(id);
```

### Output: Database Schema

```json
{
  "tables": [
    {
      "name": "users",
      "entity_id": "user",
      "columns": [
        {"name": "id", "type": "UUID", "pk": true, "nullable": false},
        {"name": "email", "type": "VARCHAR(255)", "unique": true, "nullable": false},
        {"name": "password_hash", "type": "VARCHAR(255)", "nullable": false},
        {"name": "role", "type": "ENUM('admin','user')", "default": "'user'"},
        {"name": "subscription_status", "type": "VARCHAR(50)", "default": "'free'"},
        {"name": "created_at", "type": "TIMESTAMP", "default": "CURRENT_TIMESTAMP"},
        {"name": "updated_at", "type": "TIMESTAMP", "onupdate": "CURRENT_TIMESTAMP"}
      ],
      "indexes": [
        {"columns": ["email"], "unique": true},
        {"columns": ["role"]}
      ]
    },
    {
      "name": "contacts",
      "entity_id": "contact",
      "columns": [
        {"name": "id", "type": "UUID", "pk": true},
        {"name": "user_id", "type": "UUID", "fk": "users.id", "nullable": false},
        {"name": "name", "type": "VARCHAR(255)", "nullable": false},
        {"name": "email", "type": "VARCHAR(255)"},
        {"name": "created_at", "type": "TIMESTAMP", "default": "CURRENT_TIMESTAMP"}
      ],
      "constraints": [
        {
          "type": "foreign_key",
          "columns": ["user_id"],
          "references": "users.id",
          "on_delete": "CASCADE"
        }
      ]
    },
    {
      "name": "subscriptions",
      "entity_id": "subscription",
      "columns": [
        {"name": "id", "type": "UUID", "pk": true},
        {"name": "user_id", "type": "UUID", "fk": "users.id", "unique": true},
        {"name": "plan", "type": "ENUM('free','premium')", "default": "'free'"},
        {"name": "status", "type": "ENUM('active','expired','cancelled')", "nullable": false},
        {"name": "start_date", "type": "TIMESTAMP", "nullable": false},
        {"name": "end_date", "type": "TIMESTAMP"},
        {"name": "renewal_date", "type": "TIMESTAMP"}
      ]
    }
  ],
  "consistency": {
    "foreign_keys": 3,
    "unique_constraints": 2,
    "indexes": 5
  }
}
```

---

## Step 2: API Schema Generation

### Goal
Generate REST API endpoints from flows and entities.

### Methodology

#### 2.1 Standard CRUD Endpoints

For each entity:

```
Entity: Contact
  ↓
Endpoints:
  - GET /contacts          (list)
  - GET /contacts/:id      (read)
  - POST /contacts         (create)
  - PUT /contacts/:id      (update)
  - DELETE /contacts/:id   (delete)
```

#### 2.2 Custom Endpoints from Flows

From flows, extract non-standard endpoints:

```
Flow: "User Sign Up"
  → POST /auth/signup
  → POST /auth/verify-email
  → POST /auth/login

Flow: "Admin Views Analytics"
  → GET /analytics
  → GET /analytics/summary
  → GET /analytics/:metric
```

#### 2.3 Request/Response Schema

For each endpoint, define validation:

```
POST /contacts
  Request:
    {
      "name": "string, required, max 255",
      "email": "string, email format",
      "phone": "string, optional"
    }
  Response:
    {
      "id": "uuid",
      "name": "string",
      "email": "string",
      "created_at": "timestamp"
    }
  Status: 201 (Created)
```

#### 2.4 Auth & Permissions

For each endpoint, define access:

```
GET /analytics
  Auth: required
  Roles: [admin]
  Error: 403 Forbidden if not admin

POST /contacts
  Auth: required
  Roles: [user]
  Gating: Requires active subscription
  Error: 402 Payment Required if free plan
```

#### 2.5 Business Logic Hooks

Link endpoints to constraints:

```
POST /subscription/upgrade
  Pre-Hook:
    - Verify payment processor available
    - Check user has valid payment method
  Action:
    - Charge payment
    - Update subscription status
  Post-Hook:
    - Send confirmation email
    - Log audit entry
```

### Output: API Schema

```json
{
  "endpoints": [
    {
      "path": "/contacts",
      "method": "GET",
      "entity": "contact",
      "action": "list",
      "auth": {
        "required": true,
        "roles": ["user", "admin"]
      },
      "validation": {
        "query": {
          "page": {"type": "number", "default": 1},
          "limit": {"type": "number", "default": 20}
        },
        "response": {
          "type": "array",
          "items": {
            "id": "string",
            "name": "string",
            "email": "string"
          }
        }
      },
      "gating": {
        "requiresSubscription": false
      }
    },
    {
      "path": "/contacts",
      "method": "POST",
      "entity": "contact",
      "action": "create",
      "auth": {
        "required": true,
        "roles": ["user"]
      },
      "validation": {
        "requestSchema": {
          "type": "object",
          "required": ["name"],
          "properties": {
            "name": {"type": "string", "maxLength": 255},
            "email": {"type": "string", "format": "email"},
            "phone": {"type": "string"}
          }
        },
        "responseSchema": {
          "id": "string",
          "name": "string",
          "email": "string",
          "created_at": "string"
        }
      },
      "businessLogic": {
        "preHook": "validate_user_not_at_limit",
        "postHook": "send_contact_created_event"
      }
    },
    {
      "path": "/auth/signup",
      "method": "POST",
      "entity": "user",
      "action": "create",
      "auth": {
        "required": false,
        "roles": []
      },
      "validation": {
        "requestSchema": {
          "email": {"type": "string", "format": "email"},
          "password": {"type": "string", "minLength": 8}
        },
        "responseSchema": {
          "user_id": "string",
          "token": "string"
        }
      },
      "businessLogic": {
        "preHook": "check_email_not_exists",
        "postHook": "send_verification_email"
      }
    },
    {
      "path": "/analytics",
      "method": "GET",
      "entity": "analytics",
      "action": "read",
      "auth": {
        "required": true,
        "roles": ["admin"]
      },
      "validation": {
        "responseSchema": {
          "total_users": "number",
          "active_subscriptions": "number",
          "revenue": "number"
        }
      },
      "gating": {
        "requiresRole": "admin"
      }
    }
  ],
  "consistency": {
    "fieldMappings": {
      "contact.name": "/contacts response.name",
      "contact.email": "/contacts response.email"
    },
    "roleDefinitions": ["admin", "user"],
    "authMechanisms": ["JWT"]
  }
}
```

---

## Step 3: UI Schema Generation

### Goal
Define UI pages and components that interact with APIs.

### Methodology

#### 3.1 Page Identification

From flows and constraints, identify needed pages:

```
Flow: User Sign Up
  → Page: /signup (form)

Flow: User Views Contacts
  → Page: /contacts (list + table)

Flow: User Views Dashboard
  → Page: /dashboard (dashboard)

Flow: Admin Views Analytics
  → Page: /analytics (admin-only dashboard)
```

#### 3.2 Component Mapping

For each page, define components:

```
Page: /contacts
  Components:
    - ContactList (table, displays contacts)
    - AddContactButton (button, opens form)
    - ContactForm (form, creates/edits contact)
    - SearchBar (search, filters list)
    - Pagination (controls)
```

#### 3.3 API Bindings

Link components to endpoints:

```
Component: ContactList (table)
  DataSource: GET /contacts
  Columns:
    - name (from response.name)
    - email (from response.email)
  Actions:
    - Edit: Navigates to /contacts/:id
    - Delete: Calls DELETE /contacts/:id
```

#### 3.4 Auth & Visibility

Define access control per page:

```
Page: /dashboard
  Auth: required
  Roles: [user]
  Components:
    - UserGreeting (visible to all users)
    - ContactStats (visible to all users)
    - PremiumBadge (visible only if subscription.plan = 'premium')

Page: /analytics
  Auth: required
  Roles: [admin]
  Restricted: Free users cannot see
```

### Output: UI Schema

```json
{
  "pages": [
    {
      "id": "signup_page",
      "path": "/signup",
      "name": "Sign Up",
      "auth": {
        "required": false
      },
      "components": [
        {
          "id": "signup_form",
          "type": "form",
          "title": "Create Account",
          "fields": [
            {"name": "email", "type": "email", "required": true},
            {"name": "password", "type": "password", "required": true}
          ],
          "bindings": {
            "submitEndpoint": "POST /auth/signup",
            "successRedirect": "/dashboard"
          }
        }
      ]
    },
    {
      "id": "contacts_page",
      "path": "/contacts",
      "name": "My Contacts",
      "auth": {
        "required": true,
        "roles": ["user"]
      },
      "components": [
        {
          "id": "contacts_table",
          "type": "table",
          "title": "Contacts",
          "bindings": {
            "dataSource": "GET /contacts",
            "fields": ["name", "email"],
            "rowActions": ["edit", "delete"]
          }
        },
        {
          "id": "add_contact_button",
          "type": "button",
          "label": "Add Contact",
          "action": "openModal(add_contact_form)"
        },
        {
          "id": "add_contact_form",
          "type": "form",
          "title": "Add Contact",
          "bindings": {
            "submitEndpoint": "POST /contacts"
          }
        }
      ]
    },
    {
      "id": "analytics_page",
      "path": "/analytics",
      "name": "Analytics Dashboard",
      "auth": {
        "required": true,
        "roles": ["admin"]
      },
      "components": [
        {
          "id": "metrics_card",
          "type": "dashboard",
          "bindings": {
            "dataSource": "GET /analytics"
          }
        }
      ]
    }
  ],
  "consistency": {
    "componentToEndpointMap": {
      "contacts_table": "GET /contacts",
      "add_contact_form": "POST /contacts"
    },
    "endpointToFieldMap": {
      "GET /contacts": ["name", "email", "created_at"]
    }
  }
}
```

---

## Step 4: Auth Schema Generation

### Goal
Define authorization system (roles, permissions, gating).

### Methodology

#### 4.1 Role Creation

From System Design, create role definitions:

```
Role: admin
  Permissions:
    - users.read (read all users)
    - users.delete (delete users)
    - analytics.view (view system analytics)
    - settings.manage (manage system settings)

Role: user
  Permissions:
    - contacts.create (create contacts)
    - contacts.read_own (read own contacts)
    - subscription.view (view own subscription)
```

#### 4.2 Permission Matrix

Create a matrix of resources and actions:

```
         | users.read | users.delete | analytics.view | settings.manage |
---------|----------|----------|----------|----------|
admin    | ✓        | ✓        | ✓        | ✓        |
user     | ✗        | ✗        | ✗        | ✗        |
guest    | ✗        | ✗        | ✗        | ✗        |
```

#### 4.3 Feature Gating

Define which features require which plans:

```
Feature: export_contacts
  Requires: plan = 'premium'
  Restricted: plan = 'free'
  Gating Rule: IF subscription.plan != 'premium' THEN disable_feature

Feature: admin_panel
  Requires: role = 'admin'
  Restricted: role != 'admin'
  Gating Rule: IF user.role != 'admin' THEN deny_access
```

### Output: Auth Schema

```json
{
  "roles": [
    {
      "id": "admin",
      "name": "Administrator",
      "permissions": [
        {"resource": "users", "action": "read"},
        {"resource": "users", "action": "delete"},
        {"resource": "analytics", "action": "read"},
        {"resource": "settings", "action": "manage"}
      ]
    },
    {
      "id": "user",
      "name": "Regular User",
      "permissions": [
        {"resource": "contacts", "action": "create"},
        {"resource": "contacts", "action": "read_own"},
        {"resource": "contacts", "action": "update_own"},
        {"resource": "subscription", "action": "read"}
      ]
    }
  ],
  "permissions": [
    {
      "id": "contacts.create",
      "description": "Create a new contact"
    },
    {
      "id": "analytics.read",
      "description": "Read analytics data"
    }
  ],
  "gating": {
    "featuresByPlan": {
      "free": ["basic_contacts", "profile"],
      "premium": ["export", "advanced_analytics", "team_collaboration"]
    },
    "featuresByRole": {
      "admin": ["user_management", "analytics", "system_settings"],
      "user": ["contact_management"]
    }
  }
}
```

---

## Step 5: Field Mapping & Cross-Reference

### Goal
Ensure all 4 schemas reference consistent data.

### Methodology

#### 5.1 DB → API Mapping

Every API response field must exist in DB:

```
GET /contacts response: {id, name, email, created_at}
  ↓ Check DB table contacts has: id ✓, name ✓, email ✓, created_at ✓
```

#### 5.2 API → UI Mapping

Every UI component binding must reference valid API:

```
Component: ContactList
  DataSource: GET /contacts ✓
  Fields: name ✓, email ✓
```

#### 5.3 Auth → API Mapping

Every API auth requirement must reference defined role:

```
GET /analytics auth.roles: ["admin"]
  ✓ admin role exists in auth schema
```

#### 5.4 Auth → UI Mapping

Every page auth requirement must reference defined role:

```
Page: /analytics auth.roles: ["admin"]
  ✓ admin role exists
  ✓ No free users can access
```

### Output: Mapping Document

```json
{
  "db_api_mappings": [
    {
      "endpoint": "GET /contacts",
      "db_table": "contacts",
      "field_mappings": {
        "response.id": "contacts.id",
        "response.name": "contacts.name",
        "response.email": "contacts.email"
      }
    }
  ],
  "api_ui_mappings": [
    {
      "ui_component": "contacts_table",
      "api_endpoint": "GET /contacts",
      "field_bindings": {
        "table.columns.name": "response.name",
        "table.columns.email": "response.email"
      }
    }
  ],
  "auth_consistency": [
    {
      "endpoint": "GET /analytics",
      "required_roles": ["admin"],
      "roles_exist": true
    }
  ]
}
```

---

## Implementation Notes

1. **Database Generation**: Template-based SQL generation
2. **API Generation**: OpenAPI/Swagger generation from schema
3. **UI Generation**: React component generation or JSON config
4. **Auth Generation**: RBAC matrix + gating rules

## Error Handling

- **Orphaned DB columns**: Flag if not used in any API
- **Missing DB fields**: Flag if API references non-existent field
- **Invalid role references**: Flag if auth references undefined role
- **Type mismatches**: Coerce or reject

## Validation

- All API fields have DB backing
- All UI bindings reference valid APIs
- All role references are defined
- No circular dependencies
