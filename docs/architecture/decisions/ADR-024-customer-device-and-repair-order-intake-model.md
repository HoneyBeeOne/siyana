# ADR-024: Customer, Device, and Repair Order Intake Model

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decision owners:** Siyana project maintainers

## Context

The organization and branch authorization foundation is now available. Siyana can begin establishing the records required for its first application-owned workflow: receiving a customer's device for service.

The intake domain must preserve organization isolation, the relationship between a customer and their device, the one-device-per-order rule, and the distinction between the branch that originally accepted an order and the branch currently responsible for operations.

The model must also avoid prematurely implementing repair-task lifecycle, quotation, inspection, custody, or presentation workflows that have separate architectural decisions.

## Decision

### 1. Customer

A Customer is an organization-scoped business record.

A customer has:
- Organization.
- Display name.
- Phone number.
- Optional email address.
- Creation and update timestamps.

Phone numbers are not unique. A number may be shared by family members, businesses, or representatives, and duplicate matching must not silently merge customer identities.

Customer records must not be shared across organizations.

### 2. Device

A Device is an organization-scoped record for a physical device associated with a customer.

A device has:
- Organization.
- Customer.
- Manufacturer, where known.
- Model name.
- IMEI, where available.
- Serial number, where available.
- Color, where known.
- Storage capacity, where known.
- Creation and update timestamps.

IMEI and serial number are optional. Intake must not assume that either identifier exists or can be verified.

Device identifiers must be treated as sensitive operational data and protected by the application's access controls. They must not be copied into audit details or logs unnecessarily.

A device must belong to the same organization as its customer.

The initial model does not impose uniqueness on IMEI or serial number. Data-entry errors, shared or duplicated identifiers, replacement mainboards, and uncertain identification require a deliberate verification and duplicate-resolution workflow before strict uniqueness can safely be enforced.

### 3. Repair Order

A RepairOrder represents one customer service engagement for exactly one device.

It has:
- An immutable public UUID reference.
- Organization.
- Customer.
- Device.
- Registration branch.
- Operational branch.
- Customer-reported issue.
- Receipt timestamp.
- Creation and update timestamps.

The customer and device must belong to the repair order's organization. The device must be registered to the same customer referenced by the order.

Both branches must belong to the repair order's organization.

At initial intake, the registration and operational branches will be the branch in the validated BranchContext. They are stored separately because the operational branch may later change without rewriting the historical registration branch.

A customer may have multiple devices. A device may have multiple repair orders over time. Each repair order refers to one device only.

### 4. Status and Lifecycle

RepairOrder will not have a freely editable status field.

The overall order state is governed by ADR-010 and must ultimately be derived from repair tasks and order-level conditions. Creating an order must not imply that repair work has been inspected, quoted, authorized, started, completed, or handed over.

Repair tasks, inspections, quotations, customer approvals, execution, quality control, and handover remain separate records and workflows.

### 5. Validation and Persistence

Model validation must reject:
- A device whose customer belongs to another organization.
- A repair order whose customer belongs to another organization.
- A repair order whose device belongs to another organization.
- A repair order whose device is registered to a different customer.
- A repair order whose registration or operational branch belongs to another organization.

These cross-record invariants are validated by model clean() methods and must also be enforced by the application operation that creates or modifies these records. Django does not automatically call full_clean() during save(), so application services must explicitly validate before persistence.

Database foreign keys and uniqueness constraints remain responsible for ordinary referential integrity. Cross-table organization/customer consistency must not be assumed to be guaranteed by foreign keys alone.

The intake application operation must use the validated organization and branch contexts, enforce the appropriate organization permission, and perform related writes atomically. It must create the required audit event in the same transaction when the audit persistence mechanism is implemented.

### 6. Module Boundaries

The initial domain records are placed in separate Django apps:
- customers: customer identity within an organization.
- devices: customer-associated physical device records.
- repairs: repair orders and, in later milestones, repair tasks.

These modules may reference each other through stable model relationships, but application workflows must coordinate creation and validation rather than embedding request handling in models.

No views, forms, API endpoints, session selection, custody events, or repair-task lifecycle transitions are introduced by this decision.

## Consequences

### Positive
- Customer, device, and repair-order ownership is explicit.
- Organization and branch boundaries are represented in the data model.
- One-device-per-order is structurally clear.
- Registration history is distinct from current operational responsibility.
- The first intake workflow can be implemented without mixing it with repair execution or customer authorization.

### Trade-offs
- Cross-table organization consistency requires application validation in addition to foreign keys.
- Optional device identifiers require a future duplicate-resolution and verification workflow.
- The order's derived status will require repair-task and order-condition data before it can be presented meaningfully.

## Alternatives Considered

### Global Customer and Device Records

Rejected for the initial implementation because it would complicate organization isolation and risk exposing customer information across independent repair businesses.

### Unique Phone Number, IMEI, or Serial Number

Rejected because these values may be shared, missing, duplicated, mistyped, or unverified. Uniqueness should be considered only after a controlled identity and verification workflow exists.

### Freely Editable Repair Order Status

Rejected because it could contradict task-level authorization, execution, quality-control, and handover records.

### One Combined Customer-Device-Order Table

Rejected because customer identity, physical device identity, and a service engagement have different lifecycles and relationships.

## Implementation Guidance

The initial implementation establishes Django models and model-level validation only. The next application milestone will implement an atomic intake operation that uses explicit organization and branch contexts, validates all related records, and records the creation event transactionally.
