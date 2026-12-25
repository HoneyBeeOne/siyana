# ADR-031: Customer Decisions and Task-Level Repair Authorization

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owners:** Siyana project maintainers
- **Related decisions:** ADR-006, ADR-009, ADR-010, ADR-011, ADR-014, ADR-020, ADR-029, ADR-030

## Context

Siyana can create and issue immutable quotation revisions for repair tasks. A repair order may contain several independently quoted tasks, and customers must be able to approve some tasks, reject others, and leave others undecided.

The quotation lifecycle is implemented, but the application does not yet persist customer decisions or a formal authorization record. Repair-task creation and quotation issuance do not authorize work. The next increment must record what the customer decided, identify the person who made the decision and the employee who recorded it, and provide a reliable authorization check for future repair execution.

The design must preserve the distinction between:

- A commercial proposal prepared and issued by the business.
- A decision made by the customer or an authorized representative.
- An authorization that permits a specific task scope to proceed.
- The operational work subsequently performed by repair staff.

The authorization record must be historically reliable. A later decision, withdrawal, quotation revision, or lifecycle transition must not rewrite what was previously recorded.

## Decision

Siyana will record customer decisions as immutable, task-level records tied to an exact issued quotation revision.

The initial implementation will support **in-person decisions recorded by an employee**. It will support approval and rejection, a separate authorization-withdrawal record, and an effective-authorization query that future execution services must use.

A decision applies to the complete set of quotation items for one repair task in one quotation revision. It does not apply to other tasks or to work outside those items.

A decision is not itself a repair execution event and must not start work, reserve parts, record payment, or imply that a task is operationally ready.

## 1. Domain concepts and relationships

The domain will distinguish the following concepts:

- **Decision-maker:** The customer or representative who communicated the decision.
- **Recording employee:** The authenticated Siyana user who recorded the interaction.
- **Customer decision:** An immutable approval or rejection for one task in one quotation revision.
- **Authorization withdrawal:** A separate immutable record that withdraws a previously recorded approval.
- **Effective authorization:** A derived result indicating whether a task currently has an actionable, non-withdrawn approval for its applicable quotation revision.

The decision-maker and recording employee are separate identities and must be stored separately. An employee must never be represented as the customer merely because that employee entered the decision.

A customer decision must reference:

- The repair order.
- The repair task.
- The quotation.
- The exact quotation revision.
- The customer decision outcome: approved or rejected.
- The customer or representative who made the decision.
- The employee who recorded it.
- The decision timestamp.
- The decision method.
- The representative's relationship to the customer, when applicable.
- Relevant notes or context.

The referenced quotation revision and task must belong to the same repair order, organization, and operational branch.

The decision must apply to the complete set of quotation items associated with that task in that revision. The immutable quotation revision is the source of the item descriptions and commercial terms. The implementation must reject a decision if that revision contains no item for the task.

The initial implementation will not support approving only selected quotation items within one task. If that capability is needed later, it requires an explicit partial-scope authorization model rather than an ambiguous free-text exception.

## 2. Decision-maker identity and recording method

The initial workflow supports in-person decisions recorded by an employee.

The record must capture the decision-maker's name. If the decision-maker is a representative rather than the customer, it must also capture the representative's stated relationship or authority basis.

The authenticated employee who records the decision is stored independently and is the actor used for permission checks and audit events.

The initial increment does not implement:
- Customer login or a customer-facing portal.
- Remote approval links or electronic signatures.
- OTP or identity verification.
- A formal customer-representative authority registry.
- Uploaded identity documents or signature evidence.

The business remains responsible for applying an appropriate in-person verification procedure. The application must not claim that recording a representative's statement constitutes independent legal verification.

The decision method must be explicit even though the initial supported method is in-person. This leaves room for future methods without implying they are already supported.

## 3. Decision rules

A decision may be recorded only when all of the following are true:

1. The employee is authenticated and has the dedicated decision-recording permission.
2. The employee has access to the organization and operational branch.
3. The repair order, task, quotation, and revision all belong to that same organization, branch, and repair order.
4. The quotation revision is currently in the **Issued** state.
5. The revision has not passed its validity deadline.
6. The revision contains at least one quotation item for the selected task.
7. The task has not been cancelled or otherwise made ineligible for customer decision under its lifecycle rules.

The server must enforce these rules inside the application service. Hiding or disabling a form control is not an authorization boundary.

A customer may approve one task and reject another task in the same revision. A task with no decision remains pending. The absence of a decision must never be interpreted as approval.

A rejection is a recorded customer decision, not a task cancellation or completion event. It does not authorize work.

An approval authorizes only the complete quoted scope for the referenced task in the referenced revision. It does not authorize:
- Another task in the same repair order.
- Additional parts, procedures, quantities, or services not included in the task's quoted items.
- Newly discovered damage or additional work.
- A changed scope or materially changed commercial proposal.
- Work on another device or repair order.

