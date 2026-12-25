# ADR-029: Repair Task Model and Lifecycle

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owners:** Siyana project maintainers

## Context

ADR-010 distinguishes a repair order, which represents the service engagement for one device, from repair tasks, which represent individual repair or service operations. A single order may require several independent tasks, and each task may have its own quotation, customer authorization, execution, parts, and quality-control history.

Siyana now records structured inspection activities, observations, diagnostic tests, and technical findings under a repair order. The next step is to represent proposed work as explicit repair tasks without turning a technical finding into an automatic repair instruction or implying customer consent.

## Decision

Introduce a first-class `RepairTask` entity belonging to exactly one repair order. A repair task represents a discrete proposed repair or service operation. It is not an inspection record, quotation, authorization, execution record, or quality-control result.

Multiple tasks may belong to one repair order and progress independently. Tasks remain attached to their original repair order and organization; they cannot be transferred between orders or organizations.

## Task identity and core information

A repair task will include:

- A stable public identifier.
- Its parent repair order.
- Organization and operational branch scope, consistent with the parent order.
- A concise task title.
- A description of the proposed work and its intended scope.
- A task category/type suitable for repair, replacement, software service, or other service work.
- Its current task lifecycle state.
- The employee who created it.
- Creation and last-update timestamps.

The task title and scope describe the proposed work, not a promise that the work is necessary or approved. Technical certainty belongs in inspection findings; customer consent belongs in authorization records.

## Origin and technical traceability

A task may be created from an inspection activity and may be linked to one or more diagnostic findings that support the proposed work.

These relationships are traceability references only:

- A finding does not automatically create a task.
- Creating a task does not change or supersede a finding.
- A task may be created without a linked finding, for example from an explicit customer request or another documented source.
- A task may reference findings only when those findings belong to the same repair order and organization.
- The originating inspection activity, when present, must belong to the same repair order and organization.

The initial design should support explicit links rather than copying finding text into the task as if it were a new diagnosis. Historical inspection records remain unchanged.

## Lifecycle and authorization separation

Task lifecycle is independent from the repair-order lifecycle and from the lifecycle of other tasks in the same order.

The task's operational lifecycle must not encode customer authorization. In particular, there will be no `authorized` task status. Authorization will be represented by dedicated records tied to the exact quotation revision and approved scope, as required by ADR-011.

The intended lifecycle vocabulary is:

- Identified.
- Awaiting quotation.
- Awaiting customer decision.
- Ready to start.
- Awaiting parts.
- In progress.
- Awaiting quality control.
- Quality control failed.
- Ready for handover.
- Completed.
- On hold.
- Unable to proceed.
- Cancelled.

Not every task must pass through every state. Permitted transitions must be explicit and enforced in application services, not inferred from interface controls.

For the first task-management increment, task creation starts in `identified`. The only enabled transition is cancellation from `identified` to `cancelled`; cancellation is retained as an auditable outcome, not deletion. The remaining lifecycle states are vocabulary reserved for later increments and are not user-selectable or reachable through application services yet. They must not be enabled until their corresponding quotation, authorization, parts, execution, or quality-control controls exist. In particular, the application must not allow work to start merely because a task exists.

Rejected customer proposals and authorization decisions will be represented in the authorization domain, not confused with operational completion. A rejected task remains historically visible and must not be marked completed.

## Permissions and isolation

Introduce a distinct `repairs.tasks.manage` permission for creating and managing proposed repair tasks. It is separate from:

- `repairs.inspect` for viewing repair orders.
- `repairs.diagnostics.manage` for recording technical examination.
- Future quotation and authorization permissions.
- Future repair-execution and quality-control permissions.

The permission is seeded in the organization permission catalogue but is not automatically granted to any role. Task reads remain scoped to the active organization and accessible operational branch. Every write must verify that the order, task, originating activity, and linked findings are within the active organization and branch context.

## Auditability

Task creation and every permitted lifecycle transition must be recorded through the shared audit service in the same database transaction as the change.

Audit events should identify the task, parent repair order, actor, branch, event type, and relevant safe state changes. They must not include unnecessary customer personal data or full device identifiers.

Tasks must not be silently deleted. Cancellation is a recorded lifecycle outcome; historical task identity and audit history are retained.

## Initial implementation boundaries

The first implementation increment includes:

- Task model and database constraints/indexes.
- Explicit origin links to inspection activity and diagnostic findings.
- Task creation and supported initial lifecycle operations.
- Dedicated permission and organization/branch enforcement.
- Audit events.
- Repair-order task list and task detail presentation.
- Tests for isolation, permission boundaries, traceability, lifecycle, and audit atomicity.

It does not include quotations, customer authorization, payments, inventory reservation/consumption, repair execution, quality control, or handover. Those workflows must be implemented separately and must consume task records without bypassing their own authorization and lifecycle rules.

## Consequences

Repair orders gain a structured representation of proposed work, and technical findings can be traced to the tasks they inform. Multiple tasks can be managed independently without conflating diagnosis, customer consent, or execution.

The additional model and explicit relationships introduce some complexity, but avoid overloading inspection findings or repair orders with responsibilities that belong to separate workflow concepts.
