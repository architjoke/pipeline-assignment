"""
Validation Engine for Multi-Schema System

This module validates:
1. Syntax (valid JSON, structure conformance)
2. Within-layer consistency (each layer's internal rules)
3. Cross-layer consistency (relationships between layers)
4. Logic validation (workflows, permissions, state transitions)
"""

import json
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import re


class ErrorType(Enum):
    SYNTAX = "syntax"
    SCHEMA = "schema"
    CONSISTENCY = "consistency"
    LOGIC = "logic"


class ErrorSeverity(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ErrorLayer(Enum):
    DATABASE = "database"
    API = "api"
    UI = "ui"
    AUTH = "auth"
    CROSS_LAYER = "cross_layer"
    BUSINESS = "business"


@dataclass
class ValidationError:
    """Represents a single validation error"""
    error_type: ErrorType
    layer: ErrorLayer
    severity: ErrorSeverity
    message: str
    path: str
    repairable: bool = False
    repair_strategy: str = None

    def to_dict(self) -> Dict:
        return {
            "type": self.error_type.value,
            "layer": self.layer.value,
            "severity": self.severity.value,
            "message": self.message,
            "path": self.path,
            "repairable": self.repairable,
            "repair_strategy": self.repair_strategy
        }


@dataclass
class ValidationResult:
    """Result of schema validation"""
    valid: bool
    errors: List[ValidationError]
    warnings: List[str]
    consistency_issues: List[Dict]


class SyntaxValidator:
    """Validates JSON syntax and structure conformance"""

    @staticmethod
    def validate_json(obj: Any) -> List[ValidationError]:
        """Check if object is valid JSON"""
        errors = []
        try:
            json.dumps(obj)
        except (TypeError, ValueError) as e:
            errors.append(ValidationError(
                error_type=ErrorType.SYNTAX,
                layer=ErrorLayer.DATABASE,
                severity=ErrorSeverity.CRITICAL,
                message=f"Invalid JSON: {str(e)}",
                path="root"
            ))
        return errors

    @staticmethod
    def validate_required_fields(obj: Dict, required_fields: List[str], 
                                 path: str, layer: ErrorLayer) -> List[ValidationError]:
        """Check if all required fields are present"""
        errors = []
        for field in required_fields:
            if field not in obj:
                errors.append(ValidationError(
                    error_type=ErrorType.SYNTAX,
                    layer=layer,
                    severity=ErrorSeverity.CRITICAL,
                    message=f"Missing required field: {field}",
                    path=f"{path}.{field}",
                    repairable=True,
                    repair_strategy="add_default_value"
                ))
        return errors

    @staticmethod
    def validate_field_types(obj: Dict, field_type_map: Dict[str, type],
                            path: str, layer: ErrorLayer) -> List[ValidationError]:
        """Validate field types"""
        errors = []
        for field, expected_type in field_type_map.items():
            if field in obj:
                if not isinstance(obj[field], expected_type):
                    errors.append(ValidationError(
                        error_type=ErrorType.SYNTAX,
                        layer=layer,
                        severity=ErrorSeverity.CRITICAL,
                        message=f"Field '{field}' has wrong type. Expected {expected_type}, got {type(obj[field])}",
                        path=f"{path}.{field}"
                    ))
        return errors


class DatabaseValidator:
    """Validates database schema"""

    @staticmethod
    def validate_tables(db_schema: Dict) -> List[ValidationError]:
        """Validate all tables in database schema"""
        errors = []

        if "tables" not in db_schema:
            return [ValidationError(
                error_type=ErrorType.SCHEMA,
                layer=ErrorLayer.DATABASE,
                severity=ErrorSeverity.CRITICAL,
                message="Missing 'tables' in database schema",
                path="database.tables"
            )]

        tables = db_schema.get("tables", [])
        table_names = set()

        for idx, table in enumerate(tables):
            path = f"database.tables[{idx}]"

            # Check table has name and columns
            if "name" not in table:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.DATABASE,
                    severity=ErrorSeverity.HIGH,
                    message="Table missing 'name'",
                    path=f"{path}.name"
                ))
                continue

            table_name = table["name"]
            if table_name in table_names:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.DATABASE,
                    severity=ErrorSeverity.HIGH,
                    message=f"Duplicate table name: {table_name}",
                    path=f"{path}.name"
                ))
            table_names.add(table_name)

            # Validate columns
            if "columns" not in table:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.DATABASE,
                    severity=ErrorSeverity.CRITICAL,
                    message=f"Table '{table_name}' missing columns",
                    path=f"{path}.columns"
                ))
                continue

            # Check for primary key
            has_pk = any(col.get("pk", False) for col in table["columns"])
            if not has_pk:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.DATABASE,
                    severity=ErrorSeverity.HIGH,
                    message=f"Table '{table_name}' has no primary key",
                    path=f"{path}.columns"
                ))

            # Validate columns
            column_names = set()
            for col_idx, column in enumerate(table["columns"]):
                col_path = f"{path}.columns[{col_idx}]"

                if "name" not in column:
                    errors.append(ValidationError(
                        error_type=ErrorType.SCHEMA,
                        layer=ErrorLayer.DATABASE,
                        severity=ErrorSeverity.HIGH,
                        message="Column missing 'name'",
                        path=f"{col_path}.name"
                    ))
                    continue

                col_name = column["name"]
                if col_name in column_names:
                    errors.append(ValidationError(
                        error_type=ErrorType.SCHEMA,
                        layer=ErrorLayer.DATABASE,
                        severity=ErrorSeverity.HIGH,
                        message=f"Duplicate column name: {col_name}",
                        path=f"{col_path}.name"
                    ))
                column_names.add(col_name)

                if "type" not in column:
                    errors.append(ValidationError(
                        error_type=ErrorType.SCHEMA,
                        layer=ErrorLayer.DATABASE,
                        severity=ErrorSeverity.HIGH,
                        message=f"Column '{col_name}' missing type",
                        path=f"{col_path}.type",
                        repairable=True,
                        repair_strategy="infer_type"
                    ))

                # Check FK references
                if column.get("fk"):
                    fk_parts = column["fk"].split(".")
                    if len(fk_parts) != 2:
                        errors.append(ValidationError(
                            error_type=ErrorType.SCHEMA,
                            layer=ErrorLayer.DATABASE,
                            severity=ErrorSeverity.HIGH,
                            message=f"Invalid FK reference: {column['fk']}",
                            path=f"{col_path}.fk"
                        ))

        return errors

    @staticmethod
    def validate_foreign_keys(db_schema: Dict) -> List[ValidationError]:
        """Validate that all FK references point to valid tables"""
        errors = []
        tables = db_schema.get("tables", {})
        table_names = {t["name"] for t in tables if "name" in t}

        for table_idx, table in enumerate(tables):
            if "name" not in table:
                continue

            for col_idx, column in enumerate(table.get("columns", [])):
                if column.get("fk"):
                    fk_table, fk_col = column["fk"].split(".")
                    if fk_table not in table_names:
                        errors.append(ValidationError(
                            error_type=ErrorType.CONSISTENCY,
                            layer=ErrorLayer.DATABASE,
                            severity=ErrorSeverity.HIGH,
                            message=f"FK references undefined table: {fk_table}",
                            path=f"database.tables[{table_idx}].columns[{col_idx}].fk",
                            repairable=True,
                            repair_strategy="remove_fk"
                        ))

        return errors


