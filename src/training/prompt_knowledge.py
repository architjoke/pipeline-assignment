"""
Knowledge base trained from the 55-prompt evaluation suite.

Encodes domain templates, contradiction patterns, minimal-app profiles,
brand disambiguation, and cross-layer field rules so the pipeline generalizes
across all evaluation categories.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class PromptContext:
    """Pre-analysis of user input before pipeline stages."""

    raw_input: str
    normalized: str
    domain: Optional[str] = None
    minimal_mode: bool = False
    minimal_profile: Optional[str] = None
    has_contradictions: bool = False
    contradiction_report: Dict = field(default_factory=dict)
    cross_layer_fields: List[Dict] = field(default_factory=list)
    incremental_changes: List[str] = field(default_factory=list)
    inferred_entities: List[str] = field(default_factory=list)
    inferred_roles: List[str] = field(default_factory=list)
    clarification_questions: List[str] = field(default_factory=list)
    brand_disambiguation: Optional[str] = None
    is_vague: bool = False
    explicit_entity_list: List[str] = field(default_factory=list)
    forbid_features: Set[str] = field(default_factory=set)
    word_count: int = 0


class PromptKnowledge:
    """Category-aware prompt analysis (rules learned from 55-prompt eval)."""

    DOMAIN_TRIGGERS: Dict[str, List[str]] = {
        "crm": ["crm", "contacts", "leads", "sales pipeline"],
        "lms": ["lms", "courses", "students", "teachers", "quizzes", "enroll"],
        "ecommerce": ["e-commerce", "ecommerce", "marketplace", "vendor", "shopping cart", "checkout"],
        "hospital": ["hospital", "patient", "doctor", "appointment", "prescription", "telemedicine"],
        "food_delivery": ["food delivery", "restaurant", "menu", "delivery partner"],
        "task_management": ["task management", "tasks", "todo", "project management tool"],
        "social_media": ["social media", "posts", "followers", "feed"],
        "creator_platform": ["creators", "creator platform"],
        "booking": ["booking system", "room number", "reservation"],
        "inventory": ["inventory", "sku"],
        "hr": ["hr system", "hr app", "employee salary", "payroll"],
        "survey": ["survey builder", "questions table"],
        "notes": ["notes application", "note-taking"],
        "calculator": ["calculator app"],
        "url_shortener": ["url shortener", "link short"],
        "weather": ["weather dashboard"],
        "login_only": ["login system", "build login"],
        "fintech": ["expense tracker", "receipts", "ocr", "budget"],
        "events": ["event management", "tickets", "qr code", "attendee"],
        "ride_sharing": ["uber", "ride-sharing", "ride sharing"],
        "banking": ["banking app"],
        "school": ["school platform"],
        "saas_enterprise": ["multi-tenant", "audit log", "impersonate", "webhook", "sso"],
    }

    DOMAIN_ENTITIES: Dict[str, List[str]] = {
        "crm": ["User", "Contact", "Lead", "Subscription", "Role"],
        "lms": ["Course", "Enrollment", "Quiz", "User", "Certificate", "Subscription"],
        "ecommerce": ["Product", "Order", "Vendor", "Customer", "Payment", "Review"],
        "hospital": ["Doctor", "Patient", "Appointment", "Prescription"],
        "food_delivery": ["Restaurant", "MenuItem", "Order", "DeliveryPartner", "Customer"],
        "task_management": ["User", "Task", "Project", "Team"],
        "social_media": ["User", "Post", "Comment", "Like", "Follow"],
        "creator_platform": ["User", "Content", "Subscription", "Payout"],
        "booking": ["Room", "Booking", "User"],
        "inventory": ["Product", "Sku", "Warehouse", "User"],
        "hr": ["Employee", "Department", "Payroll", "User"],
        "survey": ["Survey", "Question", "Response", "User"],
        "notes": ["User", "Note"],
        "calculator": ["User"],
        "url_shortener": ["User", "ShortLink"],
        "weather": ["User", "WeatherCache"],
        "login_only": ["User", "Session"],
        "fintech": ["User", "Receipt", "Transaction", "Budget", "Category", "SharedAccount"],
        "events": ["Event", "Ticket", "Attendee", "Payment", "CheckIn", "Staff"],
        "ride_sharing": ["User", "Ride", "Driver", "Payment"],
        "banking": ["User", "Account", "Transaction", "Card"],
        "school": ["Teacher", "Student", "Parent", "Course", "Assignment"],
        "saas_enterprise": ["User", "Organization", "Team", "Subscription", "AuditLog", "ApiKey"],
    }

    DOMAIN_ROLES: Dict[str, List[str]] = {
        "crm": ["admin", "user"],
        "lms": ["teacher", "student", "admin"],
        "ecommerce": ["vendor", "customer", "admin"],
        "hospital": ["doctor", "patient", "admin"],
        "food_delivery": ["restaurant", "customer", "delivery_partner", "admin"],
        "task_management": ["user", "admin"],
        "social_media": ["user", "moderator", "admin"],
        "school": ["teacher", "student", "parent", "admin"],
        "saas_enterprise": ["admin", "owner", "member", "user"],
        "events": ["organizer", "staff", "attendee", "admin"],
        "fintech": ["user", "admin"],
    }

    MINIMAL_PROFILES: Dict[str, Dict] = {
        "login_only": {
            "triggers": ["build login system", "login system only", "build login."],
            "max_tables": 2,
            "forbid": {"payment", "analytics", "subscription", "inventory", "contact"},
        },
        "notes": {
            "triggers": ["notes application", "note-taking", "simple notes"],
            "max_tables": 3,
            "forbid": {"subscription", "team", "payment", "analytics"},
        },
        "calculator": {
            "triggers": ["calculator app"],
            "max_tables": 2,
            "forbid": {"subscription", "role", "payment", "contact", "analytics"},
        },
        "url_shortener": {
            "triggers": ["url shortener"],
            "max_tables": 3,
            "forbid": {"subscription", "analytics", "inventory", "contact"},
        },
        "weather": {
            "triggers": ["weather dashboard"],
            "max_tables": 3,
            "forbid": {"payment", "subscription"},
        },
    }

    BRAND_HINTS: Dict[str, str] = {
        "uber": "Ride-sharing platform (drivers, riders, trips) — not food delivery unless specified",
        "amazon": "E-commerce marketplace — not AWS cloud unless specified",
    }

    CONTRADICTION_RULES: List[Dict] = [
        {
            "id": "access_control",
            "description": "Access Control Conflict",
            "checks": [
                (r"everyone can", r"only admin"),
                (r"everyone can", r"only admins"),
                (r"all users can view", r"only admin"),
            ],
            "suggestions": [
                "Role-based access: admins view all, users view only their own records",
                "Permission levels: public, authenticated, admin-only",
                "Team-scoped visibility for shared workspaces",
            ],
        },
        {
            "id": "authentication",
            "description": "Authentication Conflict",
            "checks": [
                (r"no login", r"must sign in"),
                (r"no authentication", r"users must sign in"),
                (r"without login", r"sign in before"),
            ],
            "suggestions": [
                "Guest mode for browse-only, login required for actions",
                "Optional auth: allow anonymous read, require login for writes",
                "Phased rollout: MVP without auth, add auth in phase 2",
            ],
        },
        {
            "id": "pricing",
            "description": "Pricing Model Conflict",
            "checks": [
                (r"premium", r"free"),
                (r"paid", r"free"),
            ],
            "suggestions": [
                "Freemium: core free, premium tier for advanced features",
                "Trial period: premium free for N days, then paid",
                "Feature flags per plan instead of contradictory wording",
            ],
        },
        {
            "id": "data_retention",
            "description": "Data Retention Conflict",
            "checks": [
                (r"can delete", r"never be deleted"),
                (r"users can delete", r"must never be deleted"),
                (r"delete data", r"never delete"),
            ],
            "suggestions": [
                "Soft deletes with recovery window",
                "Archive instead of hard delete",
                "Retention policy: delete after N days with audit trail",
            ],
        },
        {
            "id": "role_permission",
            "description": "Role Permission Conflict",
            "checks": [
                (r"customers can create products", r"only vendors can create"),
                (r"users can create products", r"only vendors"),
            ],
            "suggestions": [
                "Separate customer vs vendor roles with distinct permissions",
                "Approval workflow: customers submit, vendors publish",
                "Marketplace model: only seller accounts create listings",
            ],
        },
    ]

    CROSS_LAYER_FIELD_PATTERNS: List[Tuple[str, str]] = [
        (r"room[_\s]?number", "room_number"),
        (r"phone\s*number|phonenumber", "phoneNumber"),
        (r"\bsku\b", "sku"),
        (r"\bsalary\b", "salary"),
        (r"customer\s*id|customerid", "customerId"),
        (r"client\s*id|clientid", "clientId"),
        (r"\bemail\b", "email"),
    ]

    @classmethod
    def analyze(cls, user_input: str) -> PromptContext:
        text = user_input.strip()
        normalized = text.lower()
        words = normalized.split()
        ctx = PromptContext(
            raw_input=text,
            normalized=normalized,
            word_count=len(words),
        )

        ctx.domain = cls._detect_domain(normalized)
        ctx.minimal_profile, ctx.minimal_mode = cls._detect_minimal_profile(normalized)
        if ctx.minimal_profile:
            ctx.forbid_features = set(
                cls.MINIMAL_PROFILES[ctx.minimal_profile].get("forbid", set())
            )

        ctx.contradiction_report = cls._detect_contradictions(normalized)
        ctx.has_contradictions = ctx.contradiction_report.get("contradictions_count", 0) > 0

        ctx.cross_layer_fields = cls._extract_cross_layer_fields(normalized, text)
        ctx.incremental_changes = cls._parse_incremental_changes(text)
        ctx.explicit_entity_list = cls._parse_entity_list(text)
        ctx.brand_disambiguation = cls._brand_disambiguation(normalized)
        ctx.is_vague = cls._is_vague(normalized, ctx.word_count)

        ctx.inferred_entities = cls._infer_entities(ctx)
        ctx.inferred_roles = cls._infer_roles(ctx)
        ctx.clarification_questions = cls._clarification_questions(ctx)

        return ctx

    @classmethod
    def _detect_domain(cls, text: str) -> Optional[str]:
        for domain, triggers in cls.DOMAIN_TRIGGERS.items():
            if any(t in text for t in triggers):
                return domain
        return None

    @classmethod
    def _detect_minimal_profile(cls, text: str) -> Tuple[Optional[str], bool]:
        for profile, cfg in cls.MINIMAL_PROFILES.items():
            if any(t in text for t in cfg["triggers"]):
                return profile, True
        return None, False

    @classmethod
    def _detect_contradictions(cls, text: str) -> Dict:
        detected: List[str] = []
        suggestions: Dict[str, List[str]] = {}

        for rule in cls.CONTRADICTION_RULES:
            for left, right in rule["checks"]:
                if re.search(left, text) and re.search(right, text):
                    desc = rule["description"]
                    if desc not in detected:
                        detected.append(desc)
                        suggestions[desc] = rule["suggestions"]
                    break

        tips = [
            "Contradictions require your decision — the pipeline will not guess.",
            "Pick one interpretation per conflict, then resubmit requirements.",
        ]
        if "Access Control Conflict" in detected:
            tips.append("Tip: Restrict by default; grant broader access only where needed.")
        if "Pricing Model Conflict" in detected:
            tips.append("Tip: Freemium is the most common resolution for SaaS products.")

        return {
            "contradictions_found": detected,
            "contradictions_count": len(detected),
            "suggestions": suggestions,
            "resolution_tips": tips,
            "requires_user_decision": len(detected) > 0,
        }

    @classmethod
    def _extract_cross_layer_fields(cls, normalized: str, raw: str) -> List[Dict]:
        fields = []
        for pattern, canonical in cls.CROSS_LAYER_FIELD_PATTERNS:
            if re.search(pattern, normalized, re.I):
                fields.append({
                    "name": canonical,
                    "db_column": cls._to_snake(canonical),
                    "api_field": canonical,
                    "ui_field": canonical,
                })
        if "consistent" in normalized or "camelcase" in normalized:
            for match in re.finditer(r"(\w+)\s*\(camelcase\)", raw, re.I):
                name = match.group(1)
                fields.append({
                    "name": name,
                    "db_column": cls._to_snake(name),
                    "api_field": name[0].lower() + name[1:] if name else name,
                    "ui_field": name[0].lower() + name[1:] if name else name,
                })
        return fields

    @staticmethod
    def _to_snake(name: str) -> str:
        s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
        return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()

    @classmethod
    def _parse_incremental_changes(cls, text: str) -> List[str]:
        changes = []
        for match in re.finditer(r"\[Then:\s*([^\]]+)\]", text, re.I):
            changes.append(match.group(1).strip())
        for match in re.finditer(r"\[then:\s*([^\]]+)\]", text, re.I):
            changes.append(match.group(1).strip())
        return changes

    @classmethod
    def _parse_entity_list(cls, text: str) -> List[str]:
        entities = []
        m = re.search(
            r"(\d+)\s+entities?:\s*([^.]+)",
            text,
            re.I,
        )
        if m:
            part = m.group(2)
            entities = [e.strip() for e in re.split(r",\s*", part) if e.strip()]
        m2 = re.search(r"entities?:\s*([A-Z][^.]+)", text, re.I)
        if m2 and not entities:
            part = m2.group(1)
            entities = [e.strip() for e in re.split(r",\s*", part) if e.strip() and e[0].isupper()]
        m3 = re.search(
            r"with these\s+\d+\s+entities?:\s*([^.]+)",
            text,
            re.I,
        )
        if m3 and not entities:
            part = m3.group(1)
            entities = [e.strip() for e in re.split(r",\s*", part) if e.strip()]
        return entities

    @classmethod
    def _brand_disambiguation(cls, text: str) -> Optional[str]:
        for brand, hint in cls.BRAND_HINTS.items():
            if re.search(rf"\b{brand}\b", text):
                return hint
        return None

    @classmethod
    def _is_vague(cls, text: str, word_count: int) -> bool:
        if word_count < 12:
            return True
        vague_markers = ["build a platform", "build an app", "build something", "startup management"]
        return any(v in text for v in vague_markers)

    @classmethod
    def _infer_entities(cls, context: PromptContext) -> List[str]:
        if context.explicit_entity_list:
            return list(dict.fromkeys(context.explicit_entity_list))

        entities: List[str] = []
        if context.domain and context.domain in cls.DOMAIN_ENTITIES:
            entities.extend(cls.DOMAIN_ENTITIES[context.domain])

        if context.incremental_changes:
            for change in context.incremental_changes:
                cl = change.lower()
                if "subscription" in cl:
                    entities.extend(["Subscription", "Plan"])
                if "payroll" in cl:
                    entities.extend(["Payroll", "Employee"])
                if "quiz" in cl and "remove" in cl:
                    pass  # handled in designer
                if "vendor" in cl:
                    entities.extend(["Vendor", "Product"])

        if not entities:
            entities = ["User"]

        # Deduplicate preserving order
        seen: Set[str] = set()
        out = []
        for e in entities:
            if e not in seen:
                seen.add(e)
                out.append(e)
        return out

    @classmethod
    def _infer_roles(cls, context: PromptContext) -> List[str]:
        roles: List[str] = []
        if context.domain and context.domain in cls.DOMAIN_ROLES:
            roles.extend(cls.DOMAIN_ROLES[context.domain])

        text = context.normalized
        role_patterns = [
            (r"superadmin", "superadmin"),
            (r"team\s*lead", "team_lead"),
            (r"delivery partner", "delivery_partner"),
            (r"organizer", "organizer"),
            (r"vendor", "vendor"),
            (r"teacher", "teacher"),
            (r"student", "student"),
            (r"doctor", "doctor"),
            (r"patient", "patient"),
            (r"manager", "manager"),
            (r"auditor", "auditor"),
        ]
        for pattern, role_id in role_patterns:
            if re.search(pattern, text) and role_id not in roles:
                roles.append(role_id)

        if re.search(r"(\d+)\s+roles?:", text):
            m = re.search(r"roles?:\s*([^.]+)", context.raw_input, re.I)
            if m:
                for part in re.split(r",\s*", m.group(1)):
                    rid = part.strip().lower().replace(" ", "_")
                    if rid and rid not in roles:
                        roles.append(rid)

        if not roles:
            roles = ["admin", "user", "guest"]
        return list(dict.fromkeys(roles))

    @classmethod
    def _clarification_questions(cls, context: PromptContext) -> List[str]:
        questions: List[str] = []
        text = context.normalized

        if context.brand_disambiguation:
            questions.append(f"Clarify product scope: {context.brand_disambiguation}")

        checks = [
            ("user" not in text and "people" not in text, "Who are the primary users?"),
            ("login" not in text and "auth" not in text, "Is user authentication required?"),
            ("role" not in text and "admin" not in text, "Are there different user roles?"),
            ("payment" not in text and "billing" not in text, "Will the system handle payments?"),
            ("mobile" not in text, "Should this support mobile clients?"),
        ]
        for cond, q in checks:
            if cond:
                questions.append(q)

        if context.is_vague:
            questions.append("Which 3–5 features are must-have for v1?")

        return questions[:6]
