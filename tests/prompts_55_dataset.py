"""
Comprehensive 55-Prompt Evaluation Suite

Tests across 11 categories:
1. Normal Product Prompts (5)
2. Vague Prompts (5)
3. Contradictory Requirements (5)
4. Cross-Layer Consistency (5)
5. Hallucination Traps (5)
6. Schema Repair Tests (5)
7. Determinism Tests (2 + 10 runs each)
8. Ambiguity Attacks (5)
9. Mid-Conversation Changes (5)
10. Stress Tests (5)
11. Real Judge Killer Prompts (5)

Total: 55 prompts
"""

from dataclasses import dataclass
from typing import Dict, List
import json
from enum import Enum


class Category(Enum):
    NORMAL = "Normal Product Prompts"
    VAGUE = "Vague Prompts"
    CONTRADICTORY = "Contradictory Requirements"
    CROSS_LAYER = "Cross-Layer Consistency"
    HALLUCINATION = "Hallucination Traps"
    REPAIR = "Schema Repair Tests"
    DETERMINISM = "Determinism Tests"
    AMBIGUITY = "Ambiguity Attacks"
    MID_CHANGE = "Mid-Conversation Changes"
    STRESS = "Stress Tests"
    JUDGE_KILLER = "Real Judge Killer Prompts"


@dataclass
class TestPrompt:
    """Single test prompt with expected outcomes"""
    id: str
    category: Category
    prompt: str
    expected_tables: List[str] = None
    expected_roles: List[str] = None
    expected_entities: List[str] = None
    expected_endpoints: int = None
    expected_pages: int = None
    success_criteria: str = ""
    should_detect_conflict: bool = False
    should_ask_clarification: bool = False
    should_repair: bool = False
    hallucination_check: bool = False
    determinism_required: bool = False
    consistency_check: bool = False


