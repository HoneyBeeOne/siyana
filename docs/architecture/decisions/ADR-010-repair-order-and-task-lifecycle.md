# ADR-010: Repair Order and Task Lifecycle

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owners:** Siyana project maintainers

## Context

Siyana manages smartphone repair operations in which a customer submits a device for one or more repair or service requirements.

A single device may require several independent operations. For example:

- Screen replacement.
- Battery replacement.
- Charging-port repair.
- Diagnostic investigation.
- Software-related service.

These operations may differ in their diagnosis, quotation, customer authorization, technician assignment, execution progress, quality-control requirements, and delivery readiness.

Customers may approve some proposed repairs while rejecting or postponing others.

Similarly, some repairs may be completed while other tasks remain in progress or await parts.

Representing the entire repair as one indivisible operation would make partial authorization, independent execution, and partial delivery difficult to manage reliably.

Siyana therefore needs a clear distinction between the overall repair order and its individual repair tasks.

## Decision

Siyana will use two related but independently managed concepts:

1. Repair Order.
2. Repair Task.

A Repair Order represents the overall service engagement for a customer's device.

A Repair Task represents an individual repair or service operation within that order.

Each repair task will have its own operational lifecycle and relevant authorization, execution, and quality-control records.

The repair order will summarize the combined progress of its tasks and applicable order-level conditions.

Initially, each repair order will represent exactly one device. Separate devices belonging to the same customer will have separate repair orders.

## Repair Order

A repair order represents the overall customer request and the associated service engagement for a particular device.

It should provide a consistent reference for:

- Customer and device information.
- The original service request.
- Repair tasks.
- Inspections and diagnostic findings.
- Quotations and customer approvals.
- Repair execution.
- Quality-control activities.
- Device custody and handover.
- Relevant audit history.

A repair order may contain multiple repair tasks.

The order should maintain its identity throughout the service engagement, even when additional repair tasks are identified later.

A repair order must be associated with one device. A customer with multiple devices may have multiple separate repair orders.

## Repair Tasks

Each repair task represents a specific repair or service operation.

Examples include:

- Replacing a damaged screen.
- Replacing a battery.
- Repairing a charging port.
- Investigating an intermittent fault.
- Performing an approved software service.

Each task should independently maintain relevant information such as:

- Task description and scope.
- Inspection and diagnostic findings.
- Proposed repair procedure.
- Associated quotation items.
- Customer authorization.
- Assigned personnel.
- Parts and inventory requirements.
- Execution records.
- Quality-control requirements and results.
- Completion and handover information.

Tasks must remain associated with their parent repair order.

A task must not be moved between organizations or repair orders in a way that violates ownership, authorization, or historical traceability.

## Independent Task Lifecycles

Repair tasks must be capable of progressing independently within the same repair order.

A task's operational progress must not automatically determine the progress of other tasks.

For example:

- One task may be awaiting customer approval.
- Another may already be approved and in progress.
- A third may be completed and ready for handover.

These states may coexist within one repair order.

### Operational Lifecycle

The initial implementation should support the following conceptual progression:

1. Awaiting inspection.
2. Under inspection.
3. Awaiting quotation.
4. Awaiting customer decision.
5. Authorized.
6. Awaiting parts, where applicable.
7. In progress.
8. Awaiting quality control.
9. Quality control failed, when applicable.
10. Ready for handover.
11. Handed over.

Additional outcomes and exceptional states should include:

- Rejected by customer.
- Cancelled.
- Unable to proceed.
- On hold.
- Reopened for corrective work, where applicable.

The exact state names and permitted transitions will be refined during implementation.

Not every task must pass through every state. For example, some diagnostic or software services may not require physical parts.

### Authorization Is Separate from Execution

Customer authorization and operational execution must be represented separately.

An approved task is not necessarily in progress.

Similarly, a task awaiting customer approval must not be treated as authorized merely because a technician or manager considers the repair appropriate.

The implementation should distinguish:

- Whether the proposed work has been authorized.
- Whether the task is operationally ready.
- Whether repair execution has started.
- Whether quality control has passed.
- Whether the device has been handed over.

This distinction prevents operational state changes from accidentally implying customer consent.

