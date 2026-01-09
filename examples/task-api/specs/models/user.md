# User Model Specification

> Spec ID: `MODEL-001`
> Version: 1.0.0
> Status: Approved

## Overview

The User model represents a registered user in the system.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | User must have a unique email | Must |
| REQ-002 | User must have a valid password (min 8 chars) | Must |
| REQ-003 | User email must be validated format | Must |
| REQ-004 | User can have optional display name | Should |

## Schema

```typescript
interface User {
  id: string;           // UUID, auto-generated
  email: string;        // Unique, valid email format
  passwordHash: string; // Hashed password, never exposed
  displayName?: string; // Optional, 1-100 chars
  createdAt: Date;
  updatedAt: Date;
}
```

## Validation Rules

### VAL-001: Email Format
- **Field**: email
- **Rule**: Must be valid email format (RFC 5322)
- **Error**: "Invalid email format"
- **Example Valid**: "user@example.com"
- **Example Invalid**: "not-an-email"

### VAL-002: Password Strength
- **Field**: password
- **Rule**: Minimum 8 characters, at least 1 number
- **Error**: "Password must be at least 8 characters with 1 number"
- **Example Valid**: "password123"
- **Example Invalid**: "short"

## Examples

### Valid User

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "displayName": "John Doe",
  "createdAt": "2025-01-09T10:00:00Z",
  "updatedAt": "2025-01-09T10:00:00Z"
}
```

## Acceptance Criteria

- [x] REQ-001: Email uniqueness enforced
- [x] REQ-002: Password validation implemented
- [x] REQ-003: Email format validation
- [x] REQ-004: Optional display name supported
