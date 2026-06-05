"""
Intent Extraction Stage

Converts raw user input into a structured intermediate representation with:
- Parsed features
- Identified entities
- Extracted assumptions
- Detected ambiguities
- Improved confidence scores (separates complexity from vagueness)
"""

import re
from typing import Dict, List, Tuple, Set, Optional
from dataclasses import dataclass, asdict, field
import sys
import os

# Import improved confidence calculator
try:
    from engines.confidence_improvement import (
        ImprovedConfidenceCalculator, ContradictionResolver, VaguePromptEnhancer
    )
except ImportError:
    try:
        from ..engines.confidence_improvement import (
            ImprovedConfidenceCalculator, ContradictionResolver, VaguePromptEnhancer
        )
    except ImportError:
        ImprovedConfidenceCalculator = None
        ContradictionResolver = None
        VaguePromptEnhancer = None

try:
    from training.prompt_knowledge import PromptKnowledge, PromptContext
except ImportError:
    try:
        from ..training.prompt_knowledge import PromptKnowledge, PromptContext
    except ImportError:
        PromptKnowledge = None
        PromptContext = None


# Predefined vocabularies
ENTITY_KEYWORDS = {
    "user", "users", "account", "accounts", "profile", "profiles",
    "contact", "contacts", "lead", "leads", "customer", "customers",
    "product", "products", "item", "items",
    "order", "orders", "transaction", "transactions",
    "team", "teams", "organization", "organisations", "org",
    "project", "projects", "task", "tasks",
    "invoice", "invoices", "payment", "payments",
    "subscription", "subscriptions", "plan", "plans",
    "analytics", "reports", "report",
    "document", "documents", "file", "files",
    "category", "categories", "tag", "tags",
    "review", "reviews", "comment", "comments"
}

AUTH_KEYWORDS = {
    "login", "signin", "sign-in", "signup", "sign-up", "register",
    "password", "authentication", "auth", "jwt", "oauth", "mfa",
    "two-factor", "2fa", "session", "token", "credentials",
    "role", "roles", "permission", "permissions", "access",
    "admin", "administrator", "moderator", "user", "guest",
    "authorization", "rbac", "privilege"
}

UI_KEYWORDS = {
    "dashboard", "page", "pages", "form", "forms", "table", "tables",
    "list", "lists", "modal", "modals", "dialog", "dialogs",
    "button", "buttons", "menu", "menus", "navigation", "nav",
    "chart", "charts", "graph", "graphs", "widget", "widgets",
    "input", "inputs", "field", "fields", "label", "labels",
    "view", "views", "panel", "panels", "sidebar", "sideBar",
    "component", "components", "interface", "ui", "ux",
    "layout", "layouts", "template", "templates", "theme", "themes"
}

WORKFLOW_KEYWORDS = {
    "automation", "automate", "automated",
    "workflow", "workflows", "flow", "flows",
    "approval", "approvals", "approve",
    "notification", "notifications", "notify",
    "email", "emails", "send", "sms", "webhook",
    "trigger", "triggers", "schedule", "scheduled",
    "event", "events", "action", "actions",
    "integration", "integrations", "integrate",
    "sync", "synchronization", "export", "import"
}

ADVANCED_KEYWORDS = {
    "payment", "payments", "stripe", "paypal",
    "subscription", "subscriptions", "premium", "tier", "tiers",
    "billing", "invoice", "invoices",
    "analytics", "reporting", "report", "metrics", "chart", "dashboard",
    "export", "import", "bulk", "batch",
    "search", "filter", "sort", "pagination",
    "api", "rest", "graphql", "webhook",
    "database", "cache", "redis", "elastic",
    "security", "encryption", "ssl", "https",
    "audit", "log", "logs", "logging",
    "iot", "realtime", "real-time", "websocket"
}

NFR_KEYWORDS = {
    "performance", "fast", "speed", "scalable", "scalability",
    "reliable", "reliability", "availability",
    "secure", "security", "encrypted", "encryption",
    "user-friendly", "simple", "easy", "intuitive",
    "mobile", "responsive", "cross-platform",
    "high-availability", "ha", "redundant", "load-balancing"
}


@dataclass
class Feature:
    """Represents an extracted feature"""
    name: str
    category: str
    confidence: float
    keywords_found: List[str]


