# 18 - API Specification

## 1. Overview
The BizCrew AI backend exposes RESTful endpoints for business operators to submit goals, review generated plans, grant cryptographic approvals, and monitor execution progress.

## 2. API Security & Tenant Context
- Authenticated requests must carry a valid bearer token identifying the tenant and operator.
- The `business_id` is extracted strictly from the verified authentication context.

## 3. High-Level Endpoint Categories
- **Goals & Workflows:**
  - `POST /api/v1/goals`: Submit high-level business goal.
  - `GET /api/v1/workflows/{id}`: Poll workflow DAG status, task progression, and checkpoints.
- **Approvals:**
  - `GET /api/v1/workflows/{id}/approvals`: Retrieve pending approval requests with bound content hashes and diffs.
  - `POST /api/v1/workflows/{id}/approvals/{taskId}/decision`: Submit cryptographically bound approval or rejection decision.
- **Audit & Verification:**
  - `GET /api/v1/workflows/{id}/audit`: Fetch immutable audit trail for a workflow.
  - `GET /api/v1/workflows/{id}/verification`: Retrieve independent verification outcome reports.

## 4. Detailed Endpoint Schemas & OpenAPI Spec
```text
[WAITING FOR APPROVED SPECIFICATION]
OpenAPI / Swagger 3.0 specification and request/response payloads will be formally specified in the API design phase.
```
