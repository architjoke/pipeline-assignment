# System Design Layer Design

## Objective
Convert the Intermediate Representation (IR) into a logical application architecture that defines:
- Core entities and relationships
- User workflows and processes
- Role definitions and responsibilities
- Business constraints and rules

## Algorithm Flow

```
Intermediate Representation (IR)
   ↓
[1] Entity Extraction & Relationship Mapping
   ↓
[2] User Flow Definition
   ↓
[3] Role & Permission System Design
   ↓
[4] Business Constraint Identification
   ↓
[5] Cross-Component Consistency Check
   ↓
System Design Document
```

---

## Step 1: Entity Extraction & Relationship Mapping

### Goal
Identify core business entities and how they relate to each other.

### Input
- Features list from IR
- Entities list from IR
- Assumptions and context

### Methodology

#### 1.1 Entity Identification

From the IR, extract explicit entities:
```
Input: "Build a CRM with login, contacts, dashboard, role-based access..."
Explicit Entities: User, Contact, Dashboard, Role

Inferred Entities:
- From "role-based access" → Permission, Role
- From "login" → Session, Credential
- From "premium plan" → Subscription, Plan
- From "analytics" → Metric, Report
```

**Entity Classification:**
- **Core**: Directly mentioned in requirements (User, Contact)
- **Supporting**: Inferred as necessary (Permission, Session)
- **Infrastructure**: Needed for system operations (Audit, Setting)

#### 1.2 Relationship Mapping

For each entity pair, determine relationship type:

| Relationship | Pattern | Example |
|--------------|---------|---------|
| **One-to-Many** | Entity A "owns" many Entity B | User owns many Contacts |
| **Many-to-Many** | Entities share symmetric relationship | User ↔ Team (many-to-many) |
| **One-to-One** | Exclusive relationship | User ↔ Profile |
| **Self-Reference** | Entity relates to itself | Category → Parent Category |

**Rules for inferring relationships:**

1. **From requirements text:**
   - "User has contacts" → User 1--* Contact
   - "Users belong to teams" → User *--* Team
   - "Admin sees analytics" → Admin reads Analytics

2. **From domain knowledge:**
   - Every system needs Users and Sessions
   - Multi-tenant apps need Organization/Workspace entity
   - Role-based access needs Role and Permission

3. **Dependency ordering:**
   - User is always foundational
   - Plan/Subscription comes after User
   - Payment depends on both

### Output: Entity Relationship Model

```json
{
  "entities": [
    {
      "id": "user",
      "name": "User",
      "type": "core",
      "description": "System user account",
      "attributes": [
        {"name": "id", "importance": "critical"},
        {"name": "email", "importance": "critical"},
        {"name": "role", "importance": "high"},
        {"name": "subscription_status", "importance": "high"}
      ],
      "relationships": [
        {"type": "one-to-many", "target": "contact", "cascade": true},
        {"type": "one-to-one", "target": "subscription", "cascade": false},
        {"type": "many-to-many", "target": "team", "cascade": false}
      ]
    },
    {
      "id": "contact",
      "name": "Contact",
      "type": "core",
      "parent": "user",
      "attributes": [
        {"name": "id", "importance": "critical"},
        {"name": "name", "importance": "high"},
        {"name": "email", "importance": "high"}
      ],
      "relationships": [
        {"type": "many-to-one", "target": "user"}
      ]
    },
    {
      "id": "subscription",
      "name": "Subscription",
      "type": "supporting",
      "attributes": [
        {"name": "plan_tier", "importance": "critical"},
        {"name": "status", "importance": "critical"},
        {"name": "start_date", "importance": "high"},
        {"name": "end_date", "importance": "high"}
      ],
      "relationships": [
        {"type": "one-to-one", "target": "user"},
        {"type": "many-to-one", "target": "plan"}
      ]
    }
  ]
}
```

---

## Step 2: User Flow Definition

### Goal
Map out how users interact with the system (workflows/processes).

### Methodology

#### 2.1 Flow Identification

Extract from features and assumptions:

```
Feature: "login"
  → Flow: Authentication Flow
    Steps: Enter email → Enter password → Verify credentials → Create session → Redirect to dashboard

Feature: "admin can see analytics"
  → Flow: Admin Analytics Access
    Steps: Admin logs in → Navigates to analytics → System fetches aggregated data → Display visualizations

Feature: "role-based access"
  → Flow: Authorization Check
    Steps: User attempts action → Check user role → Check role permissions → Allow/Deny
```

#### 2.2 Flow Components