## Quotations and Customer Authorization

Quotations must identify the repair tasks and proposed work to which their items relate.

Customer authorization must reference:

- The relevant quotation.
- The exact quotation revision.
- The approved task or tasks.
- The authorized scope of work.
- The authorization record and its context.

An approval must not automatically authorize unrelated tasks or additional work.

### Partial Approval

Customers may approve or reject individual tasks within a quotation.

The system must preserve the customer's decision for each relevant task.

A rejection of one task must not automatically reject other independently proposed tasks.

Likewise, approval of one task must not imply approval of another.

### Quotation Revisions

Changes to a quotation must preserve the history of earlier revisions and their associated customer decisions.

A change to the scope, price, or other material terms of an already approved task must not silently expand the existing authorization.

Where renewed authorization is required, the system must obtain and record it before proceeding with the changed work.

## Adding Tasks After Customer Approval

New repair tasks may be added to an existing repair order after earlier tasks have been approved.

For example, a technician may discover an additional fault during an authorized screen replacement.

The newly identified repair must be represented as a separate task.

It must undergo the appropriate inspection, quotation, and customer authorization process.

The existing approval records must remain unchanged.

The original authorization must not be interpreted as permission to perform newly discovered or unrelated work.

The system should preserve the relationship between the newly identified task and the inspection or execution activity that led to its discovery.

## Rejected and Cancelled Tasks

Rejected and cancelled tasks must remain part of the repair order's historical record.

They must not be silently deleted merely because the proposed work will not proceed.

The system should preserve relevant information, including:

- The proposed scope of work.
- Associated quotation revisions.
- Customer decisions.
- The reason for cancellation, when applicable.
- Relevant timestamps and actors.
- Related inspection and diagnostic findings.

Rejected or cancelled tasks must not be treated as completed repairs.

Their presence in the repair order's history must not prevent unrelated tasks from progressing or being handed over.

## Repair Execution

Repair execution must be associated with the relevant repair task.

The system must prevent execution of work that has not received the required customer authorization.

Execution records should identify relevant information such as:

- Responsible personnel.
- Work performed.
- Procedures followed.
- Parts consumed.
- Relevant timestamps.
- Diagnostic or execution evidence.
- Significant complications or deviations.

Where the actual work differs materially from the authorized scope, the required approval process must be completed before proceeding with the additional work.

## Quality Control

Quality control must be associated with the relevant repair task.

A task must not be marked as having passed quality control without the required checks being performed and recorded.

Failed quality-control results must remain traceable.

Where corrective work is necessary, the task may return to an appropriate execution stage.

The original quality-control failure and subsequent corrective actions must remain in the historical record.

## Reopening Completed Tasks

A task that has passed quality control and been marked ready for handover may be reopened before handover if a defect, incomplete repair, or other issue is discovered.

Reopening must:

- Require an explicit authorized action.
- Record the reason for reopening.
- Preserve the previous completion and quality-control history.
- Create an auditable state transition.
- Return the task to an appropriate corrective-work stage.
- Require quality control again after corrective work, where applicable.

Reopening must not erase or overwrite previous execution or quality-control records.

Once the device has been handed over, subsequent customer complaints or reported defects should be handled through the warranty-claim process rather than silently reopening the original task.

## Partial Completion and Delivery

Tasks may be completed and handed over independently where operationally and commercially appropriate.

For example, a customer may collect a device after one repair has been completed while another task remains pending.

The system must preserve the status and history of each task.

Completing or handing over one task must not automatically complete or close the entire repair order.

Handover records must identify which completed tasks and associated deliverables are being handed over.

The implementation must also account for device custody when partial delivery occurs.

## Repair Order Status

The repair order's overall status should be derived from the combined state of its tasks and relevant order-level conditions.

It should not be freely editable independently of the underlying task records.

This prevents contradictions between the parent repair order and its individual tasks.

The derived status should provide a useful operational summary, such as:

- Awaiting inspection.
- Awaiting customer decisions.
- Awaiting parts.
- In progress.
- Partially completed.
- Ready for handover.
- Partially handed over.
- Completed.
- Cancelled.
- On hold.

These are conceptual summary states rather than a mandatory final enumeration.