## 4. Decisions across quotation revisions

Every decision is tied to one exact quotation revision.

**The initial implementation will not carry decisions or approvals forward to a new revision.** Even if a task appears unchanged in a successor revision, it requires a new explicit customer decision against that successor revision before it can be considered authorized under that revision.

This is an intentional safety rule. The application will not infer customer consent by comparing descriptions, prices, or item rows.

When a revision is superseded, cancelled, or expired:
- Its decisions remain visible as historical records.
- Its approvals are no longer actionable for starting new work.
- No decision is copied to another revision.
- A new issued revision requires a new decision for each task that is to proceed.

A decision must not be recorded against a draft, superseded, cancelled, or expired revision.

For revisions with a validity deadline, a decision must be recorded before that deadline. Once an approval has been recorded, it remains historically valid as a customer decision, but it is not an actionable authorization after the revision expires.

These rules deliberately favor explicit renewed consent over inferred carry-forward behavior. Any future exception for demonstrably unchanged task scope requires a separate decision and a deterministic equivalence policy.

## 5. Append-only decision history

Customer decisions are historical facts and must not be edited or deleted to change what the customer previously communicated.

If a customer changes a rejection to an approval, or an approval to a rejection, the application records a new decision. The earlier decision remains available in the history.

The implementation must make the sequence unambiguous. A later decision for the same task and revision supersedes the earlier decision for determining the current decision outcome, but it does not erase or mutate the earlier record.

Decision creation must be serialized for the same task and quotation revision so concurrent submissions cannot produce an ambiguous ordering. The service must use a transaction and appropriate row locking or equivalent concurrency control.

A decision record must preserve its original decision-maker, recording employee, method, timestamp, outcome, and notes. These values must not be silently replaced by a later decision.

## 6. Authorization withdrawal

Withdrawing an approval is distinct from recording a rejection.

A withdrawal record must reference the specific approval being withdrawn and identify:
- The person requesting the withdrawal.
- The employee recording it.
- The timestamp.
- The reason or relevant context.

The original approval remains immutable and visible.

A withdrawal may be recorded only against an approval that has not already been withdrawn. Duplicate or conflicting withdrawals must be rejected.

A withdrawal invalidates that approval for future execution. A later customer approval must be recorded as a new decision and must satisfy the normal decision rules.

The initial implementation will support withdrawal only before repair execution has started. Because the execution workflow is not yet implemented, the service must establish the pre-execution boundary using the execution records available at implementation time. It must fail closed if it cannot establish that execution has not started.

Post-start withdrawal requests require a controlled interruption workflow. That workflow must account for work already performed, parts consumed or installed, device safety, and customer communication. It is outside this increment. The system must not represent an after-start request as though previously performed work never happened.

## 7. Effective authorization and execution boundary

Effective authorization is derived from the decision and quotation history; it is not a manually editable task status.

For the initial implementation, a task has effective authorization for a quotation revision only when:
- The latest applicable decision for that task and revision is an approval.
- That decision has not been withdrawn.
- The referenced quotation revision remains issued and has not expired.
- The approval still covers the complete task scope represented by that revision.
- The task remains eligible for execution under its own lifecycle rules.

A rejection, absence of a decision, withdrawal, expired revision, cancelled revision, or superseded revision means there is no effective authorization to start work under that revision.

A task may have historical approvals on older revisions. Those records remain visible but do not satisfy the authorization gate for a newer revision.

Future repair execution services must call a centralized authorization query or domain service. They must not reimplement partial checks in views or templates.

The execution boundary must be enforced in the application service that starts work. No view, form, admin action, background job, or direct service path may bypass it.

An approval does not imply that:
- Parts are available.
- A technician is assigned.
- Payment has been made.
- The task is operationally ready.
- Repair work has started or succeeded.

This ADR records customer authorization; the detailed execution workflow remains governed by ADR-014.

## 8. Repair-task lifecycle

Customer decisions and effective authorization remain separate from `RepairTask.status`.

Recording an approval or rejection must not directly start execution or silently advance a task through operational states.

The implementation may later add explicit, audited task transitions such as awaiting customer decision or ready to start. Those transitions must remain separate from the immutable decision records and must not be treated as the source of truth for customer consent.

A rejected task must not be treated as completed work. A task without a current effective approval must not be eligible to start.

## 9. Permissions and access control

Introduce dedicated permissions, seeded by migration but not automatically granted to existing roles.

At minimum, distinguish:
- `repairs.authorizations.record_decision`: record customer approval or rejection.
- `repairs.authorizations.withdraw`: record withdrawal of an approval.
- `repairs.authorizations.view`: view decision and withdrawal history.

