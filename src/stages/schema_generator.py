"""
Schema Generation Stage

Converts system design into 4 concrete schemas:
- Database schema (tables, fields, relationships)
- API schema (endpoints, methods, validation)
- UI schema (pages, components, bindings)
- Auth schema (roles, permissions, gating)
"""

from typing import Dict, List
import json


class SchemaGenerator:
    """Generates concrete schemas from system design"""

    WORKFLOW_ENTITY_MAP = {
        "user_signup": "user",
        "user_login": "user",
        "manage_contacts": "contact",
        "premium_upgrade": "subscription",
        "admin_analytics": "metric",
        "course_enrollment": "course",
        "checkout": "order",
    }

    @staticmethod
    def generate_database_schema(design_doc) -> Dict:
        """Generate database schema from design"""
        tables = []

        # Generate table for each entity
        for entity in design_doc.entities:
            table = {
                "name": SchemaGenerator._pluralize(entity.name.lower()),
                "entity_id": entity.id,
                "columns": [
                    {
                        "name": "id",
                        "type": "UUID",
                        "pk": True,
                        "nullable": False
                    }
                ],
                "indexes": [{"columns": ["id"], "unique": True}]
            }

            # Add attributes as columns
            for attr in entity.attributes:
                col_type = SchemaGenerator._infer_column_type(attr)
                table["columns"].append({
                    "name": attr,
                    "type": col_type,
                    "nullable": attr != "id"
                })

            # Add foreign keys for relationships
            for rel in entity.relationships:
                if rel["type"] == "many-to-one":
                    fk_field = f"{rel['target']}_id"
                    table["columns"].append({
                        "name": fk_field,
                        "type": "UUID",
                        "fk": f"{SchemaGenerator._pluralize(rel['target'])}.id",
                        "nullable": False
                    })

            tables.append(table)

        # Cross-layer fields from training knowledge (booking, CRM phone, SKU, etc.)
        cross_fields = getattr(design_doc, "cross_layer_fields", None) or []
        if cross_fields and tables:
            target = tables[0]
            for fld in cross_fields:
                col_name = fld.get("db_column", fld.get("name", "field"))
                if not any(c["name"] == col_name for c in target["columns"]):
                    target["columns"].append({
                        "name": col_name,
                        "type": "VARCHAR(255)",
                        "nullable": True,
                        "unique": False,
                    })

        return {
            "tables": tables,
            "consistency": {
                "foreign_keys": sum(1 for t in tables for c in t["columns"] if "fk" in c),
                "unique_constraints": sum(1 for t in tables if any(c.get("unique") for c in t["columns"])),
                "indexes": sum(1 for t in tables for i in t.get("indexes", []))
            }
        }

    @staticmethod
    def generate_api_schema(design_doc) -> Dict:
        """Generate API schema from design"""
        endpoints = []
        endpoint_id = 0

        # Generate endpoints for each workflow
        for workflow in design_doc.workflows:
            for api_path in workflow.api_endpoints_needed:
                # Parse "METHOD /path" format
                parts = api_path.split(" ")
                if len(parts) == 2:
                    method, path = parts
                else:
                    continue

                entity = SchemaGenerator.WORKFLOW_ENTITY_MAP.get(
                    workflow.id,
                    SchemaGenerator._entity_from_path(path),
                )
                endpoint = {
                    "path": path,
                    "method": method,
                    "entity": entity,
                    "action": SchemaGenerator._infer_action(method),
                    "auth": {
                        "required": len(workflow.role_restrictions) > 0,
                        "roles": workflow.role_restrictions if workflow.role_restrictions else []
                    },
                    "validation": {
                        "requestSchema": SchemaGenerator._generate_request_schema(method, path),
                        "responseSchema": SchemaGenerator._generate_response_schema(method, path)
                    }
                }

                endpoints.append(endpoint)

        cross_fields = getattr(design_doc, "cross_layer_fields", None) or []
        for fld in cross_fields:
            api_field = fld.get("api_field", fld.get("name"))
            endpoints.append({
                "path": f"/fields/{api_field}",
                "method": "GET",
                "entity": "field",
                "action": "read",
                "auth": {"required": True, "roles": ["user"]},
                "validation": {
                    "requestSchema": {},
                    "responseSchema": {api_field: "string"},
                },
            })

        return {
            "endpoints": endpoints,
            "consistency": {
                "fieldMappings": {},
                "roleDefinitions": [r.id for r in design_doc.roles],
                "authMechanisms": ["JWT"]
            }
        }

    @staticmethod
    def generate_ui_schema(design_doc) -> Dict:
        """Generate UI schema from design"""
        pages = []

        # Generate pages for key workflows
        page_map = {
            "user_signup": {"id": "signup", "path": "/signup", "name": "Sign Up"},
            "user_login": {"id": "login", "path": "/login", "name": "Login"},
            "manage_contacts": {"id": "contacts", "path": "/contacts", "name": "Contacts"},
            "admin_analytics": {"id": "analytics", "path": "/analytics", "name": "Analytics"},
            "premium_upgrade": {"id": "upgrade", "path": "/upgrade", "name": "Upgrade"}
        }

        for workflow in design_doc.workflows:
            if workflow.id in page_map:
                page_info = page_map[workflow.id]
                page = {
                    "id": page_info["id"],
                    "path": page_info["path"],
                    "name": page_info["name"],
                    "auth": {
                        "required": len(workflow.role_restrictions) > 0,
                        "roles": workflow.role_restrictions if workflow.role_restrictions else []
                    },
                    "components": SchemaGenerator._generate_components(workflow)
                }
                pages.append(page)

        cross_fields = getattr(design_doc, "cross_layer_fields", None) or []
        if cross_fields:
            components = []
            for fld in cross_fields:
                ui_field = fld.get("ui_field", fld.get("name"))
                components.append({
                    "id": f"field_{ui_field}",
                    "type": "input",
                    "bindings": {"field": ui_field, "dataSource": f"GET /fields/{ui_field}"},
                })
            pages.append({
                "id": "shared_fields",
                "path": "/fields",
                "name": "Shared Fields",
                "auth": {"required": True, "roles": ["user"]},
                "components": components,
            })

        return {
            "pages": pages,
            "consistency": {
                "componentToEndpointMap": {},
                "endpointToFieldMap": {}
            }
        }

    @staticmethod
    def generate_auth_schema(design_doc) -> Dict:
        """Generate auth schema from design"""
        roles_data = []

        for role in design_doc.roles:
            role_entry = {
                "id": role.id,
                "name": role.name,
                "permissions": SchemaGenerator._generate_permissions(role.capabilities)
            }
            roles_data.append(role_entry)

        gating = {
            "premiumFeatures": ["export", "advanced_analytics", "bulk_operations"],
            "requiredPlan": "premium",
        }
        if getattr(design_doc, "minimal_mode", False):
            gating = {"premiumFeatures": [], "requiredPlan": None}

        return {
            "roles": roles_data,
            "permissions": SchemaGenerator._extract_unique_permissions(design_doc),
            "gating": gating,
        }

    # Helper methods

    @staticmethod
    def _entity_from_path(path: str) -> str:
        """Infer entity id from REST path segment."""
        parts = [p for p in path.strip("/").split("/") if p and not p.startswith(":")]
        if not parts:
            return "user"
        segment = parts[0].rstrip("s")
        return segment.replace("-", "_")

    @staticmethod
    def _pluralize(word: str) -> str:
        """Simple pluralization"""
        if word.endswith("y"):
            return word[:-1] + "ies"
        return word + "s"

    @staticmethod
    def _infer_column_type(attr: str) -> str:
        """Infer SQL type from attribute name"""
        if "id" in attr.lower():
            return "UUID"
        elif "email" in attr.lower():
            return "VARCHAR(255)"
        elif "password" in attr.lower():
            return "VARCHAR(255)"
        elif "date" in attr.lower() or attr.endswith("_at"):
            return "TIMESTAMP"
        elif "status" in attr.lower() or attr == "plan" or attr == "role":
            return "VARCHAR(50)"
        elif "count" in attr.lower():
            return "INT"
        else:
            return "VARCHAR(255)"

    @staticmethod
    def _infer_action(method: str) -> str:
        """Infer CRUD action from HTTP method"""
        return {
            "GET": "read",
            "POST": "create",
            "PUT": "update",
            "DELETE": "delete",
            "PATCH": "update"
        }.get(method, "custom")

    @staticmethod
    def _generate_request_schema(method: str, path: str) -> Dict:
        """Generate request schema based on method and path"""
        if method == "POST":
            return {"type": "object", "required": ["name"], "properties": {}}
        elif method == "PUT":
            return {"type": "object", "properties": {}}
        elif method == "GET":
            return {}
        else:
            return {}

    @staticmethod
    def _generate_response_schema(method: str, path: str) -> Dict:
        """Generate response schema"""
        return {
            "id": "string",
            "created_at": "string",
            "updated_at": "string"
        }

    @staticmethod
    def _generate_components(workflow) -> List[Dict]:
        """Generate UI components for workflow"""
        components = []

        if "manage" in workflow.name.lower() or "list" in workflow.name.lower():
            components.append({
                "id": f"{workflow.id}_list",
                "type": "table",
                "title": workflow.name,
                "bindings": {
                    "dataSource": f"GET /{workflow.id.split('_')[0]}s",
                    "fields": ["id", "name"]
                }
            })

        if "view" in workflow.name.lower():
            components.append({
                "id": f"{workflow.id}_chart",
                "type": "dashboard",
                "bindings": {"dataSource": f"GET /{workflow.id.split('_')[0]}s"}
            })

        return components

    @staticmethod
    def _generate_permissions(capabilities: List[str]) -> List[Dict]:
        """Convert capabilities to permissions"""
        permissions = []
        for cap in capabilities:
            resource, action = cap.split("_")[0], "_".join(cap.split("_")[1:])
            permissions.append({
                "resource": resource,
                "action": action
            })
        return permissions

    @staticmethod
    def _extract_unique_permissions(design_doc) -> List[Dict]:
        """Extract all unique permissions"""
        permissions_set = set()
        for role in design_doc.roles:
            for perm_dict in SchemaGenerator._generate_permissions(role.capabilities):
                permissions_set.add(f"{perm_dict['resource']}.{perm_dict['action']}")

        return [
            {"id": p, "description": f"Permission: {p}"}
            for p in sorted(permissions_set)
        ]


# Example usage
if __name__ == "__main__":
    from system_designer import SystemDesignLayer, Entity, UserFlow, Role, BusinessConstraint

    # Create mock design document
    class MockDesign:
        entities = [
            Entity("user", "User", "core", ["id", "email"], [], []),
            Entity("contact", "Contact", "core", ["id", "name"], [{"type": "many-to-one", "target": "user"}], [])
        ]
        workflows = [
            UserFlow("manage_contacts", "Manage Contacts", "access page", ["user"],
                    [{"action": "list"}], ["GET /contacts", "POST /contacts"], ["user"])
        ]
        roles = [
            Role("admin", "Admin", ["full_access"], []),
            Role("user", "User", ["read", "write_own"], [])
        ]
        constraints = []

    design = MockDesign()

    db = SchemaGenerator.generate_database_schema(design)
    api = SchemaGenerator.generate_api_schema(design)
    ui = SchemaGenerator.generate_ui_schema(design)
    auth = SchemaGenerator.generate_auth_schema(design)

    print("Database Schema:")
    print(json.dumps(db, indent=2)[:500])
    print("\n...")