The exact calculation rules must be defined during implementation.

### Order Closure

A repair order should only be closed when its applicable business conditions have been satisfied.

The implementation must define how to handle:

- Completed and handed-over tasks.
- Rejected tasks.
- Cancelled tasks.
- Tasks that cannot be completed.
- Outstanding customer decisions.
- Outstanding custody or financial obligations, where applicable.

Closing an order must not erase or conceal unresolved tasks or historical information.

The system should preserve the distinction between completing a repair task, handing over the device, and closing the overall service engagement.

## Auditability

Important repair order and task events must be recorded through the audit mechanism established in ADR-009.

This includes:

- Repair order creation and significant changes.
- Repair task creation.
- Task state transitions.
- Task assignment changes.
- Quotation revisions.
- Customer approvals and rejections.
- Repair execution events.
- Quality-control results.
- Task reopening and corrective work.
- Partial and final handovers.
- Order closure.

Historical authorization and execution records must remain traceable even when tasks are rejected, cancelled, or the repair order is closed.

## Testing Strategy

Tests should verify that:

- A repair order represents exactly one device.
- A repair order can contain multiple independent tasks.
- Tasks can progress independently.
- Partial customer approval is supported.
- Approval references the exact quotation revision and authorized scope.
- A new task can be added after earlier tasks have been approved.
- New tasks require their own authorization.
- Existing approvals cannot silently authorize additional work.
- Rejected and cancelled tasks remain in the repair order's history.
- Unauthorized repair execution is rejected.
- Invalid task state transitions are rejected.
- Completed tasks can be explicitly reopened before handover.
- Reopening preserves previous execution and quality-control history.
- Quality-control requirements are enforced after corrective work.
- Issues reported after handover follow the warranty-claim process.
- Partial completion and handover do not incorrectly close the entire order.
- Derived repair order status remains consistent with task states and order-level conditions.
- Audit records preserve significant task and order events.

## Consequences

### Positive

- Supports multiple repairs within one service engagement.
- Allows independent task execution and authorization.
- Supports partial customer approval and rejection.
- Enables additional repairs to be identified without changing previous approvals.
- Preserves rejected and cancelled work in the historical record.
- Supports controlled corrective work before handover.
- Supports partial completion and delivery.
- Maintains a clear relationship between one device and its repair order.
- Improves operational visibility and historical traceability.
- Establishes a foundation for more advanced repair workflows.

### Trade-offs

- More complex relationships between repair orders, tasks, quotations, approvals, and execution records.
- Order-level status calculation requires carefully defined business rules.
- Partial delivery requires additional custody and handover handling.
- Developers must maintain consistency between task state, authorization, execution, and quality-control records.
- Separate orders for multiple devices may require additional customer-level views to present a consolidated service history.

## Alternatives Considered

### One Repair Order Representing One Indivisible Repair

Rejected because it cannot adequately support multiple independent repair operations, partial authorization, and partial delivery.

### One Independent Repair Order for Every Repair Operation

Rejected as the default approach because it fragments a single customer service engagement and makes shared device custody, customer communication, and overall service history more difficult to manage.

Separate repair orders may still be appropriate for genuinely separate service engagements.

### Multiple Devices in One Repair Order

Deferred for the initial implementation because a one-device-per-order model provides clearer custody, authorization, task, and delivery boundaries.

A future decision may revisit this if genuine operational requirements justify multi-device orders.

### Freely Editable Repair Order Status

Rejected because independently editing the parent status could create inconsistencies with its underlying tasks.

## Implementation Guidance

The initial implementation should:

- Establish Repair Order as the parent service record.
- Associate each repair order with exactly one device.
- Establish Repair Task as an independently managed unit of work.
- Separate customer authorization from operational execution state.
- Associate quotation items and approvals with explicit task scope.
- Preserve quotation revisions and historical authorization records.
- Support adding separately authorized tasks to existing orders.
- Preserve rejected and cancelled tasks in the historical record.
- Support explicit, audited reopening before device handover.
- Support partial completion and handover.
- Derive overall order status from task states and order-level conditions.
- Preserve important lifecycle events through the audit mechanism.

The exact data model, state-transition rules, and order-closure conditions will be refined during technical implementation.