class APIValidator:
    """Validates API schema"""

    @staticmethod
    def validate_endpoints(api_schema: Dict) -> List[ValidationError]:
        """Validate all endpoints in API schema"""
        errors = []

        if "endpoints" not in api_schema:
            return [ValidationError(
                error_type=ErrorType.SCHEMA,
                layer=ErrorLayer.API,
                severity=ErrorSeverity.CRITICAL,
                message="Missing 'endpoints' in API schema",
                path="api.endpoints"
            )]

        endpoints = api_schema.get("endpoints", [])
        seen_routes = set()

        for idx, endpoint in enumerate(endpoints):
            path_obj = f"api.endpoints[{idx}]"

            # Check required fields
            required_fields = ["path", "method", "auth"]
            for field in required_fields:
                if field not in endpoint:
                    errors.append(ValidationError(
                        error_type=ErrorType.SCHEMA,
                        layer=ErrorLayer.API,
                        severity=ErrorSeverity.HIGH,
                        message=f"Endpoint missing '{field}'",
                        path=f"{path_obj}.{field}"
                    ))

            # Check valid HTTP method
            if "method" in endpoint:
                valid_methods = ["GET", "POST", "PUT", "DELETE", "PATCH"]
                if endpoint["method"] not in valid_methods:
                    errors.append(ValidationError(
                        error_type=ErrorType.SCHEMA,
                        layer=ErrorLayer.API,
                        severity=ErrorSeverity.HIGH,
                        message=f"Invalid HTTP method: {endpoint['method']}",
                        path=f"{path_obj}.method"
                    ))

            # Check for duplicate routes
            if "path" in endpoint and "method" in endpoint:
                route = f"{endpoint['method']} {endpoint['path']}"
                if route in seen_routes:
                    errors.append(ValidationError(
                        error_type=ErrorType.SCHEMA,
                        layer=ErrorLayer.API,
                        severity=ErrorSeverity.HIGH,
                        message=f"Duplicate endpoint: {route}",
                        path=f"{path_obj}.path"
                    ))
                seen_routes.add(route)

        return errors


