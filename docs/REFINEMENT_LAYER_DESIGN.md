# Refinement Layer Design

## Objective
Validate consistency across all 4 schemas and automatically repair fixable errors.

This is the **CORE ENGINE** that ensures output reliability.

## Algorithm Flow

```
Schemas (DB, API, UI, Auth)
   ↓
[1] Syntax Validation
   ↓
[2] Schema Conformance Check
   ↓
[3] Cross-Layer Consistency Check
   ↓
[4] Logic Validation
   ↓
[5] Error Classification & Repair
   ↓
Validation Result + Repair Report
```

---

## Step 1: Syntax Validation

### Goal
Ensure all outputs are valid JSON and follow structure.

### Checks

#### 1.1 JSON Validity
```python
- Is it valid JSON? (parse check)
- All required fields present?
- All values have correct type?
```

#### 1.2 Schema Conformance
```
For each schema, verify against core-schemas.json:
  - DatabaseSchema conforms to schema? ✓/✗
  - APISchema conforms? ✓/✗
  - UISchema conforms? ✓/✗
  - AuthSchema conforms? ✓/✗
```

### Output: Syntax Errors

```json
{
  "type": "syntax",
  "layer": "database",
  "severity": "error",
  "message": "Missing required field: entities",
  "path": "database.entities"
}
```

---

## Step 2: Schema Conformance Check

### Goal
Verify each layer follows its own internal rules.

### Database Schema Checks

```
For each table:
  ✓ Has primary key
  ✓ All columns have types
  ✓ No duplicate column names
  ✓ Foreign keys reference valid tables
  ✓ Unique constraints are valid

Example Error:
  {
    "type": "schema",
    "layer": "database",
    "severity": "error",
    "message": "Column 'user_id' references undefined table 'user'",
    "path": "tables[1].columns[0].fk"
  }
```

### API Schema Checks

```
For each endpoint:
  ✓ Path is non-empty
  ✓ Method is valid (GET|POST|PUT|DELETE)
  ✓ Request/response schemas are objects
  ✓ Auth roles are defined
  ✓ No duplicate path+method combinations

Example Error:
  {
    "type": "schema",
    "layer": "api",
    "severity": "error",
    "message": "Duplicate endpoint: GET /contacts",
    "path": "endpoints[0]"
  }
```

### UI Schema Checks

```
For each page:
  ✓ Has non-empty path
  ✓ Has unique id
  ✓ Auth roles are defined
  ✓ All component ids are unique within page
  ✓ Component types are valid

Example Error:
  {
    "type": "schema",
    "layer": "ui",
    "severity": "error",
    "message": "Invalid component type: 'invalid_type'",
    "path": "pages[0].components[0].type"
  }
```

### Auth Schema Checks

```
For each role:
  ✓ Has unique id
  ✓ Has at least one permission
  ✓ Permission resources are strings
  ✓ Permission actions are strings

Example Error:
  {
    "type": "schema",
    "layer": "auth",
    "severity": "error",
    "message": "Role missing permissions",
    "path": "roles[0].permissions"
  }
```

---

## Step 3: Cross-Layer Consistency Check

### Goal
Ensure all layers reference each other correctly.

### DB ↔ API Consistency

**Rule 1: API responses must have DB backing**
```
For each endpoint returning data:
  For each field in response schema:
    ✓ Field exists in source DB table

Example Error:
  {
    "type": "consistency",
    "layer": "cross_layer",
    "severity": "error",
    "message": "API endpoint GET /contacts returns field 'phone' but DB table 'contacts' has no 'phone' column",
    "path": "api.endpoints[0].validation.responseSchema"
  }

Auto-Repair:
  Option 1: Remove field from response
  Option 2: Add column to DB table
  → Ask which, or use default (remove from API)
```

**Rule 2: API create/update requests must match DB table**
```
For each endpoint that mutates data:
  For each field in request schema:
    ✓ Field exists in target DB table OR
    ✓ Field is computed (skip)

Example: POST /contacts
  Request has: {name, email, owner_id}
  DB table contacts has: {id, name, email, user_id, created_at}
  Issue: Request has 'owner_id' but DB has 'user_id'
  
Auto-Repair: Rename 'owner_id' → 'user_id' in both request and DB
```

### API ↔ UI Consistency

**Rule 1: UI data bindings must reference valid endpoints**
```
For each UI component with a dataSource:
  ✓ Endpoint exists in API schema
  ✓ HTTP method is GET or matches action

Example Error:
  {
    "type": "consistency",
    "layer": "cross_layer",
    "severity": "error",
    "message": "UI component 'contacts_table' binds to 'GET /contacts_list' but endpoint not found in API",
    "path": "ui.pages[0].components[0].bindings.dataSource"
  }

Auto-Repair: Search for similar endpoint or flag for manual review
```

