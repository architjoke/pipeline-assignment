"""
Repair Engine for Multi-Schema System

This module automatically repairs fixable errors identified by the Validation Engine.
Repair strategies:
1. Add missing items (roles, tables, columns)
2. Remove orphaned items
3. Rename/map items to align
4. Update constraints
5. Escalate to user for decision points
"""

import copy
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass
from validation_engine import ValidationError, ErrorType, ErrorSeverity, ErrorLayer


@dataclass
class RepairAction:
    """Represents a single repair action"""
    action_type: str  # add, remove, rename, update
    target: str  # path to item being repaired
    description: str
    affected_paths: List[str]
    changes: Dict[str, Any]


@dataclass
class RepairReport:
    """Report of all repairs applied"""
    repairs_applied: List[RepairAction]
    requires_user_decision: List[Dict]
    unrepaired_errors: List[ValidationError]


class RepairStrategy:
    """Base class for repair strategies"""

    @staticmethod
    def add_default_value(error: ValidationError, schemas: Dict) -> Tuple[bool, Dict, RepairAction]:
        """Add default value for missing required field"""
        # This would be implemented based on the specific error and field
        return False, schemas, None

    @staticmethod
    def add_missing_role(error: ValidationError, schemas: Dict) -> Tuple[bool, Dict, RepairAction]:
        """Add missing role to auth schema"""
        # Extract role name from error message
        parts = error.message.split("'")
        if len(parts) >= 2:
            role_name = parts[1]
        else:
            return False, schemas, None

        auth_schema = copy.deepcopy(schemas.get("auth", {}))
        
        if "roles" not in auth_schema:
            auth_schema["roles"] = []

        # Check if role already exists
        if any(r.get("id") == role_name for r in auth_schema["roles"]):
            return False, schemas, None

        # Create new role
        new_role = {
            "id": role_name,
            "name": role_name.replace("_", " ").title(),
            "permissions": []
        }

        auth_schema["roles"].append(new_role)
        
        updated_schemas = copy.deepcopy(schemas)
        updated_schemas["auth"] = auth_schema

        action = RepairAction(
            action_type="add",
            target=f"auth.roles[{len(auth_schema['roles']) - 1}]",
            description=f"Added missing role: {role_name}",
            affected_paths=[f"auth.roles[{len(auth_schema['roles']) - 1}]"],
            changes={"role": new_role}
        )

        return True, updated_schemas, action

    @staticmethod
    def remove_from_api(error: ValidationError, schemas: Dict) -> Tuple[bool, Dict, RepairAction]:
        """Remove field from API response schema that doesn't exist in DB"""
        # Parse path like "api.endpoints[0].validation.responseSchema.field_name"
        path_parts = error.path.split(".")
        if len(path_parts) < 5:
            return False, schemas, None

        try:
            endpoint_idx = int(path_parts[2].split("[")[1].rstrip("]"))
            field_name = path_parts[-1]
        except (ValueError, IndexError):
            return False, schemas, None

        api_schema = copy.deepcopy(schemas.get("api", {}))
        endpoints = api_schema.get("endpoints", [])

        if endpoint_idx >= len(endpoints):
            return False, schemas, None

        endpoint = endpoints[endpoint_idx]
        validation = endpoint.get("validation", {})
        response_schema = validation.get("responseSchema", {})

        if field_name not in response_schema:
            return False, schemas, None

        # Remove the field
        del response_schema[field_name]

        updated_schemas = copy.deepcopy(schemas)
        updated_schemas["api"] = api_schema

        action = RepairAction(
            action_type="remove",
            target=f"api.endpoints[{endpoint_idx}].validation.responseSchema.{field_name}",
            description=f"Removed field '{field_name}' from API response (not in DB)",
            affected_paths=[error.path],
            changes={"removed_field": field_name}
        )

        return True, updated_schemas, action

    @staticmethod
    def remove_fk(error: ValidationError, schemas: Dict) -> Tuple[bool, Dict, RepairAction]:
        """Remove invalid foreign key"""
        # Parse path like "database.tables[0].columns[1].fk"
        path_parts = error.path.split(".")
        if len(path_parts) < 5:
            return False, schemas, None

        try:
            table_idx = int(path_parts[2].split("[")[1].rstrip("]"))
            col_idx = int(path_parts[4].split("[")[1].rstrip("]"))
        except (ValueError, IndexError):
            return False, schemas, None

        db_schema = copy.deepcopy(schemas.get("database", {}))
        tables = db_schema.get("tables", [])

        if table_idx >= len(tables) or col_idx >= len(tables[table_idx].get("columns", [])):
            return False, schemas, None

        column = tables[table_idx]["columns"][col_idx]
        if "fk" not in column:
            return False, schemas, None

        fk_ref = column["fk"]
        del column["fk"]

        updated_schemas = copy.deepcopy(schemas)
        updated_schemas["database"] = db_schema

        action = RepairAction(
            action_type="remove",
            target=f"database.tables[{table_idx}].columns[{col_idx}].fk",
            description=f"Removed invalid FK reference: {fk_ref}",
            affected_paths=[error.path],
            changes={"removed_fk": fk_ref}
        )

        return True, updated_schemas, action

    @staticmethod
    def add_empty_permissions(error: ValidationError, schemas: Dict) -> Tuple[bool, Dict, RepairAction]:
        """Add empty permissions array to role"""
        path_parts = error.path.split(".")
        if len(path_parts) < 3:
            return False, schemas, None

        try:
            role_idx = int(path_parts[2].split("[")[1].rstrip("]"))
        except (ValueError, IndexError):
            return False, schemas, None

        auth_schema = copy.deepcopy(schemas.get("auth", {}))
        roles = auth_schema.get("roles", [])

        if role_idx >= len(roles):
            return False, schemas, None

        role = roles[role_idx]
        if "permissions" in role:
            return False, schemas, None

        role["permissions"] = []

        updated_schemas = copy.deepcopy(schemas)
        updated_schemas["auth"] = auth_schema

        action = RepairAction(
            action_type="add",
            target=f"auth.roles[{role_idx}].permissions",
            description=f"Added empty permissions array to role '{role.get('id')}'",
            affected_paths=[error.path],
            changes={"permissions": []}
        )

        return True, updated_schemas, action

    @staticmethod
    def infer_type(error: ValidationError, schemas: Dict) -> Tuple[bool, Dict, RepairAction]:
        """Infer type for column from context"""
        # This is a simplified version - in production, would use ML/heuristics
        path_parts = error.path.split(".")
        if len(path_parts) < 5:
            return False, schemas, None

        try:
            table_idx = int(path_parts[2].split("[")[1].rstrip("]"))
            col_idx = int(path_parts[4].split("[")[1].rstrip("]"))
        except (ValueError, IndexError):
            return False, schemas, None

        db_schema = copy.deepcopy(schemas.get("database", {}))
        tables = db_schema.get("tables", [])

        if table_idx >= len(tables) or col_idx >= len(tables[table_idx].get("columns", [])):
            return False, schemas, None

        column = tables[table_idx]["columns"][col_idx]
        col_name = column.get("name", "")

        # Simple heuristic
        inferred_type = "VARCHAR(255)"
        if "id" in col_name.lower():
            inferred_type = "UUID"
        elif "date" in col_name.lower() or "at" in col_name.lower():
            inferred_type = "TIMESTAMP"
        elif "count" in col_name.lower() or "num" in col_name.lower():
            inferred_type = "INT"

        column["type"] = inferred_type

        updated_schemas = copy.deepcopy(schemas)
        updated_schemas["database"] = db_schema

        action = RepairAction(
            action_type="update",
            target=f"database.tables[{table_idx}].columns[{col_idx}].type",
            description=f"Inferred type for column '{col_name}': {inferred_type}",
            affected_paths=[error.path],
            changes={"type": inferred_type}
        )

        return True, updated_schemas, action


