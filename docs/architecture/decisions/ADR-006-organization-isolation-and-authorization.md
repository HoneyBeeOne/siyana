# ADR-006: Multi-Tenant Organization Isolation and Authorization Architecture

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owners:** Siyana project maintainers

## Context

Siyana is designed to support multiple independent repair businesses, each potentially operating multiple branches.

The application must ensure that one organization cannot access another organization's customers, devices, repair orders, employees, inventory, evidence, or other business records.

The authorization architecture must also support users who work with more than one organization. For example, a technical consultant might provide services to two independent repair businesses using the same Siyana account.

Organization isolation must apply consistently across:

- Django web views and templates.
- Django REST Framework endpoints.
- Application services and business operations.
- Background jobs and asynchronous processing.
- File and evidence access.
- Reporting and data exports.

PostgreSQL is the primary database. As established in ADR-003, application-level isolation will be implemented initially. PostgreSQL Row-Level Security may be considered later as an additional defence-in-depth measure.

## Decision

Siyana will use an explicit organization-membership model.

### 1. Global User Identity

A User represents an individual's identity and authentication account.

A User is not inherently restricted to one organization.

The same User account may have memberships in multiple independent organizations.

### 2. Organization Membership

An Organization Membership connects a User to an Organization.

Each membership will have its own:

- Membership status.
- Organization-specific roles and permissions.
- Branch assignments.
- Relevant membership metadata.

A user may have different roles in different organizations.

For example, the same person could be a manager in one organization and a repair engineer in another.

Inactive or revoked memberships must not grant access.

### 3. Roles and Permissions

Roles and permissions will be scoped to an organization membership rather than granted globally to a user.

Authorization must consider:

1. The authenticated user.
2. The user's active membership in the selected organization.
3. The permissions granted through that membership.
4. The user's branch scope, where applicable.
5. The requested operation and target record.

Access will follow a deny-by-default principle.

A user's role in one organization must never grant permissions in another organization.

### 4. Branch Assignments

Branch access will be explicitly represented.

A membership may be assigned to one or more branches, depending on its responsibilities.

Some organization-level responsibilities may require access across all branches. Such access must be explicitly granted through the applicable role or permission, rather than inferred from the absence of branch assignments.

Branch restrictions must be enforced on both reads and writes.

### 5. Organization Context

Every organization-scoped operation must execute within a validated organization context.

The organization context must be established using the authenticated user's active membership and server-side authorization.

An organization ID supplied by a browser, API client, URL, or request body must never be treated as sufficient proof of access.

Where a user belongs to multiple organizations, the application must support selecting the organization in which the user intends to operate.

Changing the active organization must not carry permissions or access from the previous organization into the new context.

### 6. Data Isolation

Organization-owned records must be associated with their owning organization, directly or through a well-defined ownership relationship.

The application must:

- Restrict organization-scoped queries to the authorized organization.
- Validate organization ownership when creating or modifying records.
- Reject references to records belonging to another organization.
- Apply isolation to nested resources and related objects.
- Prevent cross-organization access through manipulated identifiers.
- Apply the same rules to exports, reports, files, and evidence.

Isolation must be enforced in application and authorization layers, not merely by hiding interface elements.

### 7. Background Processing

Background jobs must carry explicit organization context when processing organization-owned data.

Jobs must not rely on implicit browser-session state or assume that a previously selected organization remains valid.

The organization context and relevant permissions must be validated at the appropriate execution boundary.

### 8. Administrative and Privileged Access

Django's privileged administrative capabilities must not be confused with ordinary organization membership.

Administrative access to tenant data must be deliberate and controlled.

Privileged operations must not create an accidental bypass of organization isolation. Where appropriate, such operations must be auditable.

### 9. Testing Requirements

Automated security tests must cover at least:

- A user cannot access another organization's records.
- A user belonging to two organizations sees only records belonging to the active authorized organization.
- Different roles for the same user remain isolated between organizations.
- Branch restrictions apply to both reads and writes.
- Inactive or revoked memberships cannot authorize access.
- Manipulated organization, branch, and record identifiers cannot bypass authorization.
- Nested resources cannot expose records belonging to another organization.
- Users cannot escalate their own roles or branch assignments.
- Organization context cannot be changed to an unauthorized organization.
- Background jobs cannot process records outside their authorized organization context.

These tests must cover both web views and API endpoints.

## Consequences

### Positive

- Independent repair businesses can safely use the same Siyana installation.
- One person can work with multiple organizations using one account.
- Roles and permissions can differ between organizations.
- The architecture supports future hosted deployments.
- Organization and branch authorization become explicit and testable.

### Trade-offs

- The membership model introduces additional relationships and authorization logic.
- Organization context must be handled consistently across the application.
- Security testing requires deliberate coverage of cross-organization and cross-branch access.
- Queries and application services must consistently enforce organization boundaries.

## Alternatives Considered

### One User per Organization

Each user account would belong to exactly one organization.

Rejected because it would make legitimate multi-organization work unnecessarily difficult and could require separate accounts for the same person.

### Global Roles

Roles would be assigned directly to users and apply across organizations.

Rejected because permissions must be independently controlled by each organization.

### Database Row-Level Security from the Beginning

PostgreSQL Row-Level Security could enforce additional isolation at the database level.

Deferred because the initial architecture will use explicit application-level authorization and isolation. RLS may be introduced later if its operational and implementation costs are justified.

## Implementation Guidance

The initial implementation should establish:

- A custom Django User model.
- Organization and Branch models.
- An Organization Membership model.
- Organization-scoped role and permission assignments.
- Explicit branch assignments.
- Reusable organization-context and authorization mechanisms.
- Centralized, testable query and access-control patterns.

The exact model fields and implementation details will be determined during the technical design and implementation stages.

This ADR establishes the architectural security requirements; it does not prescribe every implementation detail.
