# ADR-030: Quotation Revisions and Task-Level Customer Authorization

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owners:** Siyana project maintainers
- **Related decisions:** ADR-006, ADR-009, ADR-010, ADR-011, ADR-018, ADR-029

## Context

ADR-011 establishes the business rules for quotations and customer authorization. Siyana now has first-class repair tasks, each belonging to one repair order, and can record inspection activities and supporting diagnostic findings.

The next implementation increment needs a concrete model for preparing a commercial proposal, presenting a stable revision to a customer, and recording independent customer decisions for individual tasks. It must preserve exactly what was offered and accepted without conflating quotation, authorization, payment, or repair execution.

The initial target market is Egypt. The first release will therefore use Egyptian pounds (EGP) only. The data model should make currency explicit so additional currencies can be introduced deliberately later, without pretending that multi-currency behavior is supported in the first release.

## Decision

Implement quotations as repair-order-level records with separately preserved revisions. Each quotation item belongs to exactly one repair task. Customer decisions are recorded independently per task and reference the exact issued quotation revision and the task's quoted scope.

The implementation must preserve historical proposals and decisions. It must not infer customer consent from quotation creation, quotation issuance, employee action, payment, or a repair-task status.

The initial workflow supports in-person decisions recorded by an employee. Remote customer authorization is outside this increment.

## Quotation and revision structure

A quotation is associated with exactly one repair order. It represents a series of proposals for the work on that order. Each revision is a distinct historical commercial proposal.

A quotation revision should preserve:

- Its parent quotation and repair order.
- A stable revision number or identifier.
- Its lifecycle state.
- Its currency.
- Its creation timestamp and creating employee.
- Its issue timestamp and issuing employee, when issued.
- Its validity deadline, when one is specified.
- Its terms and conditions as presented.
- Its item rows and all values needed to reconstruct the proposal.
- Its relationship to the preceding revision, when applicable.
- Its calculated subtotal, discounts, taxes/charges, and grand total.

The quotation-level record provides a stable identity/reference across revisions. Revision-specific content and lifecycle belong to the revision, not to mutable fields on the parent quotation.

A quotation revision may contain multiple items. Every item must reference one repair task belonging to the same repair order, organization, and operational branch as the quotation. An item must not refer to a task from another order.

An item should preserve a snapshot of the description and commercial values presented to the customer. Later edits to a repair task must not rewrite the historical quotation item.

## Commercial values and currency

The first release supports EGP only.

Currency must be an explicit field on the quotation revision and must use a stable currency code (for example, ISO 4217 code `EGP`). The application must reject unsupported currencies in this release rather than silently accepting or converting them.

Money must use decimal arithmetic with an explicit, consistent precision and rounding policy. Binary floating-point arithmetic must not be used for prices or totals. The policy for storage precision, displayed precision, and rounding must be centralized and tested.

Each quotation item should preserve, as applicable:

- Task association.
- Description snapshot.
- Quantity and unit of measure, where relevant.
- Unit price.
- Discount amount or rate and its interpretation.
- Tax or other charge amount/rate and its interpretation.
- Final line total.

The revision should preserve its subtotal, aggregate discounts, taxes/charges, and grand total. Totals must be calculated and validated server-side; browser-submitted totals are never authoritative.

Any quotation-level discount, tax, or charge that affects task-level authorization must have an explicit allocation to the affected task items. The system must not create an ambiguous shared amount that cannot be attributed to the approved task scope. Allocation and rounding rules must be deterministic and covered by tests.

Tax rates, tax applicability, and legally required invoice treatment must not be hard-coded as universal assumptions in the quotation workflow. The initial implementation should preserve the applicable amounts and descriptions used in the proposal; tax policy and compliance require appropriate Egyptian accounting/legal review. This ADR does not establish an invoicing or tax-accounting subsystem.

A quotation revision uses one currency throughout. Currency conversion, exchange rates, foreign-currency settlement, and mixed-currency quotations are excluded. A future multi-currency capability requires an explicit decision covering conversion, rate sources/timestamps, rounding, and settlement.

## Quotation lifecycle and immutability

The initial quotation revision lifecycle is:

- **Draft:** being prepared; editable by appropriately permitted employees.
- **Issued:** presented to the customer; commercial contents are frozen.
- **Expired:** validity has elapsed; no new customer decision may be recorded against it.
- **Cancelled:** withdrawn by the business; no new authorization may be based on it.
- **Superseded:** replaced by a later revision; no new authorization may be based on it.

The application must enforce permitted transitions through domain/application services. Interface controls alone are insufficient.

A draft may be edited while it remains a draft. Issuing a revision freezes its customer-facing content, including items, task associations, quantities, descriptions, prices, discounts, taxes/charges, totals, currency, and terms. An issued revision must not be edited in place.

