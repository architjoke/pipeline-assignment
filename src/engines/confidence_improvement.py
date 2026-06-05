"""
Confidence Calibration Improvement Module

Enhances confidence scoring to better distinguish between:
- High complexity (good) vs vague requirements (bad)
- Well-specified vs under-specified prompts
- Enterprise features vs hallucinations
"""

from typing import List, Dict, Tuple
from dataclasses import dataclass
import re


@dataclass
class ConfidenceMetrics:
    """Detailed confidence metrics"""
    feature_clarity: float
    specification_completeness: float
    requirement_precision: float
    complexity_level: float
    ambiguity_level: float
    overall_confidence: float


class ImprovedConfidenceCalculator:
    """Improved confidence scoring with better calibration"""

    # Precision indicators (high = well-specified)
    PRECISION_KEYWORDS = {
        "specific", "exactly", "precisely", "must have", "required",
        "should have", "will include", "includes", "contains",
        "minimum", "maximum", "exactly", "at least", "no more than"
    }

    # Vagueness indicators (high = vague)
    VAGUENESS_KEYWORDS = {
        "maybe", "perhaps", "might", "could", "possibly", "probably",
        "sort of", "kind of", "like", "similar", "around", "roughly",
        "approximately", "about", "some", "several", "various",
        "typical", "usually", "generally", "often", "sometimes"
    }

    # Completeness indicators
    COMPLETENESS_KEYWORDS = {
        "users", "authentication", "login", "roles", "permissions",
        "dashboard", "reporting", "analytics", "export", "notifications"
    }

    @classmethod
    def calculate_improved_confidence(
        cls,
        user_input: str,
        feature_confidence: float,
        assumption_confidence: float,
        num_features: int,
        num_ambiguities: int,
        num_assumptions: int
    ) -> Tuple[float, ConfidenceMetrics]:
        """
        Calculate improved confidence with better calibration
        
        Returns: (overall_confidence, detailed_metrics)
        """
        
        # Calculate individual metrics
        feature_clarity = cls._calculate_feature_clarity(user_input, feature_confidence)
        spec_completeness = cls._calculate_spec_completeness(user_input, num_features)
        requirement_precision = cls._calculate_requirement_precision(user_input)
        complexity_level = cls._calculate_complexity_level(num_features, num_assumptions)
        ambiguity_level = cls._calculate_ambiguity_level(user_input, num_ambiguities)

        # Improved overall confidence calculation
        # Formula: Consider clarity, completeness, and precision separately from complexity
        clarity_score = (feature_clarity * 0.3 + requirement_precision * 0.2)
        completeness_score = spec_completeness * 0.2
        complexity_penalty = 0.3 * (1.0 if ambiguity_level < 0.5 else ambiguity_level)

        # NEW: Don't penalize complexity - reward well-specified complex systems
        complexity_bonus = min(0.1, (num_features - 3) * 0.02) if ambiguity_level < 0.4 else 0
        
        overall = (clarity_score + completeness_score + assumption_confidence * 0.2 - complexity_penalty + complexity_bonus)
        overall = max(0.0, min(1.0, overall))

        metrics = ConfidenceMetrics(
            feature_clarity=feature_clarity,
            specification_completeness=spec_completeness,
            requirement_precision=requirement_precision,
            complexity_level=complexity_level,
            ambiguity_level=ambiguity_level,
            overall_confidence=overall
        )

        return overall, metrics

    @classmethod
    def _calculate_feature_clarity(cls, text: str, base_feature_conf: float) -> float:
        """Higher clarity = more explicit feature mentions"""
        text_lower = text.lower()
        
        # Count specific feature mentions (not generic terms)
        specific_mentions = sum(1 for keyword in [
            "dashboard", "analytics", "reporting", "payments",
            "subscription", "multi-tenant", "audit log", "approval workflow",
            "real-time", "notifications", "export", "import"
        ] if keyword in text_lower)
        
        specificity_bonus = min(0.2, specific_mentions * 0.03)
        return min(1.0, base_feature_conf + specificity_bonus)

    @classmethod
    def _calculate_spec_completeness(cls, text: str, num_features: int) -> float:
        """
        Completeness = how many major aspects are specified
        Major aspects: entities, auth, ui, workflows, data, permissions
        """
        text_lower = text.lower()
        
        completeness_aspects = [
            ("entities", ["user", "contact", "product", "order", "project", "task"]),
            ("authentication", ["login", "auth", "signin", "permission", "role"]),
            ("ui", ["dashboard", "page", "form", "report", "view"]),
            ("workflows", ["workflow", "automation", "approval", "notification"]),
            ("data", ["data", "database", "storage", "export", "import"]),
            ("analytics", ["analytics", "reporting", "metrics", "chart", "graph"])
        ]
        
        aspects_covered = sum(1 for aspect, keywords in completeness_aspects
                             if any(kw in text_lower for kw in keywords))
        
        base_completeness = aspects_covered / len(completeness_aspects)
        feature_multiplier = min(1.2, 1.0 + (num_features / 20))
        
        return min(1.0, base_completeness * feature_multiplier)

    @classmethod
    def _calculate_requirement_precision(cls, text: str) -> float:
        """
        Precision = use of specific vs vague language
        High precision: specific numbers, definite requirements
        Low precision: vague terms, optional features
        """
        text_lower = text.lower()
        words = text_lower.split()
        
        # Count precision indicators
        precision_count = sum(1 for keyword in cls.PRECISION_KEYWORDS
                             if keyword in text_lower)
        vagueness_count = sum(1 for keyword in cls.VAGUENESS_KEYWORDS
                             if keyword in text_lower)
        
        # If text has numbers, it's more precise
        has_numbers = bool(re.search(r'\d+', text))
        number_bonus = 0.1 if has_numbers else 0
        
        # Balance precision vs vagueness
        total_modifiers = precision_count + vagueness_count + 1
        precision_ratio = precision_count / total_modifiers
        
        return min(1.0, precision_ratio + number_bonus)

    @classmethod
    def _calculate_complexity_level(cls, num_features: int, num_assumptions: int) -> float:
        """Complexity = number of features and assumptions (NOT a penalty)"""
        feature_complexity = min(1.0, num_features / 10)
        assumption_complexity = min(1.0, num_assumptions / 8)
        return (feature_complexity * 0.6 + assumption_complexity * 0.4)

    @classmethod
    def _calculate_ambiguity_level(cls, text: str, num_ambiguities: int) -> float:
        """Ambiguity = vague language + unresolved ambiguities"""
        text_lower = text.lower()
        
        # Count vague language
        vagueness_count = sum(1 for keyword in cls.VAGUENESS_KEYWORDS
                             if keyword in text_lower)
        
        # Text length matters - short text likely has less detail
        word_count = len(text.split())
        length_penalty = max(0, 0.3 - (word_count / 100)) if word_count < 30 else 0
        
        # Ambiguity from explicit ambiguities detected
        explicit_ambiguity = min(0.3, num_ambiguities * 0.05)
        
        vagueness_score = min(1.0, vagueness_count * 0.1)
        
        return min(1.0, vagueness_score + explicit_ambiguity + length_penalty)


