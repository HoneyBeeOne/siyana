# ADR-011: Quotation and Customer Authorization Architecture

- **Status:** Accepted
- **Date:** 2026-12-19
- **Decision owners:** Siyana project maintainers

## Context

Siyana must allow repair businesses to inspect devices, identify repair requirements, prepare quotations, and obtain customer authorization before performing repair work.

A single repair order may contain multiple repair tasks, each with different costs, procedures, parts requirements, and operational priorities.

Customers may approve some proposed repairs while rejecting others or postponing their decisions.

The system must therefore support independent authorization decisions for individual tasks while preserving the relationship between quotations, quotation revisions, repair tasks, customer decisions, and subsequent execution.

The authorization mechanism must also provide reliable historical evidence of what the customer agreed to, who recorded the decision, and which specific work was authorized.

This decision builds on ADR-009 (Audit Trail Architecture) and ADR-010 (Repair Order and Task Lifecycle).

## Decision

Siyana will implement a quotation and customer authorization mechanism with the following principles:

1. Quotations belong to repair orders.
2. Quotation items must be associated with specific repair tasks.
3. Changes to quotations create new revisions rather than overwriting historical revisions.
4. Customers may independently approve or reject individual repair tasks.
5. Each authorization must reference the exact quotation revision and authorized scope.
6. Authorization must be separate from payment and repair execution.
7. Repair execution must be prevented until the required authorization has been recorded.
8. Historical quotations and customer decisions must remain traceable.
9. Significant quotation and authorization events must be recorded through ADR-009's audit mechanism.

## Quotation Structure

A quotation represents a proposed commercial agreement for work associated with a repair order.

It must be associated with exactly one repair order.

A quotation may contain multiple quotation items, with each item associated with a specific repair task.

Quotation information should include, where applicable:

- Quotation reference.
- Associated repair order.
- Creation date.
- Creating employee.
- Quotation revision.
- Proposed repair tasks.
- Item descriptions.
- Quantities.
- Unit prices.
- Discounts.
- Taxes and other applicable charges.
- Total amounts.
- Currency.
- Estimated completion information, where appropriate.
- Validity period.
- Relevant terms and conditions.

The implementation should preserve sufficient detail to reconstruct the exact proposal presented to the customer.

### Task-Level Quotation Items

Each quotation item must identify the repair task to which it belongs.

This ensures that:

- Customers can make independent decisions about proposed repairs.
- Task-level costs can be calculated.
- Approvals can identify their exact scope.
- Rejected tasks do not affect authorization of unrelated tasks.
- Execution can be checked against the approved proposal.

Shared charges, discounts, or other commercial adjustments must have explicit allocation rules where they affect task-level totals.

The implementation must not make task-level authorization ambiguous because of quotation items that cannot be attributed to a particular task.

## Quotation Revisions

Quotation revisions must be preserved as separate historical records.

Once a revision has been presented to the customer, its contents must not be silently modified.

Changes to the proposal must create a new revision.

Each revision should preserve:

- Its revision identifier.
- Its associated repair order.
- Its quotation items and task associations.
- Its pricing information.
- Its terms and conditions.
- Its creation timestamp.
- The employee responsible for creating it.
- Its relationship to the previous revision.

Previous revisions must remain available for historical inspection.

### Material Changes

Material changes include, but are not limited to:

- Changes in repair scope.
- Changes in task quantities.
- Changes in price.
- Changes in parts or procedures that materially affect the proposed work.
- Changes to relevant terms and conditions.

A material change to an already authorized task must require renewed customer authorization before the changed work proceeds.

An existing approval must not silently extend to a new quotation revision when the authorized scope or material terms have changed.

Unchanged tasks may retain their previous authorization only where the system can establish that their approved scope and applicable terms remain unchanged.

The exact rules for carrying forward unaffected approvals must be enforced explicitly rather than assumed.

## Independent Task Authorization

Customer authorization must be recorded independently for each repair task.

A quotation may therefore contain several tasks with different customer decisions.

For example:

- Screen replacement: approved.
- Battery replacement: rejected.
- Charging-port repair: awaiting customer decision.

These decisions must coexist within the same repair order.

The system must not require customers to accept or reject an entire quotation as one indivisible proposal.

### Task Authorization States

The initial implementation should support conceptual authorization states such as:

- Pending customer decision.
- Approved.
- Rejected.
- Withdrawn.
- Expired or no longer actionable, where applicable.

The exact state names and transitions will be refined during implementation.

Authorization state must remain distinct from the operational state of the repair task.

For example, an approved task may still be awaiting parts or assignment.

A rejected task must not be treated as completed work.

### Partial Approval

Customers may approve some tasks and reject or postpone others.

The system must preserve each decision independently.

A decision concerning one task must not automatically affect unrelated tasks.

