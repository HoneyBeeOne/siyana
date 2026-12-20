# ADR-014: Repair Execution Architecture

- **Status:** Accepted
- **Date:** 2026-12-20
- **Decision owners:** Siyana project maintainers

## Context

Siyana manages smartphone repair orders containing multiple independently authorized repair tasks.

The architecture already distinguishes several related capabilities:

- Repair order and task lifecycle (ADR-010).
- Quotations and customer authorization (ADR-011).
- Device custody, transfers, and handover (ADR-012).
- Inspection and diagnostics (ADR-013).
- Audit history and security boundaries (ADR-006 and ADR-009).

These capabilities establish what work has been requested, what work the customer has authorized, what is known about the device, and who is responsible for its custody.

However, they do not fully define how authorized repair work is executed and recorded.

Repair execution needs to answer questions such as:

- Which employee is responsible for performing a repair task?
- What work was actually performed?
- Which procedures, actions, and components were involved?
- What happened when work was interrupted or unsuccessful?
- How are deviations from the approved scope handled?
- How can managers investigate a repair after completion?
- How can the repair history support quality control and future warranty investigations?

Without an explicit execution architecture, these responsibilities could become scattered across task status fields, employee notes, inventory records, and quality-control records.

Siyana therefore needs a distinct repair execution capability that connects authorization to actual work while preserving traceability and separation of responsibilities.

## Decision

Siyana will implement repair execution as a distinct application and domain capability.

Repair execution will record the work performed against an authorized repair task, including relevant employees, execution activities, components, observations, results, and exceptions.

The execution architecture will follow these principles:

1. Repair execution must remain within the customer's authorized scope.
2. Execution records must preserve what actually happened, not merely what was planned.
3. Each significant execution activity must have an identifiable responsible employee.
4. Interrupted, unsuccessful, and partially completed work must remain traceable.
5. Execution records must not replace inspection, diagnostics, authorization, custody, or quality-control records.
6. Significant execution events must be auditable.
7. Historical execution records must not be silently overwritten.
8. The initial implementation must remain practical for a small repair operation.

## 1. Relationship Between Tasks and Execution

A repair task represents a unit of customer-authorized work.

A repair execution represents the actual performance of that work.

The relationship is:

- A task may have no execution activity yet.
- A task may have multiple execution activities.
- An execution activity belongs to a specific repair task.
- An execution activity may be performed by one or more employees where appropriate.
- A task may require multiple execution attempts or stages.
- Execution history must remain available even when a task is interrupted, unsuccessful, or requires further work.

Execution must not be treated as equivalent to task completion.

A task may be considered ready for quality control only when its required execution work has been recorded and the applicable completion conditions have been satisfied.

The task lifecycle remains governed by ADR-010.

## 2. Execution Authorization Boundary

Execution must be restricted to work covered by valid customer authorization.

Before starting an execution activity, the application must verify that:

- The associated repair task exists and belongs to the relevant repair order.
- The task is eligible for execution.
- The required customer authorization exists.
- The authorization covers the work being performed.
- The authorization has not expired, been withdrawn, or otherwise become invalid.
- The employee has the necessary organizational and task-level permissions.

Execution must not create customer authorization implicitly.

An employee's ability to access a device, inspect it, or perform diagnostics does not automatically authorize repair work.

If an employee discovers that additional work is necessary, the additional work must not be performed merely because it appears technically necessary.

Instead:

1. The employee records the relevant observation or finding.
2. The need for additional work is documented.
3. The appropriate quotation or authorization process is initiated.
4. The additional work is performed only after valid authorization is obtained.

Quotation revisions and customer authorization remain governed by ADR-011.

Emergency exceptions, if introduced in the future, must be explicitly defined and reviewed rather than implemented as informal bypasses.

## 3. Execution Activities

Execution must be recorded through structured activities rather than relying exclusively on free-text repair notes.

An execution activity represents a meaningful unit of work performed during a repair task.

Examples include:

- Device disassembly.
- Component removal.
- Connector replacement.
- Screen replacement.
- Charging-port repair.
- Component installation.
- Reassembly.
- Software-related repair work.
- Post-repair functional checks performed as part of execution.

An execution activity should record, where applicable:

- Organization and branch context.
- Repair order and task references.
- Activity identifier.
- Activity description or type.
- Responsible employee.
- Other participating employees, if applicable.
- Start and completion timestamps.
- Relevant procedure or instructions.
- Actions performed.
- Components involved.
- Observations and results.
- Execution outcome.
- Relevant evidence and notes.

The initial implementation should support structured activity records and descriptions without requiring a complex workflow designer.

## 4. Execution Lifecycle

Execution activities should support the following lifecycle:

