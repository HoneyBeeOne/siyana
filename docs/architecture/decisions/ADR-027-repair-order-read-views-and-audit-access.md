# ADR-027: Repair Order Read Views and Audit Access

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owners:** Siyana project maintainers

## Context

Repair-order intake can create an order, but users need a secure way to find and inspect orders before inspection, diagnostics, quotations, and repair execution workflows are introduced.

The `RepairOrder` model intentionally has no aggregate status field. ADR-010 distinguishes a repair order from its independently progressing repair tasks, so a read interface must not invent order statuses or imply that task workflows already exist.

ADR-025 establishes that audit history must not be exposed until organization- and branch-scoped selectors and user-facing permissions are implemented.

## Decision

### 1. Repair-order list

The first read interface provides a branch-scoped list of repair orders.

- The list is scoped to the selected organization's active, accessible branch.
- Orders are selected by `operational_branch`, which represents the branch currently responsible for coordinating the order.
- Search covers the public order reference, customer display name, device manufacturer, and device model.
- Results are paginated, with a default page size of 20.
- The list displays persisted intake information only.
- No synthetic status or inferred repair progress is displayed.

### 2. Repair-order detail

A detail page is available only when the order belongs to the selected organization and selected operational branch.

It displays the order reference, customer details, device details, customer-reported issue, received timestamp, registration branch, and operational branch.

Full device IMEI and serial number values are not displayed; only their final four characters may be shown.

The page may reserve space for future workflows, but must clearly distinguish planned capabilities from implemented ones.

### 3. Repair inspection permission

The `repairs.inspect` organization permission is required for both list and detail views.

The permission is registered in the platform permission catalog by migration. It is not automatically assigned to any organization role.

### 4. Audit-history permission and scope

The `audit.view` organization permission is separate from `repairs.inspect`.

- A user without `audit.view` may inspect an authorized repair order but does not receive its audit history.
- Audit selectors constrain events by organization, repair-order entity type, and repair-order identifier.
- Branch-associated events are visible only when their branch is currently accessible to the viewer.
- Organization-level events with no branch may be visible to a user who has `audit.view`.
- Events from branches outside the viewer's accessible branch scope remain hidden, even when the order is currently managed by a branch the viewer can access.

This preserves the distinction between an order's registration branch and its current operational branch without granting implicit access to another branch's audit records.

The `audit.view` permission is registered in the platform permission catalog by migration and is not automatically assigned to any role.

## Consequences

- Repair orders can be found and inspected immediately after intake.
- Branch isolation is enforced in both list and detail retrieval.
- Audit history is protected by a dedicated permission and branch-scoped selector.
- The read interface does not imply unsupported lifecycle states.
- Role administrators must explicitly grant the new permissions to appropriate roles.
- Future task and workflow features can extend the detail page without changing the initial repair-order model.

## Alternatives Considered

### Display all organization audit events for an order

Rejected because a user who can access the current operational branch may not be authorized to view records from the registration branch or another branch.

### Treat the repair order as having one status

Rejected because the order can contain multiple independent repair tasks and does not currently persist an aggregate status.

### Automatically grant inspection and audit permissions to intake roles

Rejected to preserve least-privilege role assignment. Inspection and audit visibility remain explicit role decisions.