Viewing authorization history must not imply permission to record decisions or withdrawals.

The service layer must enforce permissions and organization/branch scope independently of the UI. Every query and mutation must be scoped to the active organization and branch and validate all related records.

The recording employee must be an active authenticated organization member with the required permission. The decision-maker is a separately recorded customer or representative and is not authenticated as the Siyana employee.

Permission migrations must not assign the new permissions to existing roles automatically. Any role grants must be handled as a deliberate, separately approved configuration change.

## 10. Auditability

Decision and withdrawal operations must create audit events through the shared audit service in the same database transaction as the corresponding record.

Audit events should identify the repair order, task, quotation, revision, decision record, outcome, and safe method metadata.

At minimum, record:
- Customer approval.
- Customer rejection.
- Subsequent customer decision that supersedes an earlier decision.
- Authorization withdrawal.

Do not duplicate unnecessary customer personal information in audit details. The authorization records are the source for decision-maker details; audit events should use stable record identifiers and minimal operational metadata.

Failed permission checks and prohibited transitions must not create successful authorization records. Any security-event logging for denied attempts must follow the shared audit/security policy.

## 11. Initial implementation scope

Deliver this capability in controlled increments:

1. Add immutable customer-decision records for approval and rejection, tied to exact quotation revision and task.
2. Add decision-maker and representative details, separate recording employee, method, timestamp, and notes.
3. Add dedicated permissions, organization/branch-scoped application services, and transactional audit events.
4. Add immutable authorization-withdrawal records for approvals before execution starts.
5. Add centralized effective-authorization selectors/services and task/order detail history presentation.
6. Add comprehensive tests for domain invariants, permissions, branch isolation, revision lifecycle, withdrawal, concurrency-sensitive behavior, and audit history.

The implementation must not include remote approval, customer portal access, e-signatures, payments, invoicing, deposits, refunds, inventory reservation/consumption, repair execution activities, quality control, handover, or post-start interruption handling.

## 12. Testing requirements

Tests must verify that:

- Decisions can be recorded only against issued, unexpired quotation revisions.
- Decisions cannot be recorded against drafts, expired, cancelled, or superseded revisions.
- The selected task belongs to the quotation's repair order, organization, and branch.
- The task has at least one quotation item in the referenced revision.
- Approval and rejection are independent per task.
- A task without a decision is not authorized.
- Decision-maker identity is distinct from the authenticated recording employee.
- Representative relationship/context is preserved when applicable.
- A subsequent decision preserves the earlier decision and becomes the effective outcome.
- Decisions cannot be updated or deleted through application/model paths.
- A successor revision does not inherit an earlier decision.
- Expiry, cancellation, or supersession makes an approval non-actionable without erasing history.
- Withdrawal references a specific approval and preserves the original record.
- Duplicate withdrawal is rejected.
- Withdrawal prevents future execution authorization.
- Withdrawal is rejected after execution has started, with fail-closed behavior.
- Organization and branch boundaries are enforced on reads and writes.
- Missing permissions prevent the operation.
- Audit events are created atomically with successful decisions and withdrawals.
- Audit history remains correctly scoped to the repair order.
- No decision or withdrawal implicitly changes task execution state.

## Consequences

### Benefits

- Establishes an auditable record of what each customer or representative decided.
- Separates the person making a decision from the employee recording it.
- Prevents approval of one task from authorizing unrelated work.
- Prevents older approvals from silently carrying into revised proposals.
- Provides a centralized, testable authorization gate for future execution.
- Preserves historical decisions and withdrawals without destructive updates.
- Keeps customer consent separate from payment and operational execution.

### Trade-offs

- Requiring a fresh decision for every successor revision may create additional customer interactions.
- Immutable decision history requires a clear presentation of successive decisions.
- In-person recording depends on employees accurately capturing customer and representative details.
- Post-start withdrawal requires a later interruption workflow before it can be supported.

## Alternatives considered

### One mutable approval field on RepairTask

Rejected because it loses the quotation revision, decision-maker, recorder, and historical sequence that explain why a task was considered authorized.

### One decision for the entire quotation or repair order

Rejected because customers must be able to make independent decisions for each task.

### Automatically carry forward approvals to successor revisions

Rejected for the initial implementation because it requires a reliable policy for proving task scope and commercial terms are unchanged. The first release will require explicit decisions against each revision.

### Treat quotation issuance or payment as authorization

Rejected because issuance is a business proposal and payment is a financial event; neither proves that the customer approved the specific work.

### Mutate an approval into a withdrawn state

Rejected because it obscures the original approval event. Withdrawal will be a separate immutable record linked to the approval.

## Implementation note

This ADR is accepted. Exact model names, field names, permission identifiers, and UI placement may be refined during implementation, provided the invariants and boundaries in this decision are preserved.