class ContradictionResolver:
    """
    Detects contradictions and suggests resolutions
    
    Helps users resolve conflicting requirements
    """

    CONTRADICTION_PATTERNS = [
        {
            "pattern": ["everyone can", "only", "can"],
            "description": "Access Control Conflict",
            "suggestions": [
                "Define role-based access: admins can view all, users can view only their own",
                "Use permission levels: public, authenticated users, admins",
                "Implement team-based access: visible to team members only"
            ]
        },
        {
            "pattern": ["no", "must", "required"],
            "description": "Feature Requirement Conflict",
            "suggestions": [
                "Make feature optional with configuration flag",
                "Phase the feature: basic version first, advanced later",
                "Use feature flags to toggle on/off"
            ]
        },
        {
            "pattern": ["free", "premium", "paid"],
            "description": "Pricing Model Conflict",
            "suggestions": [
                "Freemium model: basic features free, advanced features paid",
                "Tiered pricing: tier A free, tier B premium",
                "Usage-based pricing: X transactions free, overage charged"
            ]
        },
        {
            "pattern": ["delete", "never delete", "permanent"],
            "description": "Data Retention Conflict",
            "suggestions": [
                "Soft deletes: mark as deleted but keep data",
                "Archive system: move to archive instead of delete",
                "Retention policy: delete after X days/years, keep audit logs"
            ]
        },
        {
            "pattern": ["user", "admin", "only admin"],
            "description": "Role Permission Conflict",
            "suggestions": [
                "Define permission hierarchy: user < moderator < admin",
                "Role-specific workflows: different actions per role",
                "Delegated permissions: admins delegate to users"
            ]
        }
    ]

    @classmethod
    def detect_and_suggest(cls, requirements: str) -> Dict:
        """
        Detect contradictions and suggest resolutions.
        Uses regex-based rules from the 55-prompt training knowledge when available.
        """
        try:
            from training.prompt_knowledge import PromptKnowledge
            return PromptKnowledge._detect_contradictions(requirements.lower())
        except ImportError:
            pass

        requirements_lower = requirements.lower()
        detected = []
        suggestions = {}

        for contradiction_def in cls.CONTRADICTION_PATTERNS:
            pattern_words = contradiction_def["pattern"]
            if all(word in requirements_lower for word in pattern_words):
                contradiction_type = contradiction_def["description"]
                detected.append(contradiction_type)
                suggestions[contradiction_type] = contradiction_def["suggestions"]

        resolution_tips = cls._generate_resolution_tips(detected)

        return {
            "contradictions_found": detected,
            "contradictions_count": len(detected),
            "suggestions": suggestions,
            "resolution_tips": resolution_tips,
            "requires_user_decision": len(detected) > 0,
        }

    @classmethod
    def _generate_resolution_tips(cls, contradictions: List[str]) -> List[str]:
        """Generate general resolution tips"""
        tips = [
            "Contradictions require user decision - system cannot resolve automatically",
            "Review your requirements and choose ONE interpretation for each conflict",
            "Consider how similar products handle these decisions"
        ]
        
        if "Access Control Conflict" in contradictions:
            tips.append("Tip: Start with restrictive (admins only), then grant permissions as needed")
        
        if "Pricing Model Conflict" in contradictions:
            tips.append("Tip: Freemium models are most common for B2B SaaS - consider this approach")
        
        if "Data Retention Conflict" in contradictions:
            tips.append("Tip: Soft deletes with audit logs satisfy both compliance and business needs")
        
        return tips


