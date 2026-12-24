# ADR-026: Atomic Repair Order Intake Application Service

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decision owners:** Siyana project maintainers

## Context

ADR-024 defines the customer, device, and repair-order records. ADR-025 provides persistent audit events and a shared recording service. The first business workflow must coordinate these components without weakening organization isolation, branch authorization, or transactional audit guarantees.

Intake may involve a new or existing customer and a new or existing device. Existing records must be resolved within the active organization, and a device must remain associated with the selected customer.

## Decision

### 1. Application Service Boundary

The repairs app exposes `create_repair_order_intake()` as the application operation for receiving a device.

The service accepts a validated `BranchContext`; it re-resolves that branch against current membership and branch-access state before writing. It requires the organization permission `repairs.intake.create`. The actor and organization are derived from the validated organization context, not caller-supplied IDs.

### 2. Customer and Device Selection

The operation supports:
- Creating a customer from a name, phone number, and optional email.
- Selecting an existing customer by ID, scoped to the active organization.
- Creating a device associated with the selected customer.
- Selecting an existing device only when it belongs to both the active organization and selected customer.

An operation must choose either new-record details or an existing record identifier for each entity. Ambiguous combinations are rejected. Customer phone numbers, IMEIs, and serial numbers are not used as automatic identity or merge keys.

### 3. Repair Order

A successful intake creates one RepairOrder for one device. Registration and initial operational branches are both set from the revalidated BranchContext. The service does not create repair tasks or imply inspection, quotation, authorization, execution, quality control, or handover.

### 4. Transaction and Audit

Customer creation, device creation, repair-order creation, and the `repair_order.intake_created` audit event execute inside one `transaction.atomic()` block. If validation, persistence, or audit recording fails, all writes in this operation roll back.

The audit event identifies the repair order and records the customer/device IDs, whether each was newly created, and the registration branch ID. It does not copy phone numbers, email addresses, IMEI, serial numbers, or the reported issue into audit details.

### 5. Validation and Failure Behavior

The service validates new model instances before saving them. Existing customer and device references that are missing, foreign-organization, or inconsistent with the selected customer are denied without revealing whether an inaccessible record exists. Missing permission or branch access is denied.

## Consequences

### Positive
- Intake is available through one reusable application service.
- New and existing customer/device flows share the same authorization and transaction boundary.
- Cross-organization references cannot be selected through caller-supplied IDs.
- Required audit persistence is atomic with business writes.
- Sensitive device identifiers and customer details are not duplicated into audit details.

### Trade-offs
- Callers must provide a validated branch context.
- The initial permission code must be assigned to appropriate organization roles.
- Customer matching and device-identifier verification remain explicit future workflows.

## Alternatives Considered

### Create All Records in the View

Rejected because it would duplicate business rules across future interfaces and weaken the application-service boundary.

### Automatically Match Customers by Phone or Devices by IMEI

Rejected because these identifiers may be shared, mistyped, missing, duplicated, or unverified.

### Record the Audit Event After the Transaction

Rejected because business records could commit without the required audit event.

## Implementation Guidance

The initial service is covered by tests for creation and reuse, permission and branch boundaries, organization isolation, customer/device consistency, required input, and rollback when audit recording fails. Views, forms, APIs, duplicate-resolution workflows, and repair-task creation remain separate milestones.