- **Planned:** The activity has been identified but has not started.
- **In Progress:** An employee has started the activity.
- **Completed:** The activity has been performed and its outcome recorded.
- **Interrupted:** The activity was stopped before completion.
- **Unable to Complete:** The activity could not be completed under the current conditions.

The lifecycle must preserve the distinction between an activity being completed and the repair task being successfully completed.

For example, an employee may complete a screen replacement activity but discover that another fault prevents the overall repair task from being completed.

Similarly, an activity may be interrupted because a required component is unavailable or an unexpected technical problem is discovered.

Such situations must not be represented as successful task completion.

The application must retain the activity's outcome and relevant explanation.

Where work resumes, the system should record the subsequent activity or continuation without erasing the original interruption history.

## 5. Assignment and Responsibility

Execution activities must identify the employee responsible for performing the work.

The system should distinguish between:

- Task assignment.
- Activity responsibility.
- Actual participation.
- Supervisory review.

An employee assigned to a repair task is not necessarily the employee who performs every activity associated with it.

The initial implementation should support:

- Assigning a task to an employee.
- Recording the employee responsible for an execution activity.
- Recording additional participating employees where necessary.
- Recording supervisory involvement when relevant.

Assignment and responsibility must respect organization membership, branch access, and authorization rules defined by ADR-006.

The architecture must not assume that every repair task has only one employee involved throughout its lifecycle.

## 6. Execution Procedures and Instructions

Repair execution may use documented procedures, manufacturer instructions, internal repair instructions, or employee expertise.

Siyana should allow an execution activity to reference a procedure or instructions when applicable.

The system should distinguish between:

- A procedure or instruction intended to guide the work.
- The actual actions performed.
- The recorded result of those actions.

Following a procedure must not automatically establish that the repair was successful.

Likewise, an employee may need to deviate from an instruction because of an unexpected condition.

Such deviations should be documented when they materially affect the work, safety, outcome, or repair scope.

Reusable procedure templates may be introduced later.

The initial implementation should not require a comprehensive procedure library or a dedicated procedure-management engine.

## 7. Components and Parts Used

Repair execution must be able to record the components and parts actually used.

Where applicable, a component usage record should identify:

- The associated repair task.
- The execution activity.
- The component or inventory item.
- Quantity used.
- Relevant serial number, batch, or other identifying information when available.
- Employee recording the usage.
- Timestamp.
- Relevant notes.

The architecture must distinguish between:

- A component being planned for use.
- A component being reserved.
- A component actually consumed or installed.
- A component being removed from the device.
- A component being returned to inventory or otherwise disposed of.

These events must not be treated as interchangeable.

Inventory reservations, stock movements, and inventory valuation belong to the inventory capability.

Repair execution should record the relationship between actual work and the components involved, while inventory services remain responsible for inventory integrity.

The initial implementation must not require advanced serialized-component tracking for every part.

However, the data model should allow additional identification details when a component's traceability requires them.

## 8. Removed and Replaced Components

When a repair involves removing or replacing a component, the system should record the relevant details where applicable.

Examples include:

- Component removed.
- Replacement component installed.
- Component retained for investigation.
- Component returned to inventory.
- Component disposed of or otherwise removed from organizational control.

The system should distinguish between a component removed from a customer's device and a replacement component installed in that device.

Where available, relevant identifiers such as serial numbers or part numbers should be recorded.

The system should not assume that every removed component is defective or that every replacement component resolves the reported problem.

Technical conclusions belong to inspection, diagnostics, and quality control as appropriate.

## 9. Execution Outcomes and Exceptions

Execution activities must support meaningful outcomes.

Examples include:

- Work completed successfully.
- Work completed but the original problem remains.
- Work partially completed.
- Unexpected fault discovered.
- Component unavailable.
- Device condition prevents continuation.
- Work interrupted for further diagnosis.
- Work cannot be completed.
- Additional authorization required.

An outcome should be accompanied by relevant notes or structured information when necessary.

The system must not silently convert unsuccessful execution into successful task completion.

If an employee discovers a new fault or an unexpected condition, the finding should be recorded through the inspection and diagnostics capability defined in ADR-013.

The execution record may reference that finding.

A new finding must not automatically create an authorized repair task.

## 10. Changes to Authorized Scope

Repair execution must remain consistent with the scope approved by the customer.

If the actual work reveals that the approved scope is insufficient, the employee must stop the affected unauthorized work.

The system should support recording:

- The reason additional work is needed.
- The related finding or diagnostic activity.
- The affected repair task.
- The proposed additional work.
- The resulting authorization process.

Once additional work is authorized, execution may continue within the updated authorized scope.

The application must preserve the relationship between the work performed and the authorization that permitted it.

Existing quotation and authorization history must remain intact.