class VaguePromptEnhancer:
    """
    Enhances handling of vague prompts
    Detects vagueness and provides specific guidance
    """

    VAGUE_PATTERNS = [
        {"keywords": ["sort of", "kind of", "like"], "label": "Informal language", "fix": "Use specific terms"},
        {"keywords": ["maybe", "might", "perhaps"], "label": "Optional features", "fix": "Clarify: required vs nice-to-have"},
        {"keywords": ["typical", "usually", "often"], "label": "Unstated defaults", "fix": "Document your default assumptions"},
        {"keywords": ["about", "roughly", "around"], "label": "Approximate numbers", "fix": "Provide exact counts or ranges"}
    ]

    @classmethod
    def analyze_vagueness(cls, user_input: str) -> Dict:
        """Analyze vagueness patterns in input"""
        input_lower = user_input.lower()
        words = input_lower.split()
        
        detected_patterns = []
        
        for pattern in cls.VAGUE_PATTERNS:
            if any(keyword in input_lower for keyword in pattern["keywords"]):
                detected_patterns.append({
                    "label": pattern["label"],
                    "keywords": [kw for kw in pattern["keywords"] if kw in input_lower],
                    "recommendation": pattern["fix"]
                })
        
        input_length = len(words)
        word_count_assessment = "Too short - provide more details" if input_length < 20 else \
                               "Adequate length" if input_length < 100 else \
                               "Very detailed"
        
        return {
            "vagueness_patterns": detected_patterns,
            "word_count": input_length,
            "length_assessment": word_count_assessment,
            "total_vagueness_issues": len(detected_patterns),
            "is_vague": len(detected_patterns) > 0 or input_length < 20
        }

    @classmethod
    def generate_clarification_questions(cls, user_input: str) -> List[str]:
        """Generate specific clarification questions"""
        questions = []
        input_lower = user_input.lower()
        
        # Check for missing common components
        if "user" not in input_lower and "people" not in input_lower:
            questions.append("Who are the primary users of this system?")
        
        if "authentication" not in input_lower and "login" not in input_lower:
            questions.append("Does the system require user authentication or login?")
        
        if "data" not in input_lower and "database" not in input_lower:
            questions.append("What type of data will the system store and manage?")
        
        if "role" not in input_lower and "admin" not in input_lower:
            questions.append("Are there different user roles with different permissions?")
        
        if "report" not in input_lower and "analytics" not in input_lower and "dashboard" not in input_lower:
            questions.append("Does the system need reporting, analytics, or dashboards?")
        
        if "mobile" not in input_lower and "responsive" not in input_lower:
            questions.append("Should the system work on mobile devices?")
        
        if "integration" not in input_lower and "api" not in input_lower:
            questions.append("Does the system need to integrate with other tools or APIs?")
        
        if "payment" not in input_lower and "billing" not in input_lower:
            questions.append("Does the system involve payments or billing?")
        
        return questions[:5]  # Return top 5 questions