A change to an issued proposal requires a new revision. The previous revision remains available and retains its original contents and events. Creating a new revision must not silently rewrite or erase prior customer decisions.

Issuing a quotation does not authorize any task. A customer decision can only be recorded against an issued, actionable revision that has not expired, been cancelled, or been superseded.

Expiration must be evaluated using a consistent server-side time policy. It prevents new decisions after expiry but does not silently approve or reject a task. Previously recorded decisions remain historically visible. Whether a prior approval remains actionable after expiry is governed by explicit business rules and applicable quotation terms; expiry must never expand the approved scope or authorize changed work.

Cancellation and supersession are business actions, not customer rejection or authorization withdrawal. Their reasons, actor, and timestamps must be recorded.

## Task-level authorization

Authorization is independent for each repair task. A customer may approve one task, reject another, and leave a third undecided within the same quotation revision.

Each authorization decision must identify:

- The repair order and repair task.
- The quotation and exact issued revision.
- The exact task quotation item or items covered by the decision.
- The decision (approved or rejected).
- The decision timestamp.
- The customer or authorized representative who made the decision.
- The employee who recorded the decision.
- The authorization method (initially in-person).
- Relevant relationship/authority information and supporting notes, where appropriate.

The decision-maker and recording employee are different domain roles and must be represented separately. An employee recording an in-person decision must not be represented as the customer.

The authorization must cover the exact quoted task scope. If a task has multiple quotation items, the implementation must make clear which items are included in the decision. The initial workflow should authorize the complete quoted scope of a task, not arbitrary unstructured portions of a line. If partial scope within a single task is needed later, it requires an explicit model and user experience.

An approval of one task does not authorize another task, additional damage, additional parts, new procedures, or work outside the quoted scope. A newly created task requires its own quotation item and explicit customer decision.

A pending decision is the absence of a decision for that task/revision; it must not be represented as an approval. Rejection is a historical customer decision and must not be erased. If a customer later changes their decision, record a new explicit decision event with its own actor and timestamp, subject to the applicable revision and workflow rules.

## Decision-maker and in-person recording

The initial implementation supports in-person authorization recorded by an employee.

The record must distinguish:
- The customer or representative who made the decision.
- The employee who entered the decision into Siyana.
- The method and time of the interaction.
- The quotation revision and task scope discussed.

Where a representative acts for the customer, the employee must record the representative's identity and stated basis/relationship for acting. The system must not treat an employee's ordinary operational permission as authority to consent on the customer's behalf.

This increment does not implement a full legal identity-verification or customer-representative registry. The business must apply an appropriate verification procedure and record sufficient context. More formal authority evidence and remote verification can be introduced through later decisions.

## Append-only decision history and withdrawal

Customer decisions are historical records. They must not be silently edited or deleted to change what the customer previously decided.

Withdrawal of an approval is a separate, explicit event/record that references the approval being withdrawn. It must identify the person requesting withdrawal, the employee recording it, the timestamp, and relevant context. The original approval remains visible.

Before execution starts, a valid withdrawal must prevent future execution under that approval.

After execution starts, withdrawal must enter a controlled interruption process. This quotation/authorization increment must preserve the withdrawal request and raise the condition for operational handling; it must not pretend that work already performed never happened. The detailed interruption workflow, parts reconciliation, and commercial/legal treatment are outside this increment and must be defined before execution workflows rely on post-start withdrawal.

A later approval must be a new explicit decision and must not overwrite the withdrawal history.

## Repair-task lifecycle and execution boundary

Quotation and authorization records remain separate from the operational status of `RepairTask`.

The quotation workflow may expose task states such as awaiting quotation or awaiting customer decision only through explicit, audited transitions. An approval must not automatically set a task to in-progress or imply that parts are available, an engineer is assigned, or work has started.

The initial quotation/authorization implementation must not enable repair execution. Before execution is implemented, a separate execution increment must enforce the authorization gate in application services: a task may start only when there is a valid, non-withdrawn approval for the exact applicable quoted scope and all other operational prerequisites are met.

No view, form, admin action, or direct service call may bypass that eventual application-level gate. Payment must not be used as a substitute for authorization.

## Permissions and organization/branch isolation

Introduce distinct permissions for the relevant operations. At minimum, the design separates:

- Creating and editing draft quotations.
- Issuing, cancelling, and superseding quotation revisions.
- Viewing quotations and historical revisions.
- Recording customer decisions.
- Recording authorization withdrawals.
- Viewing authorization history/evidence.

Exact permission identifiers and role assignments will be finalized during implementation. Permissions must be seeded without automatically granting them to existing roles.