class RepairEngine:
    """Main repair orchestrator"""

    REPAIR_STRATEGIES = {
        "add_missing_role": RepairStrategy.add_missing_role,
        "remove_from_api": RepairStrategy.remove_from_api,
        "remove_fk": RepairStrategy.remove_fk,
        "add_empty_permissions": RepairStrategy.add_empty_permissions,
        "infer_type": RepairStrategy.infer_type,
        "add_default_value": RepairStrategy.add_default_value,
    }

    @staticmethod
    def repair_errors(errors: List[ValidationError], schemas: Dict) -> RepairReport:
        """Attempt to repair fixable errors"""
        repairs_applied = []
        requires_user_decision = []
        unrepaired_errors = []

        current_schemas = copy.deepcopy(schemas)

        for error in errors:
            if not error.repairable:
                unrepaired_errors.append(error)
                continue

            strategy_name = error.repair_strategy
            if strategy_name not in RepairEngine.REPAIR_STRATEGIES:
                unrepaired_errors.append(error)
                continue

            strategy_fn = RepairEngine.REPAIR_STRATEGIES[strategy_name]
            success, updated_schemas, action = strategy_fn(error, current_schemas)

            if success and action:
                repairs_applied.append(action)
                current_schemas = updated_schemas
            else:
                # If auto-repair failed, escalate to user
                requires_user_decision.append({
                    "error": error.to_dict(),
                    "strategy_attempted": strategy_name,
                    "reason": "Could not auto-apply repair",
                    "options": RepairEngine.generate_options(error, schemas)
                })

        return RepairReport(
            repairs_applied=repairs_applied,
            requires_user_decision=requires_user_decision,
            unrepaired_errors=unrepaired_errors
        )

    @staticmethod
    def generate_options(error: ValidationError, schemas: Dict) -> List[str]:
        """Generate resolution options for user decision"""
        options = []

        if error.error_type == ErrorType.CONSISTENCY:
            if "not in DB" in error.message:
                options = [
                    "Remove field from API",
                    "Add field to database"
                ]
            elif "not defined" in error.message:
                options = [
                    "Add missing role/entity",
                    "Update reference to existing role/entity",
                    "Remove this reference"
                ]
        elif error.error_type == ErrorType.SCHEMA:
            options = [
                "Add missing field with default value",
                "Skip this validation",
                "Manually provide value"
            ]

        return options