## 11. Execution Evidence and Documentation

Execution activities may include supporting evidence such as:

- Photographs.
- Videos.
- Measurements.
- Diagnostic results.
- Relevant screenshots.
- Component identification records.
- Notes describing actions performed.

Evidence must be associated with the relevant execution activity or repair task.

The system should support adding evidence without silently replacing previously recorded evidence.

Where a record needs correction, the correction must preserve the historical information.

Evidence handling must follow the security and data-protection principles established elsewhere in the architecture.

In particular:

- Credentials, authentication tokens, and unnecessary sensitive information must not be recorded.
- Access to evidence must respect organization and branch boundaries.
- Evidence must not be accessible merely because a user knows its storage location.
- Access to customer data must not be inferred from physical custody of the device.

The initial implementation should support basic evidence references and secure storage integration without requiring a sophisticated media-management platform.

## 12. Relationship with Inspection and Diagnostics

Inspection and diagnostics identify device conditions, observations, suspected causes, and test results.

Repair execution records the work performed in response to authorized repair tasks.

These capabilities must remain distinct.

For example:

- A diagnostic test may identify a suspected charging-port fault.
- A quotation may propose charging-port replacement.
- The customer may authorize that replacement.
- Repair execution records the actual replacement work.
- Quality control evaluates the resulting device condition and repair outcome.

A diagnostic result must not automatically establish that a repair was performed.

Likewise, execution must not silently modify diagnostic findings.

Execution activities may reference relevant diagnostic records and findings.

## 13. Relationship with Quality Control

Repair execution and quality control must remain separate capabilities.

Execution records what employees did.

Quality control evaluates whether the resulting work and device condition satisfy the applicable acceptance criteria.

An execution activity being marked completed must not automatically mean that the repair task has passed quality control.

The system should allow quality-control records to reference relevant execution activities.

If quality control identifies a problem requiring additional work:

- The issue must be recorded.
- The relevant task must be handled according to its lifecycle rules.
- Additional work must remain within the customer's authorization.
- Any required rework must be traceable to the original execution history.

Quality-control architecture may be defined in a separate ADR.

## 14. Relationship with Device Custody

Repair execution does not independently establish or transfer device custody.

Employees may perform work only when their access to the device and work environment is consistent with the applicable custody and operational rules.

Execution records may reference relevant custody information where necessary.

However, recording an employee as responsible for an execution activity must not automatically transfer device custody to that employee.

Custody and transfer records remain governed by ADR-012.

## 15. History, Corrections, and Auditability

Execution history must be traceable.

Significant events should include:

- Activity creation.
- Activity assignment or reassignment.
- Execution start.
- Execution completion.
- Interruption or inability to complete.
- Material changes to recorded execution information.
- Component usage and removal records.
- Scope-related exceptions.
- Relevant supervisory actions.

Audit records must follow ADR-009.

Historical execution information must not be silently overwritten or deleted through ordinary application workflows.

Where an error is discovered, the system should support an authorized correction that preserves the original information and records the correction.

The system should distinguish between:

- The original execution record.
- A subsequent correction.
- A new execution activity.
- A later assessment of the original work.

This is important for quality investigations, warranty claims, dispute resolution, and operational reporting.

## 16. Permissions and Security

Execution operations must respect organization isolation, branch access, and role-based authorization.

The application must enforce permissions server-side.

The initial permission model should distinguish relevant capabilities such as:

- View repair execution records.
- Assign or reassign repair work.
- Start execution activities.
- Record execution results.
- Record component usage.
- Correct execution records.
- Perform supervisory review.

Not every organization needs to expose these capabilities as independently configurable permissions from the beginning.

However, the architecture must avoid assuming that every employee can perform every execution operation.

Users must not be able to modify execution records belonging to another organization through manipulated identifiers, URLs, API requests, or file references.

Execution operations must respect the tenant-isolation principles defined in ADR-006.

## 17. Transactions and Consistency

Execution operations that modify related business records must preserve data consistency.

For example, recording actual component consumption may require coordination between:

- The execution record.
- The component usage record.
- The inventory movement.

Where these changes form one business operation, the application should use appropriate transactional boundaries.

A partial failure must not leave the system reporting that a component was consumed when the corresponding inventory operation failed, or vice versa.

Application services should coordinate these operations rather than allowing views or serializers to modify unrelated domain records independently.

The implementation should use database constraints and transactions where appropriate.

Concurrency-sensitive operations, including component consumption and execution state transitions, must be protected against conflicting updates.

## 18. Initial Implementation Scope

The initial implementation should provide:

1. Execution activities associated with repair tasks.
2. Employee responsibility and participation records.
3. Basic execution lifecycle states.
4. Structured descriptions of work performed.
5. Execution outcomes and explanations.
6. Recording of components and parts actually used.
7. References to relevant diagnostic findings.
8. Basic evidence association.
9. Scope and authorization validation.
10. Historical records and audit integration.
11. Appropriate permissions and organization isolation.

The initial implementation should avoid:

- A complex visual workflow designer.
- A comprehensive repair-procedure marketplace.
- Automatic repair execution planning.
- AI-based repair recommendations.
- Automated task creation from execution notes.
- Automatic customer authorization.
- A mandatory single-technician workflow.
- Advanced technician productivity scoring.
- A complex real-time collaboration engine.
- Direct hardware or robotics orchestration.

These capabilities may be evaluated later when actual operational requirements justify them.

## 19. Testing Requirements

The implementation must include tests covering at least the following cases:

### Authorization

- Execution cannot begin without valid customer authorization.
- Execution cannot exceed the authorized scope.
- Withdrawn or expired authorization prevents further unauthorized work.
- Additional work requires the appropriate authorization process.

### Task and Activity Relationships

- Execution activities belong to valid repair tasks.
- A task can have multiple execution activities.
- Activity completion does not automatically complete a repair task.
- Interrupted activities preserve their history.

### Assignment and Responsibility

- Assignment respects organization and branch access.
- Actual activity responsibility is recorded.
- Multiple employees can participate where permitted.
- Unauthorized users cannot modify execution records.

### Outcomes and Exceptions

- Unsuccessful and partially completed work is recorded accurately.
- Unexpected findings can be linked to diagnostic records.
- A new finding does not automatically authorize additional work.

### Components and Inventory

- Actual component usage is distinguishable from planned usage.
- Component records reference the relevant execution activity.
- Inventory operations preserve transactional consistency.
- Concurrent component consumption does not create inconsistent inventory records.

### Evidence and History

- Evidence is associated with the correct organization and repair records.
- Unauthorized users cannot access evidence.
- Corrections preserve original execution information.
- Significant execution events generate appropriate audit records.

### Security and Consistency

- Cross-organization access is rejected.
- Manipulated identifiers cannot bypass authorization.
- Execution state transitions are validated server-side.
- Concurrent operations cannot produce invalid execution states.

## Consequences

### Positive Consequences

- Repair execution becomes an explicit and traceable business capability.
- The system can distinguish authorized work from work actually performed.
- Employees and managers gain clearer responsibility and accountability.
- Unsuccessful and interrupted repairs remain understandable.
- Component usage can be connected to actual repair activities.
- Quality investigations and warranty claims gain access to structured execution history.
- Future automation and equipment integrations have a clear execution boundary.

### Trade-offs

- More structured records require additional employee input.
- Execution records and inventory movements require careful consistency management.
- The distinction between task status and execution status adds some domain complexity.
- Evidence storage and access control require deliberate implementation.

These trade-offs are justified by the operational importance of traceability, authorization, and repair quality.

## Alternatives Considered

### 1. Store All Repair Information in Task Notes

Rejected.

Free-text notes are useful for explanations but do not provide sufficient structure for execution states, employee responsibility, component usage, evidence association, or operational reporting.

### 2. Treat Task Completion as Proof of Execution

Rejected.

A task's lifecycle status cannot adequately represent the individual activities, interruptions, components, and outcomes involved in performing the repair.

### 3. Combine Execution and Quality Control

Rejected.

Performing work and independently evaluating its result are different responsibilities. Combining them would weaken the separation between execution and acceptance.

### 4. Build a Comprehensive Workflow Engine

Rejected for the initial implementation.

A configurable workflow engine would introduce unnecessary complexity before actual operational workflows are sufficiently understood.

The initial architecture should support structured execution activities and explicit state transitions.

## Implementation Guidance

Implementation should proceed incrementally:

1. Define the execution domain model and its relationship with repair tasks.
2. Implement authorization checks before execution operations.
3. Implement execution activity creation and state transitions.
4. Add employee responsibility and participation records.
5. Add structured execution outcomes and notes.
6. Integrate component usage with inventory services.
7. Add evidence association and secure access.
8. Integrate execution history with the audit trail.
9. Add appropriate permissions and tenant-isolation tests.
10. Connect completed execution work to the quality-control process when that capability is implemented.

The application layer should coordinate execution operations and enforce business rules.

Domain logic should remain independent of HTTP requests and presentation details.

The implementation should favor clear application services and explicit state transitions over excessive abstraction.

## Final Decision Principle

Repair execution is the controlled performance and recording of customer-authorized repair work.

It must preserve the distinction between what was authorized, what was actually performed, what happened to the device and its components, and whether the resulting repair passed quality control.

This separation is fundamental to Siyana's requirements for operational traceability, customer protection, accountability, and future extensibility.
