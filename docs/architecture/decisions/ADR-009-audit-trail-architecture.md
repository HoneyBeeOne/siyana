# ADR-009: Audit Trail Architecture

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owners:** Siyana project maintainers

## Context

Siyana manages business operations involving customers, devices, repair orders, quotations, approvals, repair execution, inventory, quality control, device custody, and warranties.

These operations require accountability and traceability.

For example, the system should be able to establish:

- Who approved a quotation.
- Who changed a repair task's status.
- Who performed a diagnostic inspection.
- Who recorded a quality-control result.
- Who transferred custody of a device.
- Who changed an employee's permissions.
- When an operation occurred.
- Which organization and branch the operation concerned.

This information is important for operational oversight, customer disputes, internal investigations, and future reporting.

Ordinary application logs are insufficient because they primarily serve technical troubleshooting and may be rotated, filtered, or removed independently of business records.

Siyana therefore needs a dedicated business audit mechanism.

## Decision

Siyana will maintain an application-level audit trail for significant business and security-related events.

Audit records will be append-only through normal application operations.

The audit trail will document important actions without adopting event sourcing as the application's primary data architecture.

## Audit Record Contents

An audit record should capture relevant information such as:

- Unique audit record identifier.
- Organization identifier.
- Branch identifier, when applicable.
- Actor identifier, when applicable.
- Actor type, distinguishing human users from system-generated actions.
- Action or event type.
- Affected entity type.
- Affected entity identifier.
- Timestamp.
- Relevant change details.
- Request or correlation identifier, when available.
- Additional context necessary to understand the event.

The implementation should use structured event types rather than relying exclusively on arbitrary descriptive text.

Audit records should contain enough information to explain an action without unnecessarily duplicating sensitive business or customer data.

## Events to Audit

The initial implementation should cover significant events across the following areas.

### Identity and Access

- Organization membership creation, activation, suspension, and removal.
- Role and permission changes.
- Branch assignment changes.
- Significant authentication and access-security events where appropriate.

### Customers and Devices

- Customer registration and relevant profile changes.
- Device registration and identification changes.
- Changes to important device records.

### Repair Orders and Tasks

- Repair order creation and significant modifications.
- Repair task creation.
- Task state transitions.
- Task assignment changes.
- Inspection and diagnostic records.
- Repair execution records.

### Quotations and Authorization

- Quotation creation and revision.
- Quotation presentation to customers.
- Customer approval or rejection.
- Changes to approval scope.
- Cancellation or supersession of quotations and approvals.

### Quality Control and Custody

- Quality-control execution and results.
- Failed or repeated quality-control checks.
- Device handover.
- Device custody changes.
- Branch transfer dispatch and receipt.

### Inventory and Warranty

- Inventory movements.
- Stock adjustments.
- Warranty claim creation and state transitions.
- Incident and customer-damage records.

The exact event catalogue will be refined during implementation.

Not every routine read operation needs to create an audit record. Access logging should be introduced where security, privacy, or operational requirements justify it.

## Append-Only Behavior

Audit records must not be editable or deletable through ordinary application functionality.

Corrections should be represented by additional audit events rather than silently modifying historical records.

The implementation should enforce this principle through appropriate application permissions and database protections.

Administrative access must not casually bypass audit protections.

The project should consider stronger tamper-resistance measures as deployment requirements become clearer.

## Transactional Consistency

For critical business operations, the audit record should be created within the same database transaction as the business operation.

For example, recording customer approval and its corresponding audit event should be one atomic operation.

If the business operation fails, its audit record must not incorrectly indicate that it succeeded.

Similarly, a successful critical operation must not silently complete without its required audit record.

Operations involving external systems may require additional handling because external effects cannot always participate in a PostgreSQL transaction.

## Actor and Organization Context

Audit records must preserve the organization context established through the authorization mechanisms described in ADR-006.

The actor must be identified using the authenticated user or an explicitly defined system identity.

The implementation must not trust organization, branch, or actor identifiers supplied directly by an untrusted client.

Background jobs and automated integrations must carry explicit organization context and identify their execution source.

System-generated actions must remain distinguishable from human actions.

## Change Details and Sensitive Information

Audit records should capture relevant changes when necessary to understand the operation.

For example, a state transition may record the previous and resulting states.

However, audit records must not become an unnecessary repository of personal or confidential information.

The implementation must avoid recording:

- Passwords.
- Authentication tokens.
- Secret keys.
- Unnecessary payment credentials.
- Unnecessary copies of sensitive customer information.

Where complete before-and-after values are unnecessary, structured summaries or references should be preferred.

## Relationship with Application Logs

The audit trail and technical application logs serve different purposes.

### Audit Trail

Records meaningful business and security events for accountability and traceability.

### Application Logs

Record technical events, errors, diagnostics, and operational information for monitoring and troubleshooting.

The two mechanisms may share correlation identifiers, but neither replaces the other.

## Relationship with Event Sourcing

Siyana will not adopt event sourcing as its primary persistence architecture.

Normal application records remain the authoritative representation of current business state.

Audit records provide a historical account of significant actions and changes.

They are not intended to reconstruct the entire application state by replaying events.

## Access and Retention

Audit records must be accessible only to appropriately authorized users and system components.

Organization isolation and branch-access rules must apply to audit queries.

The implementation should support appropriate filtering by date, actor, event type, organization, branch, and affected record.

Retention, archival, export, and deletion policies must be determined with applicable legal, contractual, privacy, and operational requirements in mind.

No universal retention period is established by this ADR.

## Testing Strategy

Tests should verify that:

- Critical business operations create their required audit records.
- Audit records identify the correct actor and organization.
- System-generated actions are distinguishable from human actions.
- Failed transactions do not leave misleading success records.
- Audit records cannot be modified or deleted through ordinary application operations.
- Users cannot access audit records outside their authorized organization or branch scope.
- Sensitive credentials are not recorded.
- Important state transitions and authorization changes are traceable.

## Consequences

### Positive

- Improved accountability across repair operations.
- Better evidence for customer disputes and internal investigations.
- Clearer traceability of approvals and repair execution.
- Better operational oversight.
- A foundation for future audit reporting and compliance requirements.

### Trade-offs

- Additional database storage and write operations.
- More implementation and testing work for critical business operations.
- Careful event design is required to avoid incomplete or excessively detailed records.
- Access control and retention require ongoing attention.

## Alternatives Considered

### Relying Exclusively on Application Logs

Rejected because technical logs are not designed to provide reliable, structured, organization-scoped business accountability.

### Recording Every Database Change Automatically

Not selected as the primary approach because low-level database changes do not always explain the business meaning or responsible action.

Database-level auditing may be considered later as an additional security measure.

### Event Sourcing

Rejected for the initial architecture because it introduces complexity that is not currently justified by Siyana's requirements.

## Implementation Guidance

The initial implementation should:

- Establish a dedicated audit-record model or equivalent persistence mechanism.
- Define structured event types for important business operations.
- Provide a shared application-level mechanism for recording audit events.
- Preserve actor and organization context.
- Record critical audit events transactionally.
- Enforce organization-scoped access.
- Protect audit records against ordinary modification and deletion.
- Test audit coverage for important business operations.

The exact event schema, retention policy, archival strategy, and stronger tamper-resistance mechanisms will be determined during implementation and deployment planning.
