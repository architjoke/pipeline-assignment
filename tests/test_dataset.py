"""
Test Dataset for Pipeline Evaluation

Contains:
- 10 Real product prompts
- 10 Edge case prompts (vague, conflicting, incomplete)
"""

import json
from dataclasses import dataclass
from typing import List


@dataclass
class TestCase:
    """Individual test case"""
    id: str
    category: str
    input: str
    expected_features: List[str]
    expected_roles: List[str]
    expected_entities: List[str]
    difficulty: str  # easy, medium, hard
    notes: str


class TestDataset:
    """Complete test dataset"""

    REAL_PRODUCT_PROMPTS = [
        TestCase(
            id="real_001",
            category="real",
            input="Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins can see analytics.",
            expected_features=["authentication", "contacts", "dashboard", "role-based access", "premium plan", "analytics"],
            expected_roles=["admin", "user"],
            expected_entities=["User", "Contact", "Subscription", "Role"],
            difficulty="medium",
            notes="Full-featured CRM system"
        ),

        TestCase(
            id="real_002",
            category="real",
            input="Create a project management tool where teams can create tasks, assign to members, set deadlines, track progress, and generate reports. Support integrations with Slack and email notifications.",
            expected_features=["team collaboration", "task management", "notifications", "integrations", "reporting"],
            expected_roles=["team_lead", "member"],
            expected_entities=["Project", "Task", "Team", "User"],
            difficulty="medium",
            notes="Collaborative project management"
        ),

        TestCase(
            id="real_003",
            category="real",
            input="Build an e-commerce marketplace with product listings, shopping cart, checkout, payment integration (Stripe), order tracking, seller dashboard, and customer reviews.",
            expected_features=["product catalog", "shopping cart", "payments", "order management", "seller portal", "reviews"],
            expected_roles=["customer", "seller", "admin"],
            expected_entities=["Product", "Order", "User", "Review", "Payment"],
            difficulty="hard",
            notes="Complex e-commerce system"
        ),

        TestCase(
            id="real_004",
            category="real",
            input="Create a fitness tracking app that records workouts, tracks progress, provides nutrition info, and allows users to join challenges with friends.",
            expected_features=["workout tracking", "progress analytics", "social features", "challenges"],
            expected_roles=["user"],
            expected_entities=["User", "Workout", "Challenge", "Progress"],
            difficulty="medium",
            notes="Mobile fitness app"
        ),

        TestCase(
            id="real_005",
            category="real",
            input="Build a document collaboration platform like Google Docs - real-time editing, version history, commenting, sharing with permissions, and offline support.",
            expected_features=["real-time collaboration", "version control", "commenting", "sharing", "permissions"],
            expected_roles=["owner", "editor", "viewer"],
            expected_entities=["Document", "User", "Comment", "Version"],
            difficulty="hard",
            notes="Real-time collaboration platform"
        ),

        TestCase(
            id="real_006",
            category="real",
            input="Create a learning management system with courses, lessons, quizzes, student progress tracking, grading, and instructor dashboard.",
            expected_features=["course management", "quizzes", "progress tracking", "grading", "instructor tools"],
            expected_roles=["student", "instructor", "admin"],
            expected_entities=["Course", "Lesson", "Quiz", "User", "Grade"],
            difficulty="medium",
            notes="Online learning platform"
        ),

        TestCase(
            id="real_007",
            category="real",
            input="Build an internal HR system with employee directory, leave management, performance reviews, attendance tracking, and payroll integration.",
            expected_features=["employee management", "leave management", "performance reviews", "attendance", "payroll"],
            expected_roles=["employee", "manager", "hr_admin"],
            expected_entities=["Employee", "Leave", "Review", "Attendance", "Payroll"],
            difficulty="medium",
            notes="Enterprise HR system"
        ),

        TestCase(
            id="real_008",
            category="real",
            input="Create a real estate listing portal with property search, filters (price, location, size), agent dashboard, inquiry management, and appointment scheduling.",
            expected_features=["property listings", "search", "filtering", "agent dashboard", "appointments"],
            expected_roles=["buyer", "agent", "admin"],
            expected_entities=["Property", "User", "Agent", "Appointment", "Inquiry"],
            difficulty="medium",
            notes="Real estate platform"
        ),

        TestCase(
            id="real_009",
            category="real",
            input="Build a restaurant management system with menu management, online ordering, table reservations, kitchen display system, and delivery tracking.",
            expected_features=["menu management", "ordering", "reservations", "delivery", "kitchen management"],
            expected_roles=["customer", "staff", "manager"],
            expected_entities=["Restaurant", "Order", "Menu", "Table", "Delivery"],
            difficulty="medium",
            notes="Restaurant operations platform"
        ),

        TestCase(
            id="real_010",
            category="real",
            input="Create a social networking app with user profiles, feed, messaging, friend requests, groups, and content moderation.",
            expected_features=["user profiles", "feed", "messaging", "social connections", "content moderation"],
            expected_roles=["user", "moderator", "admin"],
            expected_entities=["User", "Post", "Message", "Group", "Report"],
            difficulty="hard",
            notes="Social network platform"
        ),
    ]

    EDGE_CASE_PROMPTS = [
        TestCase(
            id="edge_001",
            category="edge",
            input="Build something awesome.",
            expected_features=[],
            expected_roles=[],
            expected_entities=[],
            difficulty="hard",
            notes="VAGUE: No specific features mentioned"
        ),

        TestCase(
            id="edge_002",
            category="edge",
            input="Create an app with login and analytics and payments and database and API.",
            expected_features=["authentication", "analytics", "payments"],
            expected_roles=[],
            expected_entities=[],
            difficulty="hard",
            notes="VAGUE: Generic terms without context"
        ),

        TestCase(
            id="edge_003",
            category="edge",
            input="Free app for all users but also premium paid features but also completely free tier but users shouldn't see premium stuff. Everyone should have admin access but only admins can delete things.",
            expected_features=["premium tier", "access control"],
            expected_roles=["admin", "user"],
            expected_entities=[],
            difficulty="hard",
            notes="CONFLICTING: Contradictory requirements"
        ),

        TestCase(
            id="edge_004",
            category="edge",
            input="Mobile application",
            expected_features=[],
            expected_roles=[],
            expected_entities=[],
            difficulty="hard",
            notes="INCOMPLETE: No functional requirements"
        ),

        TestCase(
            id="edge_005",
            category="edge",
            input="Build a web app with users and data. Users can do things with the data. Some users are admins.",
            expected_features=["user management", "data management"],
            expected_roles=["user", "admin"],
            expected_entities=["User"],
            difficulty="hard",
            notes="VAGUE: Extremely generic description"
        ),

        TestCase(
            id="edge_006",
            category="edge",
            input="Application that is simple but also powerful and scalable and fast and secure and user-friendly and supports millions of users.",
            expected_features=["scalability", "performance", "security"],
            expected_roles=[],
            expected_entities=[],
            difficulty="hard",
            notes="CONFLICTING: Mutually exclusive requirements"
        ),

        TestCase(
            id="edge_007",
            category="edge",
            input="Build an app. It should have features. Users will use it. It integrates with external services. Support for multiple languages. Dark mode. And stuff.",
            expected_features=["user management", "integrations", "localization", "themes"],
            expected_roles=["user"],
            expected_entities=["User"],
            difficulty="hard",
            notes="INCOMPLETE + RAMBLING: Unclear priorities"
        ),

        TestCase(
            id="edge_008",
            category="edge",
            input="Create a system that is not an app but also is an app. It's cloud-based but also runs locally. Real-time but also batch processing. REST API but also GraphQL and gRPC.",
            expected_features=["cloud", "real-time", "batch processing", "api"],
            expected_roles=[],
            expected_entities=[],
            difficulty="hard",
            notes="CONFLICTING: Mutually exclusive architectures"
        ),

        TestCase(
            id="edge_009",
            category="edge",
            input="Mobile app with authentication, database, UI, API, business logic, deployment, monitoring, and testing.",
            expected_features=["authentication"],
            expected_roles=[],
            expected_entities=["User"],
            difficulty="hard",
            notes="VAGUE: Lists architectural components, not features"
        ),

        TestCase(
            id="edge_010",
            category="edge",
            input="Build a system that follows all SOLID principles, is WCAG AAA compliant, supports 10,000 concurrent users, has 99.999% uptime, uses machine learning for everything, and costs less than $10/month.",
            expected_features=["accessibility", "performance", "machine learning"],
            expected_roles=[],
            expected_entities=[],
            difficulty="hard",
            notes="CONFLICTING: Unrealistic requirements mix"
        ),
    ]

    @staticmethod
    def get_all_test_cases() -> List[TestCase]:
        """Get all test cases"""
        return TestDataset.REAL_PRODUCT_PROMPTS + TestDataset.EDGE_CASE_PROMPTS

    @staticmethod
    def get_real_prompts() -> List[TestCase]:
        """Get only real product prompts"""
        return TestDataset.REAL_PRODUCT_PROMPTS

    @staticmethod
    def get_edge_cases() -> List[TestCase]:
        """Get only edge cases"""
        return TestDataset.EDGE_CASE_PROMPTS

    @staticmethod
    def export_to_json(filepath: str):
        """Export test dataset to JSON"""
        data = {
            "test_cases": [
                {
                    "id": tc.id,
                    "category": tc.category,
                    "input": tc.input,
                    "expected_features": tc.expected_features,
                    "expected_roles": tc.expected_roles,
                    "expected_entities": tc.expected_entities,
                    "difficulty": tc.difficulty,
                    "notes": tc.notes
                }
                for tc in TestDataset.get_all_test_cases()
            ]
        }
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)


# Example usage
if __name__ == "__main__":
    print("Test Dataset Summary:")
    print(f"Real prompts: {len(TestDataset.REAL_PRODUCT_PROMPTS)}")
    print(f"Edge cases: {len(TestDataset.EDGE_CASE_PROMPTS)}")
    print(f"Total: {len(TestDataset.get_all_test_cases())}")
    print("\n" + "="*60)

    print("\nReal Prompt Examples:")
    for tc in TestDataset.get_real_prompts()[:3]:
        print(f"\n{tc.id}: {tc.input[:60]}...")
        print(f"  Difficulty: {tc.difficulty}")
        print(f"  Expected features: {', '.join(tc.expected_features[:3])}")

    print("\n" + "="*60)
    print("\nEdge Case Examples:")
    for tc in TestDataset.get_edge_cases()[:3]:
        print(f"\n{tc.id}: {tc.input[:60]}...")
        print(f"  Type: {tc.notes}")
