# {{MODEL_NAME}} Model Specification

> Spec ID: `MODEL-{{MODEL_ID}}`
> Version: 1.0.0
> Last Updated: {{DATE}}
> Status: Draft | Review | Approved

## Overview

Brief description of what this model represents and its purpose in the system.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | {{MODEL_NAME}} must have a unique identifier | Must |
| REQ-002 | | Must |
| REQ-003 | | Should |

## Schema

```typescript
interface {{MODEL_NAME}} {
  // Required fields
  id: string;           // UUID, auto-generated
  createdAt: Date;      // Auto-generated on create
  updatedAt: Date;      // Auto-updated on modify

  // Domain fields
  // Add your fields here
}
```

### Field Definitions

| Field | Type | Required | Default | Constraints |
|-------|------|----------|---------|-------------|
| id | string (UUID) | Yes | auto | Unique, immutable |
| createdAt | ISO 8601 | Yes | auto | Immutable |
| updatedAt | ISO 8601 | Yes | auto | Updates on change |

## Validation Rules

### VAL-001: {{Rule Name}}
- **Field**: fieldName
- **Rule**: Description of validation
- **Error**: Error message if validation fails
- **Example Valid**: `"valid value"`
- **Example Invalid**: `"invalid value"`

### VAL-002: {{Rule Name}}
- **Field**:
- **Rule**:
- **Error**:
- **Example Valid**:
- **Example Invalid**:

## State Transitions (if applicable)

```
[Initial] --create--> [State1] --action--> [State2] --action--> [Final]
```

| From State | To State | Trigger | Conditions |
|------------|----------|---------|------------|
| - | draft | create | Valid data |
| draft | active | activate | All required fields |

## Relationships

| Related Model | Relationship | Description |
|---------------|--------------|-------------|
| | one-to-many | |
| | many-to-one | |

## Examples

### Valid {{MODEL_NAME}}

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "createdAt": "2025-01-09T10:00:00Z",
  "updatedAt": "2025-01-09T10:00:00Z"
}
```

### Invalid {{MODEL_NAME}} (with errors)

```json
{
  "id": "",  // Error: ID cannot be empty
}
```

## Acceptance Criteria

- [ ] All REQ-* requirements have corresponding tests
- [ ] All VAL-* validation rules are implemented
- [ ] Schema matches TypeScript interface
- [ ] Examples are valid/invalid as documented
- [ ] State transitions are enforced (if applicable)

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | {{DATE}} | | Initial spec |