Each flow has:
- **Trigger**: What initiates the flow
- **Actors**: Who participates
- **Steps**: Sequence of actions
- **Decision Points**: Branching logic
- **Endpoints**: API calls needed
- **Data Mutations**: What gets created/updated

#### 2.3 Flow Types

| Type | Example | Complexity |
|------|---------|-----------|
| **Linear** | SignUp → Verify Email → Complete Profile | Simple |
| **Branching** | Login → Check 2FA → Route accordingly | Medium |
| **Async** | Send email → Wait for verification → Continue | Complex |
| **Workflow** | Approval flows with multiple steps | Complex |

### Output: User Flow Model

```json
{
  "flows": [
    {
      "id": "user_signup",
      "name": "User Sign Up",
      "trigger": "User visits signup page",
      "actors": ["guest"],
      "steps": [
        {
          "id": "input_credentials",
          "action": "User enters email and password",
          "data": {"email": "string", "password": "string"}
        },
        {
          "id": "validate_email",
          "action": "System validates email format",
          "decision": "Valid or invalid"
        },
        {
          "id": "create_user",
          "action": "Create user record",
          "endpoint": "POST /auth/signup",
          "mutation": {"entity": "user", "operation": "create"}
        },
        {
          "id": "send_verification",
          "action": "Send verification email",
          "async": true
        }
      ],
      "apiEndpointsNeeded": ["POST /auth/signup"],
      "dataEntitiesRequired": ["User"]
    },
    {
      "id": "admin_analytics_view",
      "name": "Admin Views Analytics",
      "trigger": "Admin navigates to /analytics",
      "actors": ["admin"],
      "prerequisites": ["user_authenticated", "user_is_admin"],
      "steps": [
        {
          "id": "check_permission",
          "action": "Verify admin role"
        },
        {
          "id": "fetch_data",
          "action": "Fetch aggregated analytics",
          "endpoint": "GET /analytics"
        },
        {
          "id": "render_dashboard",
          "action": "Render analytics dashboard"
        }
      ],
      "apiEndpointsNeeded": ["GET /analytics"],
      "dataEntitiesRequired": ["User", "Metric", "Analytics"],
      "roleRestriction": ["admin"]
    },
    {
      "id": "payment_subscription",
      "name": "User Upgrades to Premium",
      "trigger": "User clicks upgrade button",
      "actors": ["user"],
      "prerequisites": ["user_authenticated", "user_has_free_plan"],
      "steps": [
        {
          "id": "select_plan",
          "action": "User selects premium plan"
        },
        {
          "id": "enter_payment",
          "action": "User enters payment details"
        },
        {
          "id": "process_payment",
          "action": "Process payment via Stripe",
          "external": "stripe",
          "async": true
        },
        {
          "id": "update_subscription",
          "action": "Update subscription status",
          "endpoint": "PUT /subscription",
          "mutation": {"entity": "subscription", "operation": "update"}
        },
        {
          "id": "grant_access",
          "action": "Enable premium features",
          "sideEffect": "unlock_analytics, unlock_export"
        }
      ],
      "apiEndpointsNeeded": ["GET /plans", "POST /payment/charge", "PUT /subscription"],
      "dataEntitiesRequired": ["User", "Subscription", "Plan", "Payment"],
      "externalServices": ["payment_processor"]
    }
  ]
}
```

---

## Step 3: Role & Permission System Design

### Goal
Define user roles and what they can do.

### Methodology

#### 3.1 Role Identification

From IR, extract roles:

```
Explicit: "admins can see analytics" → admin role
Implicit: "role-based access" → implies multiple roles
Default: Every system needs "user" role
Common patterns: admin, user, guest, moderator
```

#### 3.2 Permission Design

For each role, define permissions as: `resource.action`

```
Admin role:
  - analytics.view (see all analytics)
  - users.read (view user list)
  - users.delete (delete users)
  - settings.manage (manage system settings)

User role:
  - contacts.create (add contacts)
  - contacts.read_own (view own contacts)
  - contacts.update_own (edit own contacts)
  - subscription.view (see subscription status)
  - analytics.view_own (see own analytics only)
```

#### 3.3 Permission Hierarchy

```
  super_admin
    ↓
  admin
    ↓
  user
    ↓
  guest
```

Lower roles inherit subset of upper roles' permissions (not always strict hierarchy).

#### 3.4 Feature Gating

Link features to roles:

```
Feature "Export Contacts" → requires role "user" AND plan "premium"
Feature "Admin Panel" → requires role "admin"
Feature "Advanced Analytics" → requires plan "premium"
```

### Output: Role & Permission Model

