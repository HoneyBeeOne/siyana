# ADR-025: Audit Event Persistence and Append-Only Service

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decision owners:** Siyana project maintainers

## Context

ADR-009 establishes an application-level, append-only audit trail for significant business and security events. The audit app currently has no persistence model or shared recording service.

Critical workflows such as customer/device intake must commit business records and their required audit event atomically. The audit mechanism must distinguish human and system actions, preserve organization and optional branch context, and avoid storing credentials or unnecessary sensitive information.

## Decision

### 1. Audit Event Record

The audit app persists an AuditEvent with:
- Required organization.
- Optional branch.
- Optional user actor.
- Actor type (human or system).
- Structured action code.
- Affected entity type and identifier.
- JSON object of relevant details.
- Optional correlation identifier.
- Server-generated occurrence timestamp.

Entity type and identifier are scalar values rather than generic foreign keys. This keeps audit history independent of business-record deletion and lifecycle behavior.

The organization and branch are protected from deletion. If a human actor account is deleted under an explicitly authorized account-lifecycle process, its reference becomes null while actor_type preserves that the event was human-generated.

### 2. Actor Identity

Human events require an authenticated, active user. System events must not reference a human user.

The shared service accepts trusted model/context objects from application code. Callers must resolve actor, organization, and branch through existing authorization boundaries; untrusted request-supplied identifiers must not be treated as authorization.

### 3. Shared Recording Service

record_audit_event() is the shared application-level entry point.

It validates actor type, actor state, branch/organization consistency, and details shape before saving.

Critical business services must call it inside the same transaction.atomic() block as business writes. The audit service does not open an independent transaction or swallow persistence errors. Failure to persist a required audit event must fail the enclosing business operation.

### 4. Append-Only Application Behavior

Audit events cannot be updated or deleted through ordinary model instance operations. Corrections are represented by additional events.

This is an application-level safeguard, not cryptographic or database-owner-proof tamper resistance. Queryset bulk operations, direct SQL, database superusers, and privileged infrastructure operators remain outside this initial protection boundary. Stronger database permissions, triggers, immutable archival, and tamper-evident chaining may be evaluated for production hardening.

### 5. Details and Sensitive Data

Details must be a JSON object. The shared service rejects common credential-bearing keys, including passwords, tokens, secrets, API keys, authorization values, and payment-card credentials, including when nested.

Callers remain responsible for data minimization. They should record identifiers, meaningful state changes, and concise reasons rather than copying full customer, device, payment, or diagnostic records into audit history.

### 6. Access

This milestone establishes persistence and recording only. Organization- and branch-scoped audit selectors and user-facing audit permissions must be implemented before exposing audit history through application interfaces.

## Consequences

### Positive
- Critical workflows can atomically persist audit events.
- Human and system actions remain distinguishable.
- Audit records retain organization and optional branch context.
- Ordinary model-instance updates and deletes are rejected.
- Audit entity references do not depend on business-record retention.

### Trade-offs
- Application-level append-only protections do not prevent privileged database modification.
- Callers must correctly provide trusted context and minimize event details.
- Audit access controls and retention policy remain future work.

## Alternatives Considered

### Generic Foreign Keys

Rejected because audit history should remain independent of business-record lifecycle and generic relations complicate integrity and querying.

### Event Sourcing

Rejected in accordance with ADR-009. Audit events explain significant operations but do not become the authoritative source for reconstructing current application state.

### Database-Level Immutable Triggers

Deferred. Database triggers and privilege separation may strengthen tamper resistance, but the first milestone prioritizes a portable application-level recording boundary and transactional consistency.

## Implementation Guidance

The initial implementation adds the audit event model, initial migration, shared recording service, and tests for actor semantics, branch consistency, sensitive detail rejection, and append-only instance operations.

Audit query authorization, event catalog governance, retention, archival, and stronger database-level tamper resistance remain separate implementation milestones.