Approval of one task must never imply approval of:

- Another repair task.
- Newly discovered damage.
- Additional parts.
- Additional procedures.
- Work outside the approved scope.

A newly identified repair requirement must be represented by an appropriate task and undergo its own quotation and authorization process.

## Customer Authorization Records

Every authorization decision must create a historical record.

An authorization record should identify:

- The associated repair order.
- The relevant repair task.
- The quotation.
- The exact quotation revision.
- The approved or rejected scope.
- The decision.
- The decision timestamp.
- The person who made the decision.
- The person's relationship to the customer, where applicable.
- The employee who recorded the decision, when applicable.
- The authorization method.
- Relevant evidence or supporting records.

The system must distinguish between the person making the decision and the employee recording it.

For example, during an in-person interaction, an employee may record a customer's verbal approval.

The record must not incorrectly represent the employee as the customer or imply that the customer personally interacted with the software.

### Authorization Authority

Only the customer or a person with appropriate authority to represent the customer may make the authorization decision.

The implementation should support recording authorized customer representatives where applicable.

An employee must not independently authorize repair work on behalf of a customer merely because the employee has operational responsibility.

The system must preserve enough information to establish who provided the authorization and the basis on which they were permitted to do so.

### Authorization Evidence

The initial implementation will support in-person authorization recorded by an employee.

The system should preserve relevant evidence, such as:

- The employee recording the decision.
- The customer's identity or authorized representative.
- The authorization method.
- The date and time.
- The exact quotation revision.
- The approved task scope.
- Supporting notes or evidence, where appropriate.

The architecture should permit secure remote authorization methods in the future.

Remote approval may later include authenticated customer access and additional verification mechanisms.

However, remote authorization must use the same underlying authorization rules and historical records.

## Authorization and Repair Execution

Customer authorization and repair execution must remain separate processes.

An approved task is not automatically in progress.

An employee must not begin repair execution merely because a quotation exists or a customer has expressed general interest in the repair.

Before execution begins, the system must establish that:

- The task has the required customer authorization.
- The authorization applies to the exact proposed work.
- The authorization references the applicable quotation revision.
- The authorization has not been withdrawn or otherwise invalidated.
- Any additional operational requirements have been satisfied.

The system must reject attempts to execute unauthorized work through both the user interface and application-level business operations.

Authorization checks must not depend solely on hiding or disabling interface controls.

## Expiration and Validity

Quotations may have a defined validity period.

The system must preserve the validity information associated with each quotation revision.

Once a quotation revision expires, the system must not accept a new authorization against that expired revision.

Expiration must not silently convert a pending task into an approval or rejection.

Previously recorded authorization must remain historically visible.

Whether a previously approved authorization remains actionable after the quotation's stated validity period must be governed by the applicable quotation terms and explicit business rules.

The system must not assume that quotation expiration automatically authorizes additional charges or changes to the agreed work.

## Rejection and Subsequent Proposals

Customer rejection must be preserved as a historical decision.

Rejecting one task must not automatically reject other tasks in the quotation.

If the customer later changes their decision, the system must record a new explicit decision or authorization event.

It must not erase or overwrite the original rejection.

Where the proposed work or commercial terms have changed, the new proposal must use an appropriate quotation revision and renewed authorization.

This preserves the distinction between the customer's original decision and any subsequent agreement.

## Withdrawal of Authorization

Customers may request withdrawal of an existing authorization.

The system must distinguish between withdrawal before repair execution begins and withdrawal after execution has started.

### Before Execution

Where execution has not started, an authorized customer may withdraw the approval.

The system must:

- Record the withdrawal explicitly.
- Preserve the original approval.
- Identify the person requesting withdrawal.
- Record the timestamp and relevant context.
- Prevent subsequent execution under the withdrawn authorization.
- Create the appropriate audit event.

### After Execution Has Started

Once execution has started, withdrawal must trigger a controlled interruption process.

The system must not erase the original authorization or automatically treat the repair as though work never began.

The process should account for:

- Whether work can safely be interrupted.
- Work already performed.
- Parts already consumed or committed.
- Current device condition.
- Outstanding operational or commercial matters.
- The decision and responsible personnel handling the interruption.

The applicable commercial and legal treatment of work already performed must be defined through business policy and qualified legal review.

## Cancellation and Supersession

Quotations may be cancelled or superseded when they are no longer applicable.

Cancellation must preserve the original quotation and its revision history.

A cancelled or superseded quotation must not be used to authorize new repair execution.

Existing authorization records must remain available for historical inspection.

The system must distinguish quotation cancellation from customer rejection and authorization withdrawal because these events have different meanings.

## Authorization and Payment

Customer authorization must be separate from payment.

Approval means permission to perform the specified work.

It does not automatically indicate that:

- A deposit has been received.
- The full amount has been paid.
- A payment obligation has been settled.
- A refund has been issued.

Payment records and financial settlement will be handled through the appropriate financial and accounting workflows.

Where a business requires a deposit or another payment condition before execution, that condition must be represented as a separate operational requirement.

Payment must never be interpreted as implied authorization for additional or unrelated work.

## Security and Access Control

Quotation and authorization operations must respect the organization isolation and authorization rules established in ADR-006.

The system must ensure that:

- Employees can access only quotations belonging to organizations and branches they are authorized to access.
- Customers cannot access another customer's quotations or authorization records.
- Employees cannot fabricate customer authorization through ordinary operational permissions.
- Authorization records cannot be silently altered to expand approved scope.
- Changes to quotation revisions are subject to appropriate permissions.
- Authorization and withdrawal actions are attributable to identifiable actors.
- Access to historical authorization evidence is controlled.

The system must deny unauthorized operations by default.

## Auditability

Significant quotation and authorization events must be recorded through the audit mechanism established in ADR-009.

Events should include:

- Quotation creation.
- Quotation revision creation.
- Quotation cancellation.
- Quotation expiration.
- Customer approval.
- Customer rejection.
- Authorization withdrawal.
- Changes to authorized scope.
- Authorization-related exceptions.
- Attempts to execute unauthorized work, where appropriate.

Critical audit records must be written consistently with the business operation they describe.

Historical quotation revisions and authorization records must remain traceable.

The audit mechanism must not store credentials, authentication secrets, or unnecessary sensitive information.

## Testing Strategy

Tests should verify that:

- Quotations belong to the correct repair orders.
- Quotation items are associated with valid repair tasks.
- Quotation revisions preserve historical contents.
- Presented revisions cannot be silently modified.
- Material changes require renewed authorization.
- Partial approval and rejection are supported.
- Each task maintains an independent authorization decision.
- Approval references the exact quotation revision and scope.
- Approval of one task cannot authorize another.
- Newly discovered tasks require separate authorization.
- Authorization records identify the decision-maker and recording employee separately.
- Unauthorized employees cannot create customer approvals.
- Expired quotations cannot receive new approvals.
- Expiration does not silently approve or reject tasks.
- Rejections remain historically visible.
- Withdrawal before execution prevents subsequent execution.
- Withdrawal after execution begins triggers the controlled interruption process.
- Cancellation and supersession preserve historical records.
- Payment does not imply customer authorization.
- Unauthorized repair execution is rejected at the application level.
- Cross-organization and unauthorized branch access is rejected.
- Significant events create appropriate audit records.
- Historical authorization records cannot be silently modified to expand their scope.

## Consequences

### Positive

- Provides precise control over customer-authorized repair work.
- Supports independent task-level approval and rejection.
- Preserves historical quotation revisions.
- Prevents accidental expansion of approved repair scope.
- Separates customer consent from payment and execution.
- Provides traceable evidence of customer decisions.
- Supports future secure remote authorization.
- Improves dispute investigation and operational accountability.
- Establishes a foundation for more advanced commercial workflows.

### Trade-offs

- Requires more detailed relationships between quotations, revisions, quotation items, tasks, and authorization records.
- Partial approval introduces additional state-management complexity.
- Historical revision preservation requires careful implementation.
- Employees must accurately record in-person authorization.
- Withdrawal after execution begins requires a controlled operational process.
- Authorization evidence and retention require appropriate privacy and legal policies.

## Alternatives Considered

### One Approval for the Entire Quotation

Rejected because it does not adequately support independent task approval, rejection, and partial execution.

### Editable Quotations Without Revision History

Rejected because it would make historical customer agreements difficult to reconstruct and could silently change previously approved work.

### Approval Based Only on Repair Order Status

Rejected because a repair order can contain multiple tasks with different authorization decisions.

### Treating Payment as Authorization

Rejected because payment and permission to perform specific repair work are separate business events.

### Treating Employee Confirmation as Customer Consent

Rejected because an employee's operational authority does not automatically grant authority to approve work on behalf of a customer.

## Implementation Guidance

The initial implementation should:

- Establish quotations and immutable quotation revisions.
- Associate quotation items with explicit repair tasks.
- Support independent task-level authorization decisions.
- Preserve the exact revision and scope associated with every decision.
- Distinguish the customer decision-maker from the employee recording it.
- Support in-person authorization first.
- Preserve rejection and withdrawal history.
- Prevent execution without valid authorization.
- Separate authorization from payment.
- Support quotation expiration and cancellation.
- Record significant events through ADR-009's audit mechanism.
- Enforce organization, branch, and object-level access rules.

The exact data model, authorization state transitions, evidence-storage mechanism, and commercial policies will be refined during technical implementation.