**Rule 2: UI component fields must exist in API response**
```
For each UI table/form binding:
  For each displayed field:
    ✓ Field exists in API response

Example Error:
  {
    "type": "consistency",
    "layer": "cross_layer",
    "severity": "error",
    "message": "UI table displays field 'phone' but GET /contacts doesn't return it",
    "path": "ui.pages[0].components[0].bindings.fields"
  }

Auto-Repair: Remove field from UI or add to API response
```

### Auth ↔ API Consistency

**Rule 1: Endpoint auth roles must be defined**
```
For each endpoint with auth.roles:
  For each role:
    ✓ Role exists in auth schema

Example Error:
  {
    "type": "consistency",
    "layer": "cross_layer",
    "severity": "error",
    "message": "Endpoint GET /analytics requires role 'admin' but role not defined",
    "path": "api.endpoints[5].auth.roles"
  }

Auto-Repair: Add missing role to auth schema with placeholder
```

**Rule 2: Protected endpoints must not contradict role permissions**
```
Example:
  Endpoint: DELETE /users/:id
  Required Role: admin
  Admin Role Permissions: [users.delete]
  ✓ Consistent (admin has permission)

  vs.

  Endpoint: DELETE /users/:id
  Required Role: user
  User Role Permissions: [contacts.create, contacts.read_own]
  ✗ Inconsistent (user doesn't have users.delete)

Auto-Repair: Update endpoint to require 'admin' role
```

### Auth ↔ UI Consistency

**Rule 1: Page auth roles must be defined**
```
For each page with auth.roles:
  For each role:
    ✓ Role exists in auth schema

Auto-Repair: Add role to auth schema if missing
```

**Rule 2: UI conditional visibility must reference roles**
```
If UI has conditional visibility like:
  "visible_only_if": {"role": "admin"}
  
Then:
  ✓ admin role must exist
  ✓ No role typos

Auto-Repair: Correct typos or add role
```

### Feature Gating Consistency

**Rule: Feature gating rules must reference valid entities/roles**
```
Feature: "export_contacts"
  Gating: requires plan = 'premium'
  Check:
    ✓ 'plan' field exists in User/Subscription entity
    ✓ 'premium' is valid value
    ✓ Relevant API endpoint checks this rule

Example Error:
  {
    "type": "consistency",
    "layer": "cross_layer",
    "severity": "error",
    "message": "Feature 'export_contacts' gated by 'subscription.plan' but Subscription entity has no plan field",
    "path": "auth.gating.featuresByPlan"
  }

Auto-Repair: Add plan field to Subscription entity
```

---

## Step 4: Logic Validation

### Goal
Ensure system logic is sound and achievable.

### Workflow Validation

**Rule: Every workflow must be achievable with available endpoints**
```
Example Workflow: "User signs up"
  Steps:
    1. User enters email/password → POST /auth/signup (exists? ✓)
    2. System creates user → automatically done by endpoint (✓)
    3. System sends verification → business logic hook (✓)

All steps achievable? ✓
```

**Example Error:**
```
Workflow: "User upgrades to premium"
  Steps:
    1. User selects plan → UI binding (✓)
    2. User pays → POST /payment/charge (exists? ✗)
    3. Update subscription → PUT /subscription (exists? ✓)

Error:
  {
    "type": "logic",
    "layer": "business",
    "severity": "error",
    "message": "Workflow requires endpoint POST /payment/charge but it's not defined",
    "path": "workflows.premium_upgrade"
  }

Auto-Repair: Generate missing endpoint
```

### Authorization Workflow Validation

**Rule: Role-based access must be logically consistent**
```
Check for circular permissions:
  Role A can do X if Role B approves
  Role B can do Y if Role A approves
  → Circular, invalid

Check for privilege escalation:
  User can change own role to admin
  → Invalid, must prevent

Check for orphaned permissions:
  Permission 'read_reports' exists but no role has it
  → Warning (might be intentional)
```

### Payment/Subscription Logic

**Rule: Payment and subscription states must be consistent**
```
Valid state transitions:
  free → premium (payment success)
  premium → free (cancellation)
  premium → expired (date passed)

Invalid:
  premium → free (no reason)
  expired → premium (without payment)

Validation:
  For each subscription update:
    ✓ State transition is valid
    ✓ Required payment processed
    ✓ No revenue double-counting
```

---

## Step 5: Error Classification & Repair

### Error Severity Levels

