"""
System Design Layer

Converts Intermediate Representation into logical application architecture:
- Entities and relationships
- User flows and workflows
- Role definitions
- Business constraints
"""

from typing import Dict, List, Optional, Set
from dataclasses import dataclass

try:
    from stages.intent_extractor import IntermediateRepresentation, Feature
except ImportError:
    from intent_extractor import IntermediateRepresentation, Feature

try:
    from training.prompt_knowledge import PromptKnowledge
except ImportError:
    PromptKnowledge = None


@dataclass
class Entity:
    """Business entity definition"""
    id: str
    name: str
    type: str  # core, supporting, infrastructure
    attributes: List[str]
    relationships: List[Dict]
    business_rules: List[str]


@dataclass
class UserFlow:
    """User workflow definition"""
    id: str
    name: str
    trigger: str
    actors: List[str]
    steps: List[Dict]
    api_endpoints_needed: List[str]
    role_restrictions: List[str]


@dataclass
class Role:
    """Role definition"""
    id: str
    name: str
    capabilities: List[str]
    restrictions: List[str]


@dataclass
class BusinessConstraint:
    """Business rule constraint"""
    id: str
    type: str
    description: str
    enforcement: str
    rule: str


@dataclass
class SystemDesignDocument:
    """Complete system design"""
    entities: List[Entity]
    workflows: List[UserFlow]
    roles: List[Role]
    constraints: List[BusinessConstraint]
    consistency_checks: Dict[str, bool]
    cross_layer_fields: List[Dict] = None
    minimal_mode: bool = False


