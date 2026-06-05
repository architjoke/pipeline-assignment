# Intent Extraction Stage Design

## Objective
Parse unstructured user input into a structured intermediate representation that captures:
- Core features
- Implicit assumptions
- Identified ambiguities
- Confidence scores

## Algorithm Flow

```
Raw Input
   ↓
[1] Tokenization & NLP Analysis
   ↓
[2] Feature Classification
   ↓
[3] Assumption Extraction
   ↓
[4] Ambiguity Detection
   ↓
[5] Confidence Scoring
   ↓
Intermediate Representation (IR)
```

---

## Step 1: Tokenization & NLP Analysis

### Goal
Extract meaningful tokens from raw text.

### Technique
1. Lowercase and clean input
2. Split into sentences
3. Extract noun phrases (entities/features)
4. Extract verb phrases (actions/capabilities)
5. Identify keywords from predefined vocabulary

### Predefined Vocabulary (Extensible)

**Entity Keywords:**
- Users, Contacts, Products, Orders, Teams, Organizations
- Customers, Accounts, Documents, Transactions, Reviews

**Feature Keywords:**
- Authentication: login, signup, password, MFA, OAuth, JWT
- UI: dashboard, form, table, list, modal, navigation
- Data: CRUD, database, storage, sync
- Workflow: automation, approval, notification, email, SMS
- Advanced: payments, subscriptions, premium, analytics, reporting
- Access Control: roles, permissions, admin, public, private

**Action Keywords:**
- View: see, show, display, view, read
- Create: add, create, new, build, generate
- Update: edit, modify, change, update
- Delete: remove, delete, archive, soft-delete
- Access: access, view, see, read

### Output
```json
{
  "raw_tokens": ["feature1", "feature2", ...],
  "entities": ["User", "Contact", ...],
  "actions": ["create", "read", "update", ...],
  "keywords": ["login", "dashboard", "premium", ...]
}
```

---

## Step 2: Feature Classification

### Goal
Categorize extracted features into logical groups.

### Feature Categories

| Category | Examples | Typical Questions |
|----------|----------|-------------------|
| **Core Data** | entities, CRUD operations | What entities need tracking? |
| **Authentication** | login, signup, roles, permissions | How do users authenticate? |
| **UI/UX** | pages, forms, dashboards, tables | What interfaces are needed? |
| **Workflow** | automation, approval flows | What processes need automation? |
| **Advanced Features** | payments, analytics, reports | What specialized features? |
| **Integrations** | APIs, webhooks, external services | What external systems? |
| **Non-Functional** | performance, security, scalability | What -ility requirements? |

### Classification Algorithm

For each extracted feature:
1. Look up in predefined keyword map
2. Assign primary category
3. Assign secondary categories (if applicable)
4. If no match → Categorize as "custom" or "unknown"

### Output
```json
{
  "features": [
    {
      "name": "login",
      "category": "authentication",
      "subcategory": "session_management",
      "relatedFeatures": ["signup", "password_reset"]
    },
    {
      "name": "dashboard",
      "category": "ui",
      "subcategory": "analytics_view",
      "relatedFeatures": ["analytics", "reporting"]
    }
  ]
}
```

---

## Step 3: Assumption Extraction

### Goal
Identify and document implicit assumptions from the input.

### Assumption Categories

| Category | Example | How to Extract |
|----------|---------|-----------------|
| **Technical Stack** | "build a web app" → Node.js/React assumed | Look for platform mentions |
| **Scale** | "premium plan" → Multi-tenant assumed | Look for subscription/licensing mentions |
| **User Types** | "admin can see analytics" → Admin role exists | Look for role mentions |
| **Business Rules** | "premium features need payments" → Payment system required | Look for feature gating mentions |
| **Data Model** | "contacts" → User-owns-Contact relationship | Infer from domain model |

### Extraction Strategy

```
Feature: "premium plan"
  ↓ Triggers assumptions:
  1. Multi-tier subscription model exists
  2. Payment processing system required
  3. Subscription state tracked per user
  4. Features gated by subscription level
  5. Billing/invoice generation needed
```

### Confidence Scoring

For each assumption:
- **High (0.8-1.0)**: Explicit in input or very common pattern
- **Medium (0.5-0.8)**: Implied by context
- **Low (0.2-0.5)**: Inferred from domain knowledge
- **Uncertain (<0.2)**: Ambiguous, needs clarification

### Output
```json
{
  "assumptions": [
    {
      "category": "technical_stack",
      "assumption": "Node.js backend with React frontend",
      "evidence": ["web app", "dashboard"],
      "confidence": 0.6,
      "alternative": ["Other stacks possible"]
    },
    {
      "category": "business_model",
      "assumption": "Multi-tenant SaaS with free + premium tiers",
      "evidence": ["premium plan", "role-based access"],
      "confidence": 0.8,
      "alternative": []
    }
  ]
}
```

---

## Step 4: Ambiguity Detection

### Goal
Identify unclear or conflicting parts of the input.

### Ambiguity Types