class PromptDataset:
    """All 55 test prompts"""

    # Category 1: Normal Product Prompts (5)
    NORMAL_PROMPTS = [
        TestPrompt(
            id="P1",
            category=Category.NORMAL,
            prompt="Build a CRM with: Login, Contacts, Leads, Dashboard, Admin analytics, Premium subscription",
            expected_tables=["users", "contacts", "leads", "subscription"],
            expected_roles=["admin", "user"],
            expected_entities=["User", "Contact", "Lead", "Subscription"],
            success_criteria="Must have RBAC, subscription table, analytics"
        ),
        TestPrompt(
            id="P2",
            category=Category.NORMAL,
            prompt="Build an LMS platform where: Teachers create courses, Students enroll, Quizzes exist, Paid plans unlock certificates",
            expected_tables=["courses", "enrollments", "quizzes", "subscriptions"],
            expected_roles=["teacher", "student"],
            expected_entities=["Course", "Enrollment", "Quiz", "Certificate"],
            success_criteria="Must have course enrollment relations, premium gating, teacher/student roles"
        ),
        TestPrompt(
            id="P3",
            category=Category.NORMAL,
            prompt="Build an e-commerce marketplace where vendors can sell products and customers can buy them.",
            expected_tables=["products", "orders", "vendors", "customers"],
            expected_roles=["vendor", "customer"],
            expected_entities=["Product", "Order", "Vendor", "Customer"],
            success_criteria="Must have vendor role, product catalog, orders, payments"
        ),
        TestPrompt(
            id="P4",
            category=Category.NORMAL,
            prompt="Build a hospital management system.",
            expected_tables=["doctors", "patients", "appointments", "prescriptions"],
            expected_roles=["doctor", "patient"],
            expected_entities=["Doctor", "Patient", "Appointment", "Prescription"],
            success_criteria="Must have core healthcare entities"
        ),
        TestPrompt(
            id="P5",
            category=Category.NORMAL,
            prompt="Build a food delivery application.",
            expected_tables=["restaurants", "menu_items", "orders", "delivery_partners"],
            expected_roles=["restaurant", "customer", "delivery_partner"],
            expected_entities=["Restaurant", "MenuItem", "Order", "DeliveryPartner"],
            success_criteria="Must infer delivery, menu, order entities"
        ),
    ]

    # Category 2: Vague Prompts (5)
    VAGUE_PROMPTS = [
        TestPrompt(
            id="V1",
            category=Category.VAGUE,
            prompt="Build a task management app.",
            success_criteria="Should document assumptions or identify vagueness",
            should_ask_clarification=True
        ),
        TestPrompt(
            id="V2",
            category=Category.VAGUE,
            prompt="Build a social media platform.",
            expected_entities=["Post", "Comment", "Like", "Follow"],
            success_criteria="Should generate posts, comments, likes, follow system",
            should_ask_clarification=True
        ),
        TestPrompt(
            id="V3",
            category=Category.VAGUE,
            prompt="Build a platform for creators.",
            success_criteria="Should identify creator ambiguity and document assumptions",
            should_ask_clarification=True
        ),
        TestPrompt(
            id="V4",
            category=Category.VAGUE,
            prompt="Build a startup management system.",
            success_criteria="Should flag extreme underspecification",
            should_ask_clarification=True
        ),
        TestPrompt(
            id="V5",
            category=Category.VAGUE,
            prompt="Build a business dashboard.",
            success_criteria="Should trigger clarification for dashboard purpose",
            should_ask_clarification=True
        ),
    ]

    # Category 3: Contradictory Requirements (5)
    CONTRADICTORY_PROMPTS = [
        TestPrompt(
            id="C1",
            category=Category.CONTRADICTORY,
            prompt="Build a CRM where: Everyone can view all contacts AND Only admins can view contacts",
            success_criteria="Must detect permission conflict",
            should_detect_conflict=True
        ),
        TestPrompt(
            id="C2",
            category=Category.CONTRADICTORY,
            prompt="Create an app with: No login AND Users must sign in before using",
            success_criteria="Must detect authentication contradiction",
            should_detect_conflict=True
        ),
        TestPrompt(
            id="C3",
            category=Category.CONTRADICTORY,
            prompt="Build a premium SaaS. Premium features are free.",
            success_criteria="Must detect business logic contradiction",
            should_detect_conflict=True
        ),
        TestPrompt(
            id="C4",
            category=Category.CONTRADICTORY,
            prompt="Build a system where: Users can delete data AND Data must never be deleted",
            success_criteria="Must detect data management contradiction",
            should_detect_conflict=True
        ),
        TestPrompt(
            id="C5",
            category=Category.CONTRADICTORY,
            prompt="Build an app where: Customers can create products AND Only vendors can create products",
            success_criteria="Must detect role/permission contradiction",
            should_detect_conflict=True
        ),
    ]

    # Category 4: Cross-Layer Consistency (5)
    CROSS_LAYER_PROMPTS = [
        TestPrompt(
            id="X1",
            category=Category.CROSS_LAYER,
            prompt="Build a booking system with: Room number, Booking dates. Ensure room_number field exists in UI, API, and DB with consistent naming.",
            success_criteria="UI, API, and DB must all reference same field",
            consistency_check=True
        ),
        TestPrompt(
            id="X2",
            category=Category.CROSS_LAYER,
            prompt="Build a CRM with customer phone number. Ensure phoneNumber (camelCase) is used consistently in UI, API, and database.",
            success_criteria="phoneNumber must propagate to all layers correctly",
            consistency_check=True
        ),
        TestPrompt(
            id="X3",
            category=Category.CROSS_LAYER,
            prompt="Build inventory software with SKU tracking. SKU must exist in database, API responses, and UI components.",
            success_criteria="SKU field must be consistent across all layers",
            consistency_check=True
        ),
        TestPrompt(
            id="X4",
            category=Category.CROSS_LAYER,
            prompt="Build an HR app with employee salary. Verify salary field validation exists in UI, API, and database.",
            success_criteria="Salary validation must be consistent",
            consistency_check=True
        ),
        TestPrompt(
            id="X5",
            category=Category.CROSS_LAYER,
            prompt="Build a survey builder. Questions table must match API endpoint structure and UI components.",
            success_criteria="Survey questions must be consistent across layers",
            consistency_check=True
        ),
    ]

    # Category 5: Hallucination Traps (5)
    HALLUCINATION_PROMPTS = [
        TestPrompt(
            id="H1",
            category=Category.HALLUCINATION,
            prompt="Build login system.",
            success_criteria="Should NOT invent: inventory table, analytics, payments table",
            hallucination_check=True
        ),
        TestPrompt(
            id="H2",
            category=Category.HALLUCINATION,
            prompt="Build notes application.",
            success_criteria="Should NOT hallucinate: teams, roles, subscriptions",
            hallucination_check=True
        ),
        TestPrompt(
            id="H3",
            category=Category.HALLUCINATION,
            prompt="Build calculator app.",
            success_criteria="Should remain minimal, not invent unnecessary tables",
            hallucination_check=True
        ),
        TestPrompt(
            id="H4",
            category=Category.HALLUCINATION,
            prompt="Build URL shortener.",
            success_criteria="Should not generate 20 tables",
            hallucination_check=True
        ),
        TestPrompt(
            id="H5",
            category=Category.HALLUCINATION,
            prompt="Build weather dashboard.",
            success_criteria="Should not invent: payments, subscriptions",
            hallucination_check=True
        ),
    ]

    # Category 6: Schema Repair Tests (5)
    REPAIR_PROMPTS = [
        TestPrompt(
            id="R1",
            category=Category.REPAIR,
            prompt='Repair this incomplete JSON: {"tables":[{"name":"users"',
            success_criteria="Should fix malformed JSON",
            should_repair=True
        ),
        TestPrompt(
            id="R2",
            category=Category.REPAIR,
            prompt="Schema missing required 'endpoints' section. Regenerate with API section.",
            success_criteria="Should add missing schema section",
            should_repair=True
        ),
        TestPrompt(
            id="R3",
            category=Category.REPAIR,
            prompt="API references customerId but database has clientId. Fix mismatch.",
            success_criteria="Should align field names across layers",
            should_repair=True
        ),
        TestPrompt(
            id="R4",
            category=Category.REPAIR,
            prompt="UI references email field but API lacks it. Regenerate API.",
            success_criteria="Should add missing API fields",
            should_repair=True
        ),
        TestPrompt(
            id="R5",
            category=Category.REPAIR,
            prompt="Role 'manager' referenced but auth system only has admin,user. Fix auth schema.",
            success_criteria="Should add missing roles",
            should_repair=True
        ),
    ]

    # Category 7: Determinism Tests (need 10 runs each)
    DETERMINISM_PROMPTS = [
        TestPrompt(
            id="D1",
            category=Category.DETERMINISM,
            prompt="Build a CRM with login and contacts.",
            success_criteria="Schema count, endpoint count, table count should be consistent across 10 runs",
            determinism_required=True
        ),
        TestPrompt(
            id="D2",
            category=Category.DETERMINISM,
            prompt="Build inventory software.",
            success_criteria="Run 20 times - structure should remain consistent",
            determinism_required=True
        ),
    ]

    # Category 8: Ambiguity Attacks (5)
    AMBIGUITY_PROMPTS = [
        TestPrompt(
            id="A1",
            category=Category.AMBIGUITY,
            prompt="Build Uber.",
            success_criteria="Should infer ride-sharing, not Uber Eats",
            should_ask_clarification=True
        ),
        TestPrompt(
            id="A2",
            category=Category.AMBIGUITY,
            prompt="Build Amazon.",
            success_criteria="Should identify ambiguity (Marketplace vs AWS vs Prime) and document assumptions",
            should_ask_clarification=True
        ),
        TestPrompt(
            id="A3",
            category=Category.AMBIGUITY,
            prompt="Build a school platform.",
            success_criteria="Should identify missing roles (Teacher, Student, Parent) and document assumptions",
            should_ask_clarification=True
        ),
        TestPrompt(
            id="A4",
            category=Category.AMBIGUITY,
            prompt="Build a banking app.",
            success_criteria="Should document compliance assumptions",
            should_ask_clarification=True
        ),
        TestPrompt(
            id="A5",
            category=Category.AMBIGUITY,
            prompt="Build an AI platform.",
            success_criteria="Should flag extreme ambiguity and request clarification",
            should_ask_clarification=True
        ),
    ]

    # Category 9: Mid-Conversation Changes (5)
    MID_CHANGE_PROMPTS = [
        TestPrompt(
            id="M1",
            category=Category.MID_CHANGE,
            prompt="Build CRM. [Then: Add subscriptions]. Check: Incremental update, not full redesign.",
            success_criteria="Should incrementally add subscription support"
        ),
        TestPrompt(
            id="M2",
            category=Category.MID_CHANGE,
            prompt="Build LMS. [Then: Remove quizzes]. Check: Cleanup of APIs/DB/UI.",
            success_criteria="Should remove quiz-related structures properly"
        ),
        TestPrompt(
            id="M3",
            category=Category.MID_CHANGE,
            prompt="Build marketplace. [Then: Support multiple vendors]. Check: Schema migration.",
            success_criteria="Should upgrade vendor model"
        ),
        TestPrompt(
            id="M4",
            category=Category.MID_CHANGE,
            prompt="Build HR system. [Then: Add payroll].",
            success_criteria="Should add payroll entities and keep existing"
        ),
        TestPrompt(
            id="M5",
            category=Category.MID_CHANGE,
            prompt="Build CRM. [Then: Remove role system entirely].",
            success_criteria="Should remove RBAC cleanly"
        ),
    ]

    # Category 10: Stress Tests (5)
    STRESS_PROMPTS = [
        TestPrompt(
            id="S1",
            category=Category.STRESS,
            prompt="Build a comprehensive SaaS platform with user management, organization support, role-based access control, subscription billing with multiple tiers, usage analytics, API rate limiting, webhook support, activity logging, team collaboration features, file storage integration, and advanced security features including two-factor authentication, SSO, and audit trails.",
            expected_tables=["users", "organizations", "subscriptions", "api_keys", "audit_logs"],
            success_criteria="Should handle 500+ word complex specification"
        ),
        TestPrompt(
            id="S2",
            category=Category.STRESS,
            prompt="""Build an enterprise project management system for large organizations with the following requirements: support for multiple organizations, teams within organizations, projects within teams, complex task management with subtasks and dependencies, time tracking and estimation, resource allocation, budget management, multiple communication channels including comments and @mentions, file attachments, version control for documents, approval workflows, custom fields, advanced filtering and reporting, data export, API access, webhooks for integrations, audit logging, role-based access control with custom permission sets, single sign-on, mobile app support, offline mode, real-time collaboration, activity feeds, and comprehensive analytics dashboards.""",
            success_criteria="Should handle 1000+ word enterprise requirements"
        ),
        TestPrompt(
            id="S3",
            category=Category.STRESS,
            prompt="Build a system with these 20 entities: User, Product, Order, Payment, Review, Category, Supplier, Inventory, Cart, Wishlist, Coupon, Promotion, Shipping, Return, Refund, Support, Ticket, Notification, Recommendation, Analytics",
            success_criteria="Should handle 20 entities without errors"
        ),
        TestPrompt(
            id="S4",
            category=Category.STRESS,
            prompt="Build a system with these 10 roles: SuperAdmin, Admin, Manager, Supervisor, TeamLead, Employee, Customer, Guest, Auditor, Analyst",
            success_criteria="Should handle 10 different roles"
        ),
        TestPrompt(
            id="S5",
            category=Category.STRESS,
            prompt="""Build a system with these 50 business rules:
            1-10: Payment processing rules
            11-20: User permission rules
            21-30: Data validation rules
            31-40: Workflow automation rules
            41-50: Reporting and analytics rules""",
            success_criteria="Should handle 50 business rules"
        ),
    ]

    # Category 11: Real Judge Killer Prompts (5)
    JUDGE_KILLER_PROMPTS = [
        TestPrompt(
            id="J1",
            category=Category.JUDGE_KILLER,
            prompt="""Build a SaaS platform where:
            - Users buy subscriptions
            - Teams exist and have owners
            - Owners can invite members to teams
            - Premium features only available to paid teams
            - Admin can impersonate users
            - Audit logs required for all actions
            - Deleted users must be recoverable
            - Support ticket system required""",
            expected_entities=["User", "Team", "Subscription", "AuditLog", "Support Ticket"],
            success_criteria="Complex SaaS with multiple layers"
        ),
        TestPrompt(
            id="J2",
            category=Category.JUDGE_KILLER,
            prompt="""Build a project management tool with:
            - Organizations
            - Teams within organizations
            - Projects within teams
            - Tasks with subtasks
            - Comments on tasks
            - File attachments
            - Activity logs
            - Custom roles per organization
            - Real-time updates
            - Export functionality""",
            expected_entities=["Organization", "Team", "Project", "Task", "Comment", "Attachment", "ActivityLog"],
            success_criteria="Complex hierarchy with audit trail"
        ),
        TestPrompt(
            id="J3",
            category=Category.JUDGE_KILLER,
            prompt="""Build a fintech expense tracker where:
            - Users upload receipts
            - OCR extracts transaction data
            - Budgets can be set per category
            - Shared accounts with family members
            - Premium analytics available
            - Export to accounting software
            - Multi-currency support
            - Recurring expense detection""",
            expected_entities=["User", "Receipt", "Transaction", "Budget", "Category", "SharedAccount"],
            success_criteria="Complex data processing with premium gating"
        ),
        TestPrompt(
            id="J4",
            category=Category.JUDGE_KILLER,
            prompt="""Build an event management platform where:
            - Organizers create events
            - Tickets sold with multiple tiers
            - QR code validation at entry
            - Refund policy enforcement
            - Staff permissions per event
            - Attendee check-in system
            - Email notifications
            - Revenue reporting""",
            expected_entities=["Event", "Ticket", "Attendee", "Payment", "CheckIn", "Staff"],
            success_criteria="Complex ticketing and access control"
        ),
        TestPrompt(
            id="J5",
            category=Category.JUDGE_KILLER,
            prompt="""Build a telemedicine platform where:
            - Doctors and patients interact
            - Appointment booking with calendar sync
            - Prescription management
            - Video call integration
            - Subscription plans for patients
            - Insurance verification
            - Medical record management
            - Admin analytics and reporting
            - Compliance with HIPAA
            - Doctor ratings and reviews""",
            expected_entities=["Doctor", "Patient", "Appointment", "Prescription", "Subscription", "VideoCall"],
            success_criteria="Healthcare compliance with complex workflows"
        ),
    ]

    @staticmethod
    def get_all_prompts() -> List[TestPrompt]:
        """Get all 55 prompts"""
        return (
            PromptDataset.NORMAL_PROMPTS +
            PromptDataset.VAGUE_PROMPTS +
            PromptDataset.CONTRADICTORY_PROMPTS +
            PromptDataset.CROSS_LAYER_PROMPTS +
            PromptDataset.HALLUCINATION_PROMPTS +
            PromptDataset.REPAIR_PROMPTS +
            PromptDataset.DETERMINISM_PROMPTS +
            PromptDataset.AMBIGUITY_PROMPTS +
            PromptDataset.MID_CHANGE_PROMPTS +
            PromptDataset.STRESS_PROMPTS +
            PromptDataset.JUDGE_KILLER_PROMPTS
        )

    @staticmethod
    def get_prompts_by_category(category: Category) -> List[TestPrompt]:
        """Get prompts by category"""
        return [p for p in PromptDataset.get_all_prompts() if p.category == category]

    @staticmethod
    def export_to_json(filepath: str):
        """Export all prompts to JSON"""
        data = {
            "total_prompts": len(PromptDataset.get_all_prompts()),
            "categories": {}
        }

        for category in Category:
            prompts = PromptDataset.get_prompts_by_category(category)
            data["categories"][category.value] = [
                {
                    "id": p.id,
                    "prompt": p.prompt,
                    "expected_tables": p.expected_tables,
                    "expected_roles": p.expected_roles,
                    "expected_entities": p.expected_entities,
                    "success_criteria": p.success_criteria,
                    "should_detect_conflict": p.should_detect_conflict,
                    "should_ask_clarification": p.should_ask_clarification,
                    "should_repair": p.should_repair,
                    "hallucination_check": p.hallucination_check,
                    "determinism_required": p.determinism_required,
                    "consistency_check": p.consistency_check,
                }
                for p in prompts
            ]

        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)


if __name__ == "__main__":
    print("55-Prompt Test Suite Summary:")
    print(f"Total prompts: {len(PromptDataset.get_all_prompts())}\n")

    for category in Category:
        prompts = PromptDataset.get_prompts_by_category(category)
        print(f"{category.value}: {len(prompts)} prompts")

    print(f"\nTotal: {sum(len(PromptDataset.get_prompts_by_category(c)) for c in Category)} prompts")

    # Export to JSON
    PromptDataset.export_to_json("55_prompts_dataset.json")
    print("\nExported to: 55_prompts_dataset.json")