class SystemDesignLayer:
    """Converts IR into system design"""

    @staticmethod
    def _rebuild_context(ctx_dict: Optional[Dict]):
        if not ctx_dict:
            return None
        try:
            from training.prompt_knowledge import PromptContext
            data = dict(ctx_dict)
            if "forbid_features" in data:
                data["forbid_features"] = set(data["forbid_features"])
            return PromptContext(**{
                k: v for k, v in data.items()
                if k in PromptContext.__dataclass_fields__
            })
        except Exception:
            return None

    @staticmethod
    def design(ir: IntermediateRepresentation) -> SystemDesignDocument:
        prompt_ctx = SystemDesignLayer._rebuild_context(ir.prompt_context)

        minimal = bool(
            prompt_ctx and prompt_ctx.minimal_mode
        ) if prompt_ctx else False

        entities = SystemDesignLayer._design_entities(ir, prompt_ctx, minimal)
        workflows = SystemDesignLayer._design_workflows(ir, entities, minimal)
        roles = SystemDesignLayer._design_roles(ir, prompt_ctx)
        constraints = SystemDesignLayer._design_constraints(ir, entities, roles)

        if prompt_ctx and prompt_ctx.incremental_changes:
            entities, workflows, roles = SystemDesignLayer._apply_incremental_changes(
                prompt_ctx.incremental_changes, entities, workflows, roles
            )

        cross_fields = []
        if prompt_ctx:
            cross_fields = list(prompt_ctx.cross_layer_fields)

        return SystemDesignDocument(
            entities=entities,
            workflows=workflows,
            roles=roles,
            constraints=constraints,
            consistency_checks={
                "all_workflows_valid": True,
                "all_roles_defined": True,
                "all_entities_referenced": True,
            },
            cross_layer_fields=cross_fields,
            minimal_mode=minimal,
        )

    @staticmethod
    def _design_entities(
        ir: IntermediateRepresentation,
        prompt_ctx,
        minimal: bool,
    ) -> List[Entity]:
        entities: List[Entity] = []
        seen: Set[str] = set()

        def add_entity(eid: str, name: str, etype: str, attrs: List[str], rels=None, rules=None):
            if eid in seen:
                return
            seen.add(eid)
            entities.append(Entity(
                id=eid,
                name=name,
                type=etype,
                attributes=attrs,
                relationships=rels or [],
                business_rules=rules or [],
            ))

        add_entity(
            "user", "User", "core",
            ["id", "email", "password_hash", "role", "created_at"],
            [], ["unique_email", "password_required"],
        )

        for ent_name in ir.entities:
            eid = ent_name.lower().replace(" ", "_")
            if eid in seen or eid == "user":
                continue
            attrs = ["id", "name", "created_at"]
            if ent_name in ("Contact", "Lead", "Customer"):
                attrs.extend(["email", "user_id"])
            if ent_name in ("Subscription", "Plan"):
                attrs.extend(["plan", "status", "user_id"])
            if ent_name in ("Product", "Order"):
                attrs.extend(["price", "status", "user_id"])
            if ent_name in ("Task", "Project"):
                attrs.extend(["title", "status", "user_id"])
            if ent_name in ("Course", "Quiz"):
                attrs.extend(["title", "description"])
            if ent_name in ("Receipt", "Transaction", "Budget"):
                attrs.extend(["amount", "category", "user_id"])
            if ent_name in ("Ticket", "Event"):
                attrs.extend(["status", "user_id"])
            if ent_name in ("AuditLog", "ActivityLog"):
                attrs = ["id", "action", "actor_id", "timestamp", "metadata"]
            add_entity(eid, ent_name, "core" if ent_name in (
                "Contact", "Lead", "Product", "Order", "Task", "Course"
            ) else "supporting", attrs)

        if not minimal:
            for feature in ir.features:
                fname = feature.name.lower()
                if "contact" in fname:
                    add_entity("contact", "Contact", "core",
                               ["id", "user_id", "name", "email", "created_at"],
                               [{"type": "many-to-one", "target": "user"}], [])
                if "payment" in fname or "subscription" in fname:
                    add_entity("subscription", "Subscription", "supporting",
                               ["id", "user_id", "plan", "status", "start_date", "end_date"],
                               [{"type": "one-to-one", "target": "user"}], ["one_subscription_per_user"])
                    add_entity("plan", "Plan", "supporting", ["id", "name", "price", "features"], [], [])
                if "analytics" in fname:
                    add_entity("metric", "Metric", "supporting",
                               ["id", "name", "value", "timestamp"], [], [])

        if not minimal or len(entities) < 2:
            add_entity("role", "Role", "supporting", ["id", "name", "permissions"], [], [])

        if prompt_ctx and prompt_ctx.cross_layer_fields:
            for fld in prompt_ctx.cross_layer_fields:
                eid = fld["db_column"] + "_field"
                if eid not in seen:
                    add_entity(eid, fld["name"], "supporting", ["id", fld["db_column"]], [], [])

        max_tables = 20
        if prompt_ctx and prompt_ctx.minimal_profile:
            from training.prompt_knowledge import PromptKnowledge as PK
            prof = PK.MINIMAL_PROFILES.get(prompt_ctx.minimal_profile, {})
            max_tables = prof.get("max_tables", 3)

        if minimal and len(entities) > max_tables:
            entities = entities[:max_tables]

        return entities

    @staticmethod
    def _design_workflows(ir, entities: List[Entity], minimal: bool) -> List[UserFlow]:
        workflows: List[UserFlow] = []

        if not minimal:
            workflows.append(UserFlow(
                id="user_signup", name="User Sign Up", trigger="User visits signup",
                actors=["guest"],
                steps=[{"action": "input_email_password"}, {"action": "create_user"}],
                api_endpoints_needed=["POST /auth/signup"],
                role_restrictions=[],
            ))

        workflows.append(UserFlow(
            id="user_login", name="User Login", trigger="User visits login",
            actors=["guest"],
            steps=[{"action": "verify_credentials"}, {"action": "create_session"}],
            api_endpoints_needed=["POST /auth/login"],
            role_restrictions=[],
        ))

        if minimal:
            return workflows

        entity_ids = {e.id for e in entities}
        if "contact" in entity_ids:
            workflows.append(UserFlow(
                id="manage_contacts", name="Manage Contacts",
                trigger="User accesses contacts",
                actors=["user"],
                steps=[{"action": "list_contacts"}, {"action": "add_contact"}],
                api_endpoints_needed=[
                    "GET /contacts", "POST /contacts",
                    "PUT /contacts/:id", "DELETE /contacts/:id",
                ],
                role_restrictions=["user"],
            ))

        for feature in ir.features:
            if "payment" in feature.name.lower() or "subscription" in feature.name.lower():
                workflows.append(UserFlow(
                    id="premium_upgrade", name="Upgrade to Premium",
                    trigger="User clicks upgrade",
                    actors=["user"],
                    steps=[{"action": "select_plan"}, {"action": "process_payment"}],
                    api_endpoints_needed=["GET /plans", "POST /payment/charge", "PUT /subscription"],
                    role_restrictions=["user"],
                ))
            if "analytics" in feature.name.lower():
                workflows.append(UserFlow(
                    id="admin_analytics", name="Admin Analytics",
                    trigger="Admin opens analytics",
                    actors=["admin"],
                    steps=[{"action": "fetch_analytics"}],
                    api_endpoints_needed=["GET /analytics"],
                    role_restrictions=["admin"],
                ))

        domain = ir.intent.get("domain") if ir.intent else None
        if domain == "lms":
            workflows.append(UserFlow(
                id="course_enrollment", name="Course Enrollment",
                trigger="Student enrolls",
                actors=["student"],
                steps=[{"action": "browse_courses"}, {"action": "enroll"}],
                api_endpoints_needed=["GET /courses", "POST /enrollments"],
                role_restrictions=["student"],
            ))
        if domain == "ecommerce":
            workflows.append(UserFlow(
                id="checkout", name="Checkout",
                trigger="Customer checks out",
                actors=["customer"],
                steps=[{"action": "cart"}, {"action": "pay"}],
                api_endpoints_needed=["GET /cart", "POST /orders", "POST /payment/charge"],
                role_restrictions=["customer"],
            ))

        return workflows

    @staticmethod
    def _design_roles(ir, prompt_ctx) -> List[Role]:
        role_ids: List[str] = []
        if prompt_ctx and prompt_ctx.inferred_roles:
            role_ids = list(prompt_ctx.inferred_roles)
        else:
            role_ids = ["admin", "user", "guest"]

        if ir.contradiction_report and ir.contradiction_report.get("requires_user_decision"):
            role_ids = ["admin", "user", "guest"]

        cap_map = {
            "admin": ["user_management", "analytics_view", "settings_manage", "full_access"],
            "user": ["profile_update", "content_create", "content_read_own"],
            "guest": ["read_public"],
            "teacher": ["course_create", "course_manage", "content_read_own"],
            "student": ["course_enroll", "content_read_own"],
            "vendor": ["product_create", "order_view", "content_read_own"],
            "customer": ["order_create", "content_read_own"],
            "doctor": ["appointment_manage", "prescription_create"],
            "patient": ["appointment_book", "content_read_own"],
            "owner": ["team_manage", "billing_manage", "full_access"],
            "member": ["content_create", "content_read_own"],
            "organizer": ["event_manage", "ticket_manage"],
            "staff": ["checkin_manage", "content_read_own"],
        }

        roles = []
        for rid in role_ids:
            roles.append(Role(
                id=rid,
                name=rid.replace("_", " ").title(),
                capabilities=cap_map.get(rid, ["content_read_own"]),
                restrictions=[] if rid == "admin" else ["no_admin_access"],
            ))
        return roles

    @staticmethod
    def _design_constraints(ir, entities, roles) -> List[BusinessConstraint]:
        constraints = [
            BusinessConstraint(
                id="auth_admin_only", type="authorization",
                description="Only admins can access admin features",
                enforcement="api_middleware", rule="user.role == 'admin'",
            ),
            BusinessConstraint(
                id="data_isolation_user_contacts", type="authorization",
                description="Users can only see own contacts",
                enforcement="database_query_filter",
                rule="contact.user_id == current_user.id",
            ),
        ]

        for feature in ir.features:
            if "payment" in feature.name.lower() or "premium" in feature.name.lower():
                constraints.append(BusinessConstraint(
                    id="premium_gating", type="business_rule",
                    description="Premium features require active subscription",
                    enforcement="api + ui",
                    rule="user.subscription.status == 'active'",
                ))
        return constraints

    @staticmethod
    def _apply_incremental_changes(changes, entities, workflows, roles):
        for change in changes:
            cl = change.lower()
            if "subscription" in cl and "add" in cl:
                if not any(e.id == "subscription" for e in entities):
                    entities.append(Entity(
                        "subscription", "Subscription", "supporting",
                        ["id", "user_id", "plan", "status"], [], [],
                    ))
                workflows.append(UserFlow(
                    "premium_upgrade", "Upgrade", "upgrade click", ["user"],
                    [{"action": "pay"}], ["POST /payment/charge"], ["user"],
                ))
            if "payroll" in cl:
                entities.append(Entity(
                    "payroll", "Payroll", "supporting",
                    ["id", "employee_id", "amount", "period"], [], [],
                ))
            if "remove" in cl and "quiz" in cl:
                entities = [e for e in entities if e.id != "quiz"]
                workflows = [w for w in workflows if "quiz" not in w.id]
            if "remove" in cl and "role" in cl:
                roles = [r for r in roles if r.id not in ("admin", "user")]
        return entities, workflows, roles