```
CRITICAL (blocks execution):
  - Syntax errors (invalid JSON)
  - Missing required fields
  - Undefined role references
  - Circular dependencies

HIGH (breaks functionality):
  - Missing API endpoints
  - Inconsistent field types
  - Orphaned DB relationships

MEDIUM (degraded functionality):
  - Missing optional fields
  - Unused permissions
  - Unreachable workflows

LOW (warnings):
  - Suspicious patterns
  - Performance concerns
```

### Auto-Repair Strategies

#### Strategy 1: Add Missing Items
```
Issue: API references role 'admin' but not defined
Repair: Create admin role with default permissions

Issue: UI binds to field not in API response
Repair: Add field to API response schema
```

#### Strategy 2: Remove Orphaned Items
```
Issue: DB column never used in API
Repair: Remove from DB schema

Issue: Permission never assigned to any role
Repair: Remove from permissions list
```

#### Strategy 3: Rename/Map Items
```
Issue: DB has 'user_id', API expects 'owner_id'
Repair: Rename DB column to 'owner_id' (or vice versa)

Issue: API endpoint named differently from DB table
Repair: Create mapping or rename endpoint
```

#### Strategy 4: Update Constraints
```
Issue: Endpoint requires 'user' role but field is marked admin-only
Repair: Update endpoint to require 'admin' role

Issue: UI shows field only to premium users but no gating rule
Repair: Add gating rule to auth schema
```

#### Strategy 5: Escalate to User
```
Issue: Conflicting requirements (can't auto-repair)
  - "Users shouldn't see admin panel" but "all pages visible to all"
  - "Free plan can't export" but "export available to all"

Action:
  Report to user:
    "Conflicting: Feature gating rules conflict with page visibility.
    Option A: Hide page from free users
    Option B: Disable export for free plan
    Which would you prefer?"
```

### Repair Report Format

```json
{
  "valid": false,
  "errors": [
    {
      "type": "consistency",
      "layer": "cross_layer",
      "severity": "high",
      "message": "API endpoint returns field 'phone' not in DB",
      "path": "api.endpoints[0].responseSchema.phone",
      "repairable": true,
      "repairStrategy": "remove_field",
      "repairAction": "Remove 'phone' from API response schema"
    }
  ],
  "repairs_applied": [
    {
      "type": "add_missing",
      "description": "Added 'admin' role to auth schema",
      "affected_paths": ["auth.roles[2]"]
    },
    {
      "type": "rename_field",
      "description": "Renamed 'owner_id' to 'user_id' in API + DB",
      "affected_paths": ["api.endpoints[0]", "database.tables[0]"]
    }
  ],
  "requires_user_decision": [
    {
      "conflict": "Endpoint auth role not found",
      "message": "Role 'super_admin' required by endpoint but not defined",
      "options": [
        "Add 'super_admin' role to auth",
        "Change endpoint to require 'admin' role"
      ]
    }
  ],
  "warnings": [
    {
      "type": "unused_permission",
      "message": "Permission 'archive_user' defined but not assigned to any role",
      "suggestion": "Either assign to a role or remove"
    }
  ]
}
```

---

## Implementation Algorithm

```python
def refine_schemas(db_schema, api_schema, ui_schema, auth_schema):
    errors = []
    repairs = []
    user_decisions = []
    
    # Step 1: Syntax validation
    errors.extend(validate_syntax(all_schemas))
    
    # Step 2: Schema conformance
    errors.extend(validate_conformance(all_schemas))
    
    # Step 3: Cross-layer consistency
    errors.extend(validate_cross_layer(all_schemas))
    repairs.extend(auto_repair_cross_layer(errors))
    
    # Step 4: Logic validation
    errors.extend(validate_logic(all_schemas))
    
    # Step 5: Classification & decision points
    for error in errors:
        if error.repairable():
            repairs.append(repair(error))
        else:
            user_decisions.append({
                "conflict": error,
                "options": generate_resolution_options(error)
            })
    
    # Apply repairs
    repaired_schemas = apply_repairs(all_schemas, repairs)
    
    return ValidationResult(
        valid=(len(errors) == 0),
        errors=errors,
        repairs=repairs,
        user_decisions=user_decisions,
        repaired_schemas=repaired_schemas
    )
```

---

## Testing Strategy

1. **Unit Tests**: Each validation rule individually
2. **Integration Tests**: Multiple rules together
3. **Repair Tests**: Verify repairs don't break consistency
4. **Regression Tests**: Real-world schemas

---

## Key Principles

1. **Fail Safe**: Better to over-validate than under-validate
2. **Transparent**: Every error is explained, every repair is logged
3. **Reversible**: Repairs can be undone if user disagrees
4. **Intelligent**: Auto-repair where safe, escalate where ambiguous
5. **Thorough**: Check all layers, not just surface-level