class SmartRepairEngine(RepairEngine):
    """Enhanced repair engine with intelligence"""

    @staticmethod
    def suggest_repair(error: ValidationError, schemas: Dict, confidence_threshold: float = 0.7) -> Dict:
        """Suggest a repair with confidence score"""
        
        if error.repair_strategy == "add_missing_role":
            # Extract role name from error
            parts = error.message.split("'")
            if len(parts) >= 2:
                role_name = parts[1]
                # Check if similar role exists (typo detection)
                auth_schema = schemas.get("auth", {})
                existing_roles = {r.get("id") for r in auth_schema.get("roles", [])}
                
                # Simple similarity check
                for existing in existing_roles:
                    if similarity_score(role_name, existing) > 0.8:
                        return {
                            "suggestion": f"Did you mean '{existing}'?",
                            "confidence": 0.9,
                            "type": "typo_correction"
                        }

        return {
            "suggestion": f"Auto-repair: {error.repair_strategy}",
            "confidence": confidence_threshold,
            "type": "auto_repair"
        }


def similarity_score(s1: str, s2: str) -> float:
    """Calculate string similarity (simplified Levenshtein-like)"""
    if s1 == s2:
        return 1.0
    
    s1 = s1.lower()
    s2 = s2.lower()
    
    # Simple character overlap ratio
    overlap = sum(1 for c1, c2 in zip(s1, s2) if c1 == c2)
    return overlap / max(len(s1), len(s2))


# Example usage
if __name__ == "__main__":
    from validation_engine import ValidationEngine

    # Sample schemas
    schemas = {
        "database": {
            "tables": [
                {
                    "name": "users",
                    "columns": [
                        {"name": "id", "type": "UUID", "pk": True},
                        {"name": "email", "type": "VARCHAR(255)"}
                    ]
                }
            ]
        },
        "api": {
            "endpoints": [
                {
                    "path": "/users",
                    "method": "GET",
                    "entity": "users",
                    "auth": {"required": True, "roles": ["admin"]},
                    "validation": {
                        "responseSchema": {"id": "string", "email": "string"}
                    }
                }
            ]
        },
        "ui": {
            "pages": [
                {
                    "id": "users_page",
                    "path": "/users",
                    "auth": {"required": True, "roles": ["admin"]},
                    "components": []
                }
            ]
        },
        "auth": {
            "roles": []  # Missing admin role
        }
    }

    # Validate
    result = ValidationEngine.validate_all(
        schemas["database"],
        schemas["api"],
        schemas["ui"],
        schemas["auth"]
    )

    print(f"Validation result: {result.valid}")
    print(f"Total errors: {len(result.errors)}")

    # Repair
    repair_report = RepairEngine.repair_errors(result.errors, schemas)
    print(f"\nRepairs applied: {len(repair_report.repairs_applied)}")
    for repair in repair_report.repairs_applied:
        print(f"  - {repair.description}")

    print(f"\nUser decisions needed: {len(repair_report.requires_user_decision)}")
    print(f"Unrepaired errors: {len(repair_report.unrepaired_errors)}")