@dataclass
class Assumption:
    """Represents an assumption made during extraction"""
    key: str
    assumption: str
    confidence: float
    evidence: List[str]
    alternatives: List[str] = None


@dataclass
class Ambiguity:
    """Represents an identified ambiguity"""
    area: str
    description: str
    options: List[str]
    recommendation: str = None


@dataclass
class IntermediateRepresentation:
    """Structured representation of user intent"""
    intent: Dict
    entities: List[str]
    features: List[Feature]
    assumptions: List[Assumption]
    ambiguities: List[Ambiguity]
    clarification_needed: bool
    confidence_overall: float
    prompt_context: Dict = field(default=None)
    contradiction_report: Dict = field(default=None)
    clarification_questions: List[str] = field(default_factory=list)


class IntentExtractor:
    """Extracts structured intent from raw user input"""

    def __init__(self):
        self.text = ""
        self.tokens = []
        self.mentioned_keywords = {}

    def extract(self, user_input: str) -> IntermediateRepresentation:
        """Main extraction pipeline"""
        self.text = user_input.lower()
        self.tokens = self._tokenize(self.text)

        prompt_ctx = None
        if PromptKnowledge is not None:
            prompt_ctx = PromptKnowledge.analyze(user_input)
            if prompt_ctx.minimal_mode:
                self._minimal_mode = True
                self._forbid_features = prompt_ctx.forbid_features
            else:
                self._minimal_mode = False
                self._forbid_features = set()
        else:
            self._minimal_mode = False
            self._forbid_features = set()

        features = self._extract_features()
        if prompt_ctx and prompt_ctx.minimal_mode:
            features = self._filter_minimal_features(features)

        entities = self._extract_entities(features)
        if prompt_ctx and prompt_ctx.inferred_entities:
            for ent in prompt_ctx.inferred_entities:
                if ent not in entities:
                    entities.append(ent)

        assumptions = self._extract_assumptions(features, prompt_ctx)
        ambiguities = self._detect_ambiguities(features, assumptions, prompt_ctx)

        if prompt_ctx and prompt_ctx.has_contradictions:
            for desc in prompt_ctx.contradiction_report.get("contradictions_found", []):
                opts = prompt_ctx.contradiction_report.get("suggestions", {}).get(desc, [])
                ambiguities.append(Ambiguity(
                    area=desc,
                    description=f"Conflicting requirements: {desc}",
                    options=opts or ["Resolve manually"],
                    recommendation="Choose one interpretation and resubmit",
                ))

        confidence = self._calculate_overall_confidence(features, assumptions, ambiguities)

        clarification_questions = []
        if prompt_ctx:
            clarification_questions = list(prompt_ctx.clarification_questions)

        clarification_needed = (
            len(ambiguities) > 2
            or confidence < 0.65
            or (prompt_ctx and prompt_ctx.is_vague)
            or (prompt_ctx and prompt_ctx.has_contradictions)
        )

        intent_meta = {
            "summary": self._generate_summary(features, prompt_ctx),
            "features": [f.name for f in features],
            "audiences": self._extract_audiences(),
            "complexity": self._assess_complexity(features),
        }
        if prompt_ctx and prompt_ctx.domain:
            intent_meta["domain"] = prompt_ctx.domain
        if prompt_ctx and prompt_ctx.brand_disambiguation:
            intent_meta["brand_note"] = prompt_ctx.brand_disambiguation

        return IntermediateRepresentation(
            intent=intent_meta,
            entities=entities,
            features=features,
            assumptions=assumptions,
            ambiguities=ambiguities,
            clarification_needed=clarification_needed,
            confidence_overall=confidence,
            prompt_context=IntentExtractor._context_to_dict(prompt_ctx) if prompt_ctx else None,
            contradiction_report=prompt_ctx.contradiction_report if prompt_ctx else None,
            clarification_questions=clarification_questions,
        )

    @staticmethod
    def _context_to_dict(ctx) -> Dict:
        d = asdict(ctx)
        if "forbid_features" in d:
            d["forbid_features"] = list(d["forbid_features"])
        return d

    def _tokenize(self, text: str) -> List[str]:
        """Split into meaningful tokens"""
        # Remove special characters but keep words
        words = re.findall(r'\b\w+\b', text)
        return words

    def _extract_features(self) -> List[Feature]:
        """Extract features from text"""
        features = []
        feature_scores = {}

        # Check each keyword category
        keywords_map = {
            "authentication": AUTH_KEYWORDS,
            "ui": UI_KEYWORDS,
            "workflow": WORKFLOW_KEYWORDS,
            "advanced": ADVANCED_KEYWORDS,
            "non_functional": NFR_KEYWORDS
        }

        for category, keywords in keywords_map.items():
            found_keywords = [kw for kw in keywords if kw in self.tokens]
            
            if found_keywords:
                # Calculate confidence for this category
                base_confidence = len(found_keywords) / len(keywords)
                confidence = min(base_confidence * 1.5, 1.0)  # Cap at 1.0
                
                # Create feature for this category
                feature = Feature(
                    name=category.replace("_", " "),
                    category=category,
                    confidence=confidence,
                    keywords_found=found_keywords
                )
                features.append(feature)

        # Look for specific feature combinations
        self._detect_specific_features(features)

        return features

    def _filter_minimal_features(self, features: List[Feature]) -> List[Feature]:
        """Strip features not allowed in minimal/hallucination-trap profiles."""
        allowed = {"authentication", "ui", "non_functional"}
        filtered = [f for f in features if f.category in allowed]
        if not filtered:
            filtered = [
                Feature(
                    name="authentication",
                    category="authentication",
                    confidence=0.9,
                    keywords_found=["login"],
                )
            ]
        return filtered

    def _detect_specific_features(self, features: List[Feature]):
        """Detect higher-level features from combinations"""
        text = " ".join(self.tokens)

        if getattr(self, "_minimal_mode", False):
            return

        # Payment system
        if any(kw in self.tokens for kw in ["payment", "stripe", "paypal", "subscription"]):
            if "payment" in getattr(self, "_forbid_features", set()):
                return
            if not any(f.name == "payment system" for f in features):
                features.append(Feature(
                    name="payment system",
                    category="advanced",
                    confidence=0.85,
                    keywords_found=["payment", "subscription"]
                ))

        # Role-based access
        if any(kw in self.tokens for kw in ["role", "permission", "access", "rbac"]):
            if not any(f.name == "role-based access" for f in features):
                features.append(Feature(
                    name="role-based access",
                    category="authentication",
                    confidence=0.9,
                    keywords_found=["role", "access"]
                ))

        # Analytics
        if any(kw in self.tokens for kw in ["analytics", "reporting", "report", "dashboard", "metrics"]):
            if not any(f.name == "analytics" for f in features):
                features.append(Feature(
                    name="analytics",
                    category="advanced",
                    confidence=0.85,
                    keywords_found=["analytics", "reporting"]
                ))

    def _extract_entities(self, features: List[Feature]) -> List[str]:
        """Extract main business entities"""
        entities = set()

        # Find explicit entity mentions
        for token in self.tokens:
            if token in ENTITY_KEYWORDS:
                # Singularize
                entity = token.rstrip('s') if token.endswith('s') else token
                entities.add(entity.title())

        # Infer entities from features
        if any(f.name == "payment system" for f in features):
            entities.update(["Payment", "Invoice", "Subscription", "Plan"])
        
        if any(f.name == "role-based access" for f in features):
            entities.update(["Role", "Permission"])

        if any(f.name == "analytics" for f in features):
            entities.update(["Metric", "Report"])

        # User is always an entity
        entities.add("User")

        return list(entities)

    def _extract_assumptions(self, features: List[Feature], prompt_ctx=None) -> List[Assumption]:
        """Extract assumptions from features"""
        assumptions = []

        if prompt_ctx and prompt_ctx.is_vague:
            assumptions.append(Assumption(
                key="vague_spec",
                assumption="Requirements are underspecified; using common SaaS defaults",
                confidence=0.5,
                evidence=["short or vague prompt"],
                alternatives=["Provide detailed feature list"],
            ))

        if prompt_ctx and prompt_ctx.brand_disambiguation:
            assumptions.append(Assumption(
                key="brand_scope",
                assumption=prompt_ctx.brand_disambiguation,
                confidence=0.75,
                evidence=["brand name in prompt"],
            ))

        if prompt_ctx and prompt_ctx.domain:
            assumptions.append(Assumption(
                key="domain_template",
                assumption=f"Applying {prompt_ctx.domain} domain template from training knowledge",
                confidence=0.85,
                evidence=[f"domain={prompt_ctx.domain}"],
            ))

        # Multi-user assumption
        if len(features) > 3:
            assumptions.append(Assumption(
                key="multi_user",
                assumption="System supports multiple users with separate data",
                confidence=0.9,
                evidence=[f.name for f in features[:2]]
            ))

        # Tech stack assumption
        assumptions.append(Assumption(
            key="tech_stack",
            assumption="Modern web application (React/Node.js assumed)",
            confidence=0.6,
            evidence=["no specific tech mentioned"]
        ))

        # Authentication assumption
        if any(f.name in ["authentication", "role-based access"] for f in features):
            assumptions.append(Assumption(
                key="auth_system",
                assumption="JWT-based authentication with session management",
                confidence=0.7,
                evidence=["role-based access mentioned"]
            ))

        # Payment processor assumption
        if any(f.name == "payment system" for f in features):
            assumptions.append(Assumption(
                key="payment_processor",
                assumption="Using Stripe or similar payment gateway",
                confidence=0.6,
                evidence=["payment/subscription mentioned"],
                alternatives=["PayPal", "Square", "Custom processor"]
            ))

        return assumptions

    def _detect_ambiguities(self, features: List[Feature],
                           assumptions: List[Assumption],
                           prompt_ctx=None) -> List[Ambiguity]:
        """
        Identify ambiguities in requirements
        
        Enhanced with:
        - Contradiction detection
        - Vague language detection
        - Specific clarification suggestions
        """
        ambiguities = []

        # Check for contradictions first
        contradiction_result = None
        if ContradictionResolver is not None:
            try:
                contradiction_result = ContradictionResolver.detect_and_suggest(" ".join(self.tokens))
                if contradiction_result.get("contradictions_count", 0) > 0:
                    for contradiction_type in contradiction_result.get("contradictions_found", []):
                        suggestions = contradiction_result.get("suggestions", {}).get(contradiction_type, [])
                        ambiguities.append(Ambiguity(
                            area=contradiction_type,
                            description=f"Conflicting requirements detected: {contradiction_type}",
                            options=suggestions,
                            recommendation="Review and choose one interpretation"
                        ))
            except Exception:
                pass

        # Check for vague language patterns
        vagueness_result = None
        if VaguePromptEnhancer is not None:
            try:
                vagueness_result = VaguePromptEnhancer.analyze_vagueness(" ".join(self.tokens))
                if vagueness_result.get("is_vague"):
                    clarification_questions = VaguePromptEnhancer.generate_clarification_questions(" ".join(self.tokens))
                    if clarification_questions:
                        ambiguities.append(Ambiguity(
                            area="Requirement Clarity",
                            description="Requirements appear vague - need clarification",
                            options=clarification_questions,
                            recommendation="Answer the clarification questions above"
                        ))
            except Exception:
                pass

        # Check for vague features (original logic)
        if any(f.confidence < 0.6 for f in features):
            ambiguities.append(Ambiguity(
                area="Feature Clarity",
                description="Some feature requirements are vague or implicit",
                options=["Request clarification", "Use default interpretations"],
                recommendation="Use default interpretations"
            ))

        # Payment processor ambiguity
        if any(f.name == "payment system" for f in features):
            if "stripe" not in self.tokens and "paypal" not in self.tokens:
                ambiguities.append(Ambiguity(
                    area="Payment Integration",
                    description="No specific payment gateway mentioned",
                    options=["Stripe (recommended)", "PayPal", "Square", "Paddle"],
                    recommendation="Stripe (most common, best docs)"
                ))

        # Data model ambiguity
        if "Contact" in self.tokens or "contact" in self.text:
            ambiguities.append(Ambiguity(
                area="Data Ownership",
                description="Unclear if users have separate contact lists or shared",
                options=["User owns contacts (separate)", "Shared contacts in workspace", "Both"],
                recommendation="User owns contacts (most secure)"
            ))

        # Admin scope ambiguity
        if "admin" in self.tokens or "analytics" in self.tokens:
            ambiguities.append(Ambiguity(
                area="Admin Capabilities",
                description="Unclear what admins can see - all users or aggregate stats only",
                options=["Aggregate analytics only", "Per-user data access", "Both"],
                recommendation="Both (most powerful)"
            ))

        return ambiguities

    def _generate_summary(self, features: List[Feature], prompt_ctx=None) -> str:
        """Generate concise summary of intent"""
        if prompt_ctx and prompt_ctx.domain:
            domain_label = prompt_ctx.domain.replace("_", " ")
            if features:
                top = sorted(features, key=lambda f: f.confidence, reverse=True)[:2]
                return f"{domain_label.title()} with " + ", ".join(f.name for f in top)
            return f"{domain_label.title()} application"

        if not features:
            return "General application"

        top_features = sorted(features, key=lambda f: f.confidence, reverse=True)[:3]
        return "Application with " + ", ".join([f.name for f in top_features])

    def _extract_audiences(self) -> List[str]:
        """Identify target audiences"""
        audiences = []

        if "admin" in self.tokens:
            audiences.append("admins")
        
        if "user" in self.tokens or "users" in self.tokens:
            audiences.append("users")

        if not audiences:
            audiences = ["users"]  # Default

        return audiences

    def _assess_complexity(self, features: List[Feature]) -> str:
        """Assess project complexity"""
        if len(features) <= 2:
            return "low"
        elif len(features) <= 5:
            return "medium"
        else:
            return "high"

    def _calculate_overall_confidence(self, features: List[Feature],
                                     assumptions: List[Assumption],
                                     ambiguities: List[Ambiguity] = None) -> float:
        """
        Calculate overall confidence score with improved calibration
        
        Improved method:
        - Separates complexity (good) from vagueness (bad)
        - Rewards well-specified complex systems
        - Penalizes vague/incomplete specs
        """
        ambiguities = ambiguities or []

        if not features:
            return 0.5

        # Use improved calculator if available
        if ImprovedConfidenceCalculator is not None:
            try:
                avg_feature_confidence = sum(f.confidence for f in features) / len(features)
                avg_assumption_confidence = sum(a.confidence for a in assumptions) / len(assumptions) if assumptions else 0.7

                overall, metrics = ImprovedConfidenceCalculator.calculate_improved_confidence(
                    user_input=self.text,
                    feature_confidence=avg_feature_confidence,
                    assumption_confidence=avg_assumption_confidence,
                    num_features=len(features),
                    num_ambiguities=len(ambiguities),
                    num_assumptions=len(assumptions),
                )
                return overall
            except Exception as e:
                # Fallback to original calculation if improved fails
                pass

        # Fallback: original calculation
        avg_feature_confidence = sum(f.confidence for f in features) / len(features)
        avg_assumption_confidence = sum(a.confidence for a in assumptions) / len(assumptions) if assumptions else 0.7
        overall = (avg_feature_confidence * 0.6 + avg_assumption_confidence * 0.4)
        return min(overall, 1.0)