| Type | Example | Impact |
|------|---------|--------|
| **Vague Entity** | "contacts" - unclear if Contact entity or just data | DB schema design |
| **Missing Detail** | "payment" - no mention of payment gateway | API/integration design |
| **Conflicting Requirement** | "simple UI" but "complex analytics" | Scope/priority conflict |
| **Unclear Relationship** | "Users and Teams" - many-to-many or one-to-many? | DB schema design |
| **Implicit Workflow** | "admin can see analytics" - how are admins defined? | Auth/role design |

### Detection Strategy

1. **Patterns suggesting ambiguity:**
   - Vague adjectives ("simple", "powerful", "nice")
   - Missing specificity ("support payments" - which gateway?)
   - Conflicting requirements ("lightweight but feature-rich")
   - Implicit role definitions

2. **Resolution paths:**
   - Ask for clarification
   - Make reasonable assumption + document
   - Provide multiple interpretations

### Output
```json
{
  "ambiguities": [
    {
      "area": "Payment Integration",
      "description": "No specific payment gateway mentioned",
      "options": [
        "Stripe",
        "PayPal",
        "Generic payment processor"
      ],
      "recommendation": "Stripe (most common)"
    },
    {
      "area": "User-Team Relationship",
      "description": "Unclear if users belong to one or multiple teams",
      "options": [
        "One-to-many (user → team)",
        "Many-to-many (user ↔ team)",
        "Hierarchical (teams contain teams)"
      ],
      "recommendation": "Many-to-many (most flexible)"
    }
  ]
}
```

---

## Step 5: Confidence Scoring

### Goal
Assign confidence scores to guide downstream decision-making.

### Scoring Criteria

For each major component (entity, feature, flow):

| Factor | Weight | Calculation |
|--------|--------|-------------|
| **Explicit Mention** | 40% | Is it directly mentioned? (1.0) or inferred? (0.5) |
| **Domain Commonality** | 30% | How common in similar apps? |
| **Evidence Quality** | 20% | How much supporting evidence? |
| **Assumption Confidence** | 10% | Are underlying assumptions solid? |

### Scoring Example

```
Feature: "Admin Dashboard with Analytics"

Explicit Mention: "admin can see analytics" → 1.0 × 40% = 0.40
Domain Commonality: Dashboard + Analytics common in CRM → 0.9 × 30% = 0.27
Evidence Quality: Two explicit mentions → 0.8 × 20% = 0.16
Assumption Confidence: Assumes admin role exists → 0.8 × 10% = 0.08

Total: 0.40 + 0.27 + 0.16 + 0.08 = 0.91 (High Confidence)
```

### Output
```json
{
  "features": [
    {
      "name": "admin_dashboard",
      "confidence": 0.91
    },
    {
      "name": "payment_integration",
      "confidence": 0.65
    }
  ]
}
```

---

## Output Format: Intermediate Representation (IR)

```json
{
  "intent": {
    "summary": "Build a CRM system with multi-user support, role-based access control, and premium subscription features.",
    "features": [
      {"name": "login", "confidence": 0.95},
      {"name": "contacts_management", "confidence": 0.9},
      {"name": "dashboard", "confidence": 0.85},
      {"name": "role_based_access", "confidence": 0.92},
      {"name": "premium_plan", "confidence": 0.88},
      {"name": "payments", "confidence": 0.8},
      {"name": "admin_analytics", "confidence": 0.85}
    ],
    "audiences": ["users", "admins"],
    "complexity": "medium"
  },
  "entities": [
    "User",
    "Contact",
    "Organization",
    "Subscription",
    "Payment"
  ],
  "assumptions": [
    {
      "key": "multi_tenant",
      "assumption": "Each user has separate contact list",
      "confidence": 0.85
    },
    {
      "key": "payment_processor",
      "assumption": "Using Stripe or similar",
      "confidence": 0.6,
      "alternatives": ["PayPal", "Generic processor"]
    },
    {
      "key": "auth_system",
      "assumption": "Email/password with JWT tokens",
      "confidence": 0.7
    }
  ],
  "ambiguities": [
    {
      "area": "Contact Ownership",
      "description": "Can users share contacts or do they have separate lists?",
      "options": ["separate_lists", "shared_with_team", "both"],
      "recommendation": "separate_lists"
    },
    {
      "area": "Analytics Scope",
      "description": "Do admins see all user data or just aggregate stats?",
      "options": ["aggregate_only", "individual_user_data", "both"],
      "recommendation": "both"
    }
  ],
  "clarificationNeeded": false,
  "confidence_overall": 0.85
}
```

---

## Implementation Notes

1. **Tokenization**: Use NLTK or spaCy for NLP
2. **Keyword Matching**: Build extensible, domain-specific keyword database
3. **Classification**: Implement rule-based classifier with fallback to ML if needed
4. **Assumption Extraction**: Pattern-based system + domain heuristics
5. **Scoring**: Weighted formula, calibrated on real examples

## Error Handling

- **Too vague input**: Flag ambiguities, ask for clarification
- **No recognized features**: Accept as custom, ask for domain
- **Conflicting features**: Document and ask for priority
- **Missing core info**: Make documented assumptions

## Testing

- Test on 5+ real product prompts
- Verify tokenization accuracy (>90%)
- Verify assumption extraction (>80% user agreement)
- Check confidence score calibration