class UIValidator:
    """Validates UI schema"""

    @staticmethod
    def validate_pages(ui_schema: Dict) -> List[ValidationError]:
        """Validate all pages in UI schema"""
        errors = []

        if "pages" not in ui_schema:
            return [ValidationError(
                error_type=ErrorType.SCHEMA,
                layer=ErrorLayer.UI,
                severity=ErrorSeverity.CRITICAL,
                message="Missing 'pages' in UI schema",
                path="ui.pages"
            )]

        pages = ui_schema.get("pages", [])
        page_ids = set()

        for idx, page in enumerate(pages):
            path_obj = f"ui.pages[{idx}]"

            # Check required fields
            if "id" not in page:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.UI,
                    severity=ErrorSeverity.HIGH,
                    message="Page missing 'id'",
                    path=f"{path_obj}.id"
                ))
                continue

            page_id = page["id"]
            if page_id in page_ids:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.UI,
                    severity=ErrorSeverity.HIGH,
                    message=f"Duplicate page id: {page_id}",
                    path=f"{path_obj}.id"
                ))
            page_ids.add(page_id)

            # Validate components
            components = page.get("components", [])
            component_ids = set()

            for comp_idx, component in enumerate(components):
                comp_path = f"{path_obj}.components[{comp_idx}]"

                if "id" not in component:
                    errors.append(ValidationError(
                        error_type=ErrorType.SCHEMA,
                        layer=ErrorLayer.UI,
                        severity=ErrorSeverity.MEDIUM,
                        message="Component missing 'id'",
                        path=f"{comp_path}.id"
                    ))
                    continue

                comp_id = component["id"]
                if comp_id in component_ids:
                    errors.append(ValidationError(
                        error_type=ErrorType.SCHEMA,
                        layer=ErrorLayer.UI,
                        severity=ErrorSeverity.MEDIUM,
                        message=f"Duplicate component id in page: {comp_id}",
                        path=f"{comp_path}.id"
                    ))
                component_ids.add(comp_id)

                # Check component type
                if "type" in component:
                    valid_types = ["form", "table", "detail", "list", "dashboard", "custom", "button"]
                    if component["type"] not in valid_types:
                        errors.append(ValidationError(
                            error_type=ErrorType.SCHEMA,
                            layer=ErrorLayer.UI,
                            severity=ErrorSeverity.MEDIUM,
                            message=f"Invalid component type: {component['type']}",
                            path=f"{comp_path}.type"
                        ))

        return errors


class AuthValidator:
    """Validates auth schema"""

    @staticmethod
    def validate_roles(auth_schema: Dict) -> List[ValidationError]:
        """Validate all roles in auth schema"""
        errors = []

        if "roles" not in auth_schema:
            return [ValidationError(
                error_type=ErrorType.SCHEMA,
                layer=ErrorLayer.AUTH,
                severity=ErrorSeverity.CRITICAL,
                message="Missing 'roles' in auth schema",
                path="auth.roles"
            )]

        roles = auth_schema.get("roles", [])
        role_ids = set()

        for idx, role in enumerate(roles):
            path_obj = f"auth.roles[{idx}]"

            # Check required fields
            if "id" not in role:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.AUTH,
                    severity=ErrorSeverity.HIGH,
                    message="Role missing 'id'",
                    path=f"{path_obj}.id"
                ))
                continue

            role_id = role["id"]
            if role_id in role_ids:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.AUTH,
                    severity=ErrorSeverity.HIGH,
                    message=f"Duplicate role id: {role_id}",
                    path=f"{path_obj}.id"
                ))
            role_ids.add(role_id)

            # Check permissions
            if "permissions" not in role:
                errors.append(ValidationError(
                    error_type=ErrorType.SCHEMA,
                    layer=ErrorLayer.AUTH,
                    severity=ErrorSeverity.MEDIUM,
                    message=f"Role '{role_id}' missing permissions",
                    path=f"{path_obj}.permissions",
                    repairable=True,
                    repair_strategy="add_empty_permissions"
                ))

        return errors