# Example usage
if __name__ == "__main__":
    extractor = IntentExtractor()

    test_inputs = [
        "Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins can see analytics.",
        "Create a task management app with user authentication",
        "Simple notes application"
    ]

    for test_input in test_inputs:
        print(f"\n{'='*60}")
        print(f"Input: {test_input}")
        print(f"{'='*60}")

        ir = extractor.extract(test_input)

        print(f"\nIntent Summary: {ir.intent['summary']}")
        print(f"Complexity: {ir.intent['complexity']}")
        print(f"Audiences: {ir.intent['audiences']}")

        print(f"\nExtracted Entities ({len(ir.entities)}):")
        for entity in ir.entities:
            print(f"  - {entity}")

        print(f"\nFeatures ({len(ir.features)}):")
        for feature in ir.features:
            print(f"  - {feature.name} (confidence: {feature.confidence:.2f})")

        print(f"\nAssumptions ({len(ir.assumptions)}):")
        for assumption in ir.assumptions:
            print(f"  - {assumption.assumption} (confidence: {assumption.confidence:.2f})")

        print(f"\nAmbiguities ({len(ir.ambiguities)}):")
        for ambiguity in ir.ambiguities:
            print(f"  - {ambiguity.area}: {ambiguity.description}")
            print(f"    Recommendation: {ambiguity.recommendation}")

        print(f"\nClarification needed: {ir.clarification_needed}")
        print(f"Overall confidence: {ir.confidence_overall:.2f}")
