# {{RESOURCE_NAME}} API Specification

> Spec ID: `API-{{API_ID}}`
> Version: 1.0.0
> Last Updated: {{DATE}}
> Status: Draft | Review | Approved

## Overview

RESTful API endpoints for managing {{RESOURCE_NAME}} resources.

## Base URL

```
/api/v1/{{resource_path}}
```

## Authentication

| Endpoint Pattern | Auth Required | Roles |
|------------------|---------------|-------|
| GET /{{resource_path}} | Yes/No | user, admin |
| POST /{{resource_path}} | Yes | admin |

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | All endpoints return JSON | Must |
| REQ-002 | All endpoints validate input | Must |
| REQ-003 | Pagination on list endpoints | Must |
| REQ-004 | | Should |

---

## Endpoints

### GET /api/v1/{{resource_path}}

List all {{RESOURCE_NAME}} with optional filtering and pagination.

#### Request

**Query Parameters:**

| Param | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| limit | integer | No | 20 | Max items (1-100) |
| offset | integer | No | 0 | Pagination offset |
| sort | string | No | createdAt | Sort field |
| order | string | No | desc | asc or desc |

**Headers:**

| Header | Required | Description |
|--------|----------|-------------|
| Authorization | Yes/No | Bearer token |

#### Response

**200 OK:**

```json
{
  "data": [
    {
      "id": "uuid",
      // resource fields
    }
  ],
  "meta": {
    "total": 100,
    "limit": 20,
    "offset": 0,
    "hasMore": true
  }
}
```

**400 Bad Request:**

```json
{
  "error": {
    "code": "INVALID_QUERY_PARAM",
    "message": "limit must be between 1 and 100",
    "field": "limit"
  }
}
```

---

### GET /api/v1/{{resource_path}}/:id

Get a single {{RESOURCE_NAME}} by ID.

#### Request

**Path Parameters:**

| Param | Type | Description |
|-------|------|-------------|
| id | UUID | Resource ID |

#### Response

**200 OK:**

```json
{
  "data": {
    "id": "uuid",
    // resource fields
  }
}
```

**404 Not Found:**

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "{{RESOURCE_NAME}} not found",
    "resourceId": "uuid"
  }
}
```

---

### POST /api/v1/{{resource_path}}

Create a new {{RESOURCE_NAME}}.

#### Request

**Body:**

```json
{
  // required and optional fields
}
```

**Validation:**

| Field | Rules |
|-------|-------|
| field1 | Required, min 1 char, max 100 chars |
| field2 | Optional, valid email format |

#### Response

**201 Created:**

```json
{
  "data": {
    "id": "uuid",
    // created resource
  }
}
```

**400 Bad Request:**

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Validation failed",
    "details": [
      {
        "field": "field1",
        "message": "field1 is required",
        "code": "REQUIRED"
      }
    ]
  }
}
```

---

### PUT /api/v1/{{resource_path}}/:id

Update an existing {{RESOURCE_NAME}} (full replacement).

#### Request

**Path Parameters:**

| Param | Type | Description |
|-------|------|-------------|
| id | UUID | Resource ID |

**Body:** Same as POST (all fields required)

#### Response

**200 OK:** Updated resource
**400 Bad Request:** Validation error
**404 Not Found:** Resource not found

---

### PATCH /api/v1/{{resource_path}}/:id

Partially update an existing {{RESOURCE_NAME}}.

#### Request

**Path Parameters:**

| Param | Type | Description |
|-------|------|-------------|
| id | UUID | Resource ID |

**Body:** Any subset of fields

#### Response

**200 OK:** Updated resource
**400 Bad Request:** Validation error
**404 Not Found:** Resource not found

---

### DELETE /api/v1/{{resource_path}}/:id

Delete a {{RESOURCE_NAME}}.

#### Request

**Path Parameters:**

| Param | Type | Description |
|-------|------|-------------|
| id | UUID | Resource ID |

#### Response

**204 No Content:** Successfully deleted
**404 Not Found:** Resource not found

---

## Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| VALIDATION_ERROR | 400 | Input validation failed |
| INVALID_QUERY_PARAM | 400 | Invalid query parameter |
| UNAUTHORIZED | 401 | Missing or invalid auth |
| FORBIDDEN | 403 | Insufficient permissions |
| NOT_FOUND | 404 | Resource not found |
| CONFLICT | 409 | Resource conflict |
| INTERNAL_ERROR | 500 | Server error |

## Rate Limiting

| Endpoint | Limit | Window |
|----------|-------|--------|
| All | 100 | 1 minute |
| POST | 10 | 1 minute |

## Acceptance Criteria

- [ ] All endpoints return correct status codes
- [ ] All endpoints validate input
- [ ] All error responses follow standard format
- [ ] Pagination works correctly
- [ ] Rate limiting is enforced
- [ ] Authentication is enforced where required

## Changelog

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | {{DATE}} | | Initial spec |