class CrossLayerValidator:
    """Validates consistency across multiple layers"""

    @staticmethod
    def validate_api_db_consistency(api_schema: Dict, db_schema: Dict) -> List[ValidationError]:
        """Validate that API fields exist in DB"""
        errors = []

        # Build DB field map: table_name -> column_names
        db_tables = db_schema.get("tables", {})
        db_fields = {}
        for table in db_tables:
            table_name = table.get("name")
            if table_name:
                columns = {col.get("name") for col in table.get("columns", []) if col.get("name")}
                db_fields[table_name] = columns

        # Check each API endpoint
        endpoints = api_schema.get("endpoints", [])
        for idx, endpoint in enumerate(endpoints):
            path_obj = f"api.endpoints[{idx}]"

            # Check response schema
            if "validation" in endpoint and "responseSchema" in endpoint["validation"]:
                response_schema = endpoint["validation"]["responseSchema"]
                entity = endpoint.get("entity")

                if entity and entity in db_fields:
                    response_fields = set(response_schema.keys()) if isinstance(response_schema, dict) else set()
                    db_columns = db_fields[entity]

                    for field in response_fields:
                        if field not in db_columns:
                            errors.append(ValidationError(
                                error_type=ErrorType.CONSISTENCY,
                                layer=ErrorLayer.CROSS_LAYER,
                                severity=ErrorSeverity.HIGH,
                                message=f"API response field '{field}' not in DB table '{entity}'",
                                path=f"{path_obj}.validation.responseSchema.{field}",
                                repairable=True,
                                repair_strategy="remove_from_api"
                            ))

        return errors

    @staticmethod
    def validate_auth_api_consistency(auth_schema: Dict, api_schema: Dict) -> List[ValidationError]:
        """Validate that endpoint auth roles exist"""
        errors = []

        # Build role set
        roles = auth_schema.get("roles", [])
        defined_roles = {role.get("id") for role in roles if role.get("id")}

        # Check each endpoint
        endpoints = api_schema.get("endpoints", [])
        for idx, endpoint in enumerate(endpoints):
            path_obj = f"api.endpoints[{idx}]"
            auth_info = endpoint.get("auth", {})
            required_roles = auth_info.get("roles", [])

            for role in required_roles:
                if role not in defined_roles:
                    errors.append(ValidationError(
                        error_type=ErrorType.CONSISTENCY,
                        layer=ErrorLayer.CROSS_LAYER,
                        severity=ErrorSeverity.HIGH,
                        message=f"Endpoint requires role '{role}' but role not defined",
                        path=f"{path_obj}.auth.roles",
                        repairable=True,
                        repair_strategy="add_missing_role"
                    ))

        return errors

    @staticmethod
    def validate_auth_ui_consistency(auth_schema: Dict, ui_schema: Dict) -> List[ValidationError]:
        """Validate that page auth roles exist"""
        errors = []

        # Build role set
        roles = auth_schema.get("roles", [])
        defined_roles = {role.get("id") for role in roles if role.get("id")}

        # Check each page
        pages = ui_schema.get("pages", [])
        for page_idx, page in enumerate(pages):
            path_obj = f"ui.pages[{page_idx}]"
            auth_info = page.get("auth", {})
            required_roles = auth_info.get("roles", [])

            for role in required_roles:
                if role not in defined_roles:
                    errors.append(ValidationError(
                        error_type=ErrorType.CONSISTENCY,
                        layer=ErrorLayer.CROSS_LAYER,
                        severity=ErrorSeverity.HIGH,
                        message=f"Page requires role '{role}' but role not defined",
                        path=f"{path_obj}.auth.roles",
                        repairable=True,
                        repair_strategy="add_missing_role"
                    ))

        return errors

    @staticmethod
    def validate_ui_api_consistency(ui_schema: Dict, api_schema: Dict) -> List[ValidationError]:
        """Validate that UI bindings reference valid endpoints"""
        errors = []

        # Build endpoint map
        endpoints = api_schema.get("endpoints", [])
        api_routes = {f"{e.get('method')} {e.get('path')}": e for e in endpoints 
                     if e.get("method") and e.get("path")}

        # Check each UI component
        pages = ui_schema.get("pages", [])
        for page_idx, page in enumerate(pages):
            components = page.get("components", [])
            for comp_idx, component in enumerate(components):
                comp_path = f"ui.pages[{page_idx}].components[{comp_idx}]"
                bindings = component.get("bindings", {})

                # Check dataSource
                if "dataSource" in bindings:
                    source = bindings["dataSource"]
                    # Parse "GET /contacts" format
                    if not any(source.startswith(method) for method in ["GET", "POST", "PUT", "DELETE", "PATCH"]):
                        errors.append(ValidationError(
                            error_type=ErrorType.CONSISTENCY,
                            layer=ErrorLayer.CROSS_LAYER,
                            severity=ErrorSeverity.MEDIUM,
                            message=f"Invalid dataSource format: {source}",
                            path=f"{comp_path}.bindings.dataSource"
                        ))

        return errors