```json
{
  "roles": [
    {
      "id": "admin",
      "name": "Administrator",
      "description": "Full system access",
      "hierarchy_level": 2,
      "permissions": [
        {"resource": "users", "action": "read"},
        {"resource": "users", "action": "delete"},
        {"resource": "analytics", "action": "view"},
        {"resource": "settings", "action": "manage"}
      ]
    },
    {
      "id": "user",
      "name": "Regular User",
      "description": "Standard user access",
      "hierarchy_level": 1,
      "permissions": [
        {"resource": "contacts", "action": "create"},
        {"resource": "contacts", "action": "read_own"},
        {"resource": "contacts", "action": "update_own"},
        {"resource": "contacts", "action": "delete_own"}
      ]
    }
  ],
  "featureGating": [
    {
      "feature": "export_contacts",
      "required_role": "user",
      "required_plan": "premium",
      "restricted_from": ["free_plan"]
    },
    {
      "feature": "admin_panel",
      "required_role": "admin",
      "required_plan": null
    }
  ]
}
```

---

## Step 4: Business Constraint Identification

### Goal
Define business rules and constraints.

### Types of Constraints

| Type | Example | Enforced Where |
|------|---------|---|
| **Authorization** | Only admins see analytics | API middleware |
| **Validation** | Email must be unique | DB + API |
| **Workflow** | Subscription must exist before payment | Business logic |
| **Temporal** | Premium features expire after 30 days | DB + scheduler |
| **Business Rule** | Free tier max 100 contacts | API/DB |

### Constraint Extraction

From IR and features:

```
"role-based access"
  → Constraint: Users can only access resources with appropriate role

"premium plan with payments"
  → Constraint: Premium features require active subscription
  → Constraint: Payments must be processed before granting access

"admins can see analytics"
  → Constraint: Only admin role can view /analytics endpoint
```

### Output: Constraint Model

```json
{
  "constraints": [
    {
      "id": "auth_admin_analytics",
      "type": "authorization",
      "description": "Only admins can access analytics",
      "enforcement": "api_middleware",
      "endpoint": "GET /analytics",
      "rule": "user.role == 'admin'"
    },
    {
      "id": "payment_subscription_link",
      "type": "workflow",
      "description": "Subscription must have active payment",
      "enforcement": "business_logic",
      "rule": "subscription.status = 'active' IFF payment.status = 'success'"
    },
    {
      "id": "feature_gating_premium",
      "type": "business_rule",
      "description": "Advanced analytics requires premium",
      "enforcement": "api + ui",
      "feature": "analytics_export",
      "rule": "subscription.plan = 'premium'"
    },
    {
      "id": "data_isolation",
      "type": "authorization",
      "description": "Users can only see own contacts",
      "enforcement": "database_query_filter",
      "entity": "Contact",
      "rule": "contact.owner_id = current_user.id"
    }
  ]
}
```

---

## Step 5: Cross-Component Consistency Check

### Goal
Verify that entities, flows, roles, and constraints align.

### Checks

1. **Entity ↔ Flow**: All entities used in flows are defined
2. **Flow ↔ Endpoint**: All flows reference valid APIs (not yet defined, but checked later)
3. **Role ↔ Constraint**: All role-based constraints reference defined roles
4. **Feature ↔ Role**: All gated features reference defined roles
5. **Constraint ↔ Entity**: All constraints reference valid entities

### Output: System Design Document

```json
{
  "entities": [...],
  "flows": [...],
  "roles": [...],
  "constraints": [...],
  "consistency_checks": [
    {
      "check": "all_flows_valid",
      "status": "pass"
    },
    {
      "check": "all_roles_defined",
      "status": "pass"
    },
    {
      "check": "all_entities_referenced",
      "status": "pass"
    }
  ],
  "design_summary": {
    "entity_count": 5,
    "flow_count": 8,
    "role_count": 3,
    "constraint_count": 6
  }
}
```

---

## Implementation Notes

1. **Entity Identification**: Pattern matching + domain heuristics
2. **Relationship Inference**: Rule-based from text patterns
3. **Flow Mapping**: Extract from feature descriptions
4. **Role Definition**: Combine explicit mentions + common patterns
5. **Constraint Extraction**: Pattern matching on keywords

## Error Handling

- **Missing entities**: Flag as potential issue
- **Orphaned roles**: Flag if no features use them
- **Circular constraints**: Detect and reject
- **Ambiguous relationships**: Ask for clarification

## Quality Checks

- Entities are well-defined
- All flows reference valid entities
- All constraints reference valid roles/entities
- No circular dependencies
- Role hierarchy is consistent