Every operation must enforce organization, branch, repair-order, task, quotation, and revision consistency server-side. Users must not access or mutate records outside their authorized organization and branch scope. Customer-facing access is not part of this increment.

The decision-maker must not be confused with the authenticated employee actor. The employee actor must be authenticated and authorized to perform the recording operation.

## Auditability

Significant operations must create audit events through the shared audit service in the same database transaction as the corresponding state change.

Events should cover at least:

- Quotation creation.
- Draft revision changes, where retained as meaningful history.
- Revision issuance.
- Revision cancellation and supersession.
- Expiration, where an explicit persisted transition is used.
- Customer approval and rejection.
- Authorization withdrawal.
- Any permitted subsequent decision.
- Rejected attempts to perform prohibited transitions, where security/audit policy requires recording them.

Audit details should identify the relevant quotation, revision, task, and safe state/decision metadata. Do not duplicate unnecessary customer personal data or store credentials, payment-card data, or other sensitive secrets in audit details.

## Initial implementation scope

The initial implementation should be delivered in controlled increments:

1. Quotation and revision models, draft creation/editing, task-linked items, EGP money handling, server-side totals, and tests.
2. Issuance, immutable issued revisions, revision history, validity, cancellation, and supersession.
3. Append-only task-level approval/rejection records for in-person authorization, with separate decision-maker and employee recorder, plus permissions, audit, and branch/organization isolation.
4. Withdrawal records and the pre-execution authorization invalidation rule.
5. Repair-order and task detail presentation of quotation and decision history.

The implementation must not include payments, deposits, invoices, refunds, inventory reservation/consumption, repair execution, quality control, handover, remote customer approval, multi-currency support, or tax-accounting compliance functionality. Those remain separate workflows and decisions.

## Testing strategy

Tests must verify that:

- A quotation belongs to exactly one repair order.
- Every quotation item references a task from that same order, organization, and branch.
- EGP is accepted and unsupported currencies are rejected.
- Money calculations use decimal arithmetic and the defined rounding policy.
- Server-side totals cannot be overridden by submitted values.
- Shared discounts and charges are allocated deterministically to task scope.
- Draft revisions can be edited by authorized users.
- Issued revisions cannot be silently changed through services, views, or model-level paths used by the application.
- New proposals create new revisions and preserve prior contents.
- Expired, cancelled, and superseded revisions cannot receive new decisions.
- Expiration does not create an implicit decision.
- Task-level partial approval and rejection work independently.
- A decision references the exact issued revision and task scope.
- A decision for one task cannot authorize another task.
- The decision-maker and recording employee are separately identified.
- Employees without the required permission cannot record decisions.
- Rejections, subsequent decisions, and withdrawals preserve history.
- Withdrawal before execution prevents use of the withdrawn approval.
- Cross-organization, cross-branch, cross-order, and cross-task references are rejected.
- Significant actions create atomic audit events.
- Quotation or approval does not create payment or start repair execution.
- Historical records cannot be silently deleted or altered to expand approved scope.

## Consequences

### Positive

- Preserves the exact commercial proposal presented to the customer.
- Supports independent task-level decisions and partial approval.
- Makes EGP-only behavior explicit while leaving a clear extension point for future currencies.
- Separates the customer decision-maker from the employee who records the decision.
- Preserves rejection, approval, and withdrawal history.
- Provides a reliable foundation for a later execution authorization gate.
- Keeps payment, invoicing, and tax accounting outside the quotation/consent domain.

### Trade-offs

- Separate quotation, revision, item, and decision records add model and workflow complexity.
- Immutable revisions require explicit revision creation and history presentation.
- Task-level allocation of discounts and charges requires deterministic commercial rules.
- In-person authorization depends on employees accurately recording the customer or representative's decision.
- EGP-only support is intentionally restrictive until multi-currency requirements are designed.
- Withdrawal after execution starts requires a later operational interruption workflow.

## Alternatives considered

### One mutable quotation record

Rejected because editing a proposal after presentation would make it difficult to establish what the customer actually saw and accepted.

### One decision for the entire repair order or quotation

Rejected because it prevents independent task approval and rejection.

### Treating quotation issuance as customer consent

Rejected because issuing a proposal is a business action, not a customer decision.

### Treating payment as authorization

Rejected because payment and consent to perform specific work are distinct events.

### Multi-currency support from the first release

Deferred because the initial market and operating scope use EGP. Multi-currency behavior would introduce exchange-rate, rounding, and settlement requirements that are not needed for the first release.

## Implementation note

The architecture is accepted. Detailed money precision/rounding policy, quotation revision numbering and reference behavior, exact permission identifiers, and decision-maker/representative identity representation will be finalized in the corresponding implementation increment without weakening the invariants in this decision.