class ValidationEngine:
    """Main validation orchestrator"""

    @staticmethod
    def validate_all(db_schema: Dict, api_schema: Dict, ui_schema: Dict, 
                    auth_schema: Dict) -> ValidationResult:
        """Perform comprehensive validation on all schemas"""
        all_errors = []
        warnings = []
        consistency_issues = []

        # Step 1: Syntax validation
        all_errors.extend(SyntaxValidator.validate_json(db_schema))
        all_errors.extend(SyntaxValidator.validate_json(api_schema))
        all_errors.extend(SyntaxValidator.validate_json(ui_schema))
        all_errors.extend(SyntaxValidator.validate_json(auth_schema))

        # Step 2: Layer-specific validation
        all_errors.extend(DatabaseValidator.validate_tables(db_schema))
        all_errors.extend(DatabaseValidator.validate_foreign_keys(db_schema))

        all_errors.extend(APIValidator.validate_endpoints(api_schema))

        all_errors.extend(UIValidator.validate_pages(ui_schema))

        all_errors.extend(AuthValidator.validate_roles(auth_schema))

        # Step 3: Cross-layer validation
        all_errors.extend(CrossLayerValidator.validate_api_db_consistency(api_schema, db_schema))
        all_errors.extend(CrossLayerValidator.validate_auth_api_consistency(auth_schema, api_schema))
        all_errors.extend(CrossLayerValidator.validate_auth_ui_consistency(auth_schema, ui_schema))
        all_errors.extend(CrossLayerValidator.validate_ui_api_consistency(ui_schema, api_schema))

        # Determine if valid
        critical_errors = [e for e in all_errors if e.severity == ErrorSeverity.CRITICAL]
        is_valid = len(critical_errors) == 0

        return ValidationResult(
            valid=is_valid,
            errors=all_errors,
            warnings=warnings,
            consistency_issues=consistency_issues
        )


# Example usage
if __name__ == "__main__":
    # Sample schemas for testing
    sample_db = {
        "tables": [
            {
                "name": "users",
                "columns": [
                    {"name": "id", "type": "UUID", "pk": True},
                    {"name": "email", "type": "VARCHAR", "unique": True}
                ]
            }
        ]
    }

    sample_api = {
        "endpoints": [
            {
                "path": "/users",
                "method": "GET",
                "entity": "users",
                "auth": {"required": True, "roles": ["admin"]}
            }
        ]
    }

    sample_ui = {
        "pages": [
            {
                "id": "users",
                "path": "/users",
                "auth": {"required": True, "roles": ["admin"]},
                "components": [
                    {"id": "table", "type": "table", "bindings": {"dataSource": "GET /users"}}
                ]
            }
        ]
    }

    sample_auth = {
        "roles": [
            {
                "id": "admin",
                "permissions": [{"resource": "users", "action": "read"}]
            }
        ]
    }

    result = ValidationEngine.validate_all(sample_db, sample_api, sample_ui, sample_auth)
    print(f"Valid: {result.valid}")
    print(f"Errors: {len(result.errors)}")
    for error in result.errors:
        print(f"  - [{error.severity.value}] {error.message} ({error.path})")
