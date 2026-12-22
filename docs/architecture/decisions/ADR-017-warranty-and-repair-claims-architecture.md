# ADR-017: Warranty and Repair Claims Architecture

- **Status:** Accepted
- **Date:** 2026-12-20
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana must support warranty commitments associated with completed smartphone repair work.

After a device has been handed back to a customer, the customer may report a problem and request warranty service.

The reported problem may be related to:

- The original repair work.
- A replacement component installed during the repair.
- A component or function that was not part of the original repair.
- A pre-existing device condition.
- Accidental damage or external circumstances.
- An unknown or inconclusive cause.

The system must support evaluating these claims fairly, consistently, and transparently.

Warranty management must also preserve the distinction between:

1. A warranty commitment.
2. A customer's warranty claim.
3. The investigation and assessment of that claim.
4. The decision about coverage.
5. Any corrective work performed under an accepted claim.
6. Any additional work outside warranty coverage.

Warranty claims must not be treated as ordinary new repair orders because they have a direct relationship with previous work and may involve obligations that differ from ordinary paid repairs.

The architecture should support small repair businesses initially while remaining extensible to more sophisticated warranty policies and service arrangements.

## 2. Decision

Siyana will implement warranty management and claims as a distinct domain capability.

A warranty record will represent a commitment associated with completed repair work, a replacement component, or another explicitly defined covered subject.

A warranty claim will represent a customer's request to evaluate a reported problem under an existing warranty commitment.

Claim assessment must be explicit, traceable, and based on recorded evidence and applicable warranty terms.

The system must not assume that a reported problem is covered merely because the customer has an active warranty.

Likewise, it must not automatically reject a claim merely because the reported problem is not identical to the original customer complaint.

## 3. Warranty Ownership and Scope

### 3.1 Warranty Issuer

A warranty commitment must identify the organization responsible for issuing or honoring it.

The initial implementation will treat the repair organization as the issuer of its own repair warranties.

The architecture should remain extensible to other warranty issuers, such as:

- Component suppliers.
- Manufacturers.
- Authorized service partners.
- Other explicitly identified organizations.

Third-party warranty administration is outside the initial scope.

### 3.2 Warranty Subject

A warranty may cover:

- A completed repair task.
- A specific repair activity or category of work.
- A replacement component installed during a repair.
- A defined group of components or repair operations.
- Another explicitly described subject.

The warranty must identify what is covered rather than relying exclusively on the original repair order.

### 3.3 Task-Level Coverage

Warranty coverage should primarily be associated with the relevant repair task or component.

A repair order may contain multiple tasks, and not all tasks necessarily receive identical warranty coverage.

For example:

- A display replacement may carry a defined warranty period.
- A charging-port repair may have different coverage.
- A diagnostic service may carry no repair warranty.
- A customer-declined task must not receive a warranty for work that was never performed.

The system must not automatically extend coverage to unrelated tasks simply because they belong to the same repair order.

### 3.4 Organization Isolation

Warranty records and claims must belong to an organization.

An organization must not access or modify another organization's warranty commitments or claims without an explicitly authorized integration.

The implementation must follow ADR-006.

## 4. Warranty Terms and Conditions

### 4.1 Explicit Terms

A warranty must contain identifiable terms.

Depending on the warranty type, these may include:

- Warranty duration.
- Effective start date.
- Expiration date.
- Covered repair activities.
- Covered components.
- Coverage limitations.
- Exclusions.
- Required customer conditions.
- Special handling instructions.
- Issuing organization.
- Relevant warranty policy or template.

The system should not assume that every warranty has identical conditions.

### 4.2 Warranty Snapshots

Warranty terms must be preserved as they existed when the commitment was issued.

If an organization later changes its standard warranty policy, previously issued warranties must not silently inherit the new terms.

A warranty record should preserve a snapshot or immutable reference to the applicable terms.

Historical claims must be evaluated against the warranty terms that actually applied to the relevant commitment.

### 4.3 Warranty Duration

The system must support configurable warranty durations.

The duration may differ according to:

- Repair category.
- Replacement component.
- Organization policy.
- Explicit customer agreement.
- Applicable external warranty obligation.

The warranty start event must be explicitly defined.

The initial implementation should support a start date associated with the completion or handover of the covered repair work, according to the applicable policy.

A warranty must not silently start when the customer initially submits the device if the applicable terms establish a later event.

### 4.4 Expiration

The system must calculate and preserve warranty expiration information.

A claim's eligibility must be evaluated against the applicable warranty period and recorded dates.

The architecture should allow explicit policy rules for claims submitted near expiration, including any applicable submission deadline.

The system must not silently modify an existing warranty expiration date.

### 4.5 Changes and Corrections

Warranty terms may require correction when an administrative error is discovered.

Corrections must preserve the original information and record:

- The corrected information.
- The reason.
- The responsible actor.
- The timestamp.
- Any required authorization.

A correction must not be used to silently reduce or expand an existing customer commitment.

## 5. Warranty Issuance

### 5.1 Issuance Conditions

A warranty may be issued when the relevant repair work satisfies the organization's issuance requirements.

These may include:

- Completion of the covered repair task.
- Successful required quality-control assessment.
- Recording the installed replacement component, where applicable.
- Completion of the relevant handover process.

The implementation must respect the distinctions established by ADR-010, ADR-012, ADR-014, and ADR-015.

### 5.2 Independent Coverage Records

Warranty issuance must create an identifiable warranty record.

The record should reference:

- Organization.
- Customer.
- Device.
- Original repair order.
- Covered repair task or component.
- Issuance date.
- Start date.
- Expiration date.
- Applicable warranty terms.
- Issuing employee or authorized process.

### 5.3 Warranty Evidence

The customer should be able to receive a warranty reference or document.

The initial implementation may provide a printable or shareable warranty record.

The record should identify the covered work and relevant warranty conditions.

A customer should not need to reconstruct warranty coverage from internal repair notes.

### 5.4 No Automatic Warranty for Unperformed Work

The system must not issue warranty coverage for:

- Tasks that were never executed.
- Work that was rejected or cancelled.
- Components that were not installed.
- Work that failed required acceptance conditions.

Any exceptional warranty commitment must be explicitly recorded and authorized.

## 6. Warranty Claim Registration

### 6.1 Claim Creation

A warranty claim begins when a customer reports a problem and requests evaluation under an existing warranty.

A claim should reference the relevant warranty.

It must also identify the customer and device concerned.

### 6.2 Claim Information

A claim may record:

- Warranty reference.
- Original repair order and task.
- Customer.
- Device identification.
- Date and time reported.
- Customer-reported problem.
- Reported symptoms.
- Relevant circumstances.
- Photographs, videos, or other evidence.
- Device condition at claim intake.
- Employee receiving the claim.
- Current custody information.

The customer-reported problem must remain distinguishable from subsequent employee observations and technical findings.

### 6.3 Claim Registration Does Not Establish Coverage

Registering a claim does not mean that the claim has been accepted.

It only establishes that a customer has requested an evaluation.

The system must preserve this distinction in its statuses, user interface, and business rules.

### 6.4 Claim Reference

Each claim must have a unique reference within the organization.

The customer should be able to use this reference when communicating with the repair business.

### 6.5 Multiple Claims

A warranty may have more than one claim during its validity period.

The system must preserve separate claim histories.

A previously accepted or rejected claim must not prevent another legitimate claim from being registered.

However, duplicate submissions concerning the same reported incident may be linked or consolidated through an explicit administrative operation.

## 7. Claim Lifecycle

The initial architecture should support the following claim states:

1. **Submitted:** The customer has reported a problem.
2. **Under Review:** The organization is evaluating the claim.
3. **Awaiting Customer:** Additional customer information, authorization, or cooperation is required.
4. **Awaiting Inspection:** The device must be received or examined.
5. **Accepted:** The claim has been approved for the defined coverage.
6. **Partially Accepted:** Only some reported issues or requested work are covered.
7. **Rejected:** The claim has been denied, with a recorded reason.
8. **Withdrawn:** The customer has withdrawn the claim.
9. **Closed:** The claim process has concluded.

The implementation may refine these states when necessary, but state transitions must remain explicit.

A claim must not transition to an accepted or rejected state without the required decision record.

### 7.1 Claim Reopening

A closed claim may require reopening if new information or a procedural correction justifies further review.

Reopening must be an explicit, authorized operation.

The original decision and history must remain preserved.

A reopened claim must not silently erase previous decisions.

## 8. Claim Inspection and Diagnosis

### 8.1 Separate Assessment

Claim investigation must be distinct from the original repair diagnosis.

The organization must evaluate the device's current condition and the reported problem.

The assessment may involve:

- Visual inspection.
- Functional tests.
- Diagnostic procedures.
- Comparison with original inspection records.
- Comparison with original execution records.
- Review of installed components.
- Review of previous quality-control results.
- Relevant photographs or other evidence.

### 8.2 Evidence from Previous Work

The claim assessment should be able to reference relevant records from the original repair:

- Customer-reported symptoms.
- Initial device condition.
- Inspection findings.
- Diagnostic findings.
- Authorized repair scope.
- Execution activities.
- Components consumed.
- Quality-control results.
- Handover records.
- Warranty terms.

These records provide context but must not automatically determine the claim outcome.

### 8.3 Distinguishing Failure Causes

The system should support recording an assessment of the reported problem's relationship to the original repair.

Possible findings include:

- Confirmed relationship to original repair work.
- Confirmed replacement-component failure.
- Confirmed unrelated device failure.
- Confirmed external or accidental damage.
- Pre-existing condition.
- Multiple contributing causes.
- Inconclusive or unknown cause.

These findings are assessment results, not universal proof of responsibility.

### 8.4 Uncertainty

The system must support inconclusive findings.

Employees must not be forced to invent a definitive cause when available evidence is insufficient.

The assessment should record:

- What was examined.
- What was observed.
- What tests were performed.
- What remains uncertain.
- Why a conclusion could not be reached.

### 8.5 Inspection and Repair Authorization

Claim inspection and diagnosis must not automatically authorize corrective repair work.

Any repair work outside the applicable warranty commitment must follow the customer authorization principles in ADR-011.

## 9. Claim Decisions and Coverage

### 9.1 Explicit Decisions

A claim decision must identify the coverage determination.

Possible outcomes include:

- Fully covered.
- Partially covered.
- Not covered.
- Pending further investigation.

The claim's operational status and its coverage decision should remain distinguishable.

For example, a claim may be under review while its coverage decision remains pending.

### 9.2 Decision Record

A decision must record:

- Claim reference.
- Decision.
- Relevant warranty terms.
- Findings supporting the decision.
- Evidence considered.
- Decision-maker.
- Timestamp.
- Reason.
- Any limitations or conditions.
- Relevant approval, where required.

### 9.3 Partial Coverage

A claim may involve multiple reported problems or multiple covered components.

The system must support accepting only the covered portion.

For example, a display-related problem may be covered while a separately discovered charging issue is not.

The system must preserve the distinction between covered and uncovered work.

### 9.4 Rejection

A rejected claim must include an understandable reason.

Possible reasons may include:

- Expired warranty.
- Reported problem outside the defined coverage.
- Excluded damage.
- Confirmed unrelated failure.
- Other explicitly documented grounds.

The system should allow the organization to provide the customer with a suitable explanation.

A rejection must not be based solely on an employee's unsupported assumption.

### 9.5 Goodwill Decisions

An organization may choose to assist a customer even when a claim is not covered.

Such assistance must be recorded as a goodwill decision rather than falsely representing the work as contractually covered.

The system should distinguish:

- Warranty-covered work.
- Goodwill work.
- Paid work.
- Other explicitly authorized arrangements.

This distinction is important for operational reporting and future analysis.

### 9.6 Exceptions and Overrides

Authorized personnel may need to approve exceptions to ordinary warranty rules.

An exception must record:

- Applicable warranty rule.
- Reason for the exception.
- Requesting employee.
- Authorizing employee.
- Timestamp.
- Scope of the exception.
- Relevant evidence.

An exception must not silently modify the original warranty terms.

## 10. Warranty Repair Execution

### 10.1 Separate Corrective Work

When a claim is accepted, the required corrective work must be represented through traceable repair activities.

The system must link those activities to the warranty claim and the original repair work.

Warranty repair execution remains governed by ADR-014.

### 10.2 Warranty Repair Scope

The accepted claim decision must define the scope of covered corrective work.

Employees must not assume that acceptance authorizes unrelated repairs.

Additional findings outside the accepted coverage must be handled separately.

### 10.3 Inventory Integration

Replacement components consumed during warranty repair must be recorded through the inventory capability established by ADR-016.

The system must preserve:

- Inventory item.
- Quantity.
- Batch or serial identification, where applicable.
- Related warranty claim.
- Related corrective repair task.
- Execution activity.
- Responsible employee.

Warranty-covered consumption must remain distinguishable from ordinary paid repair consumption.

### 10.4 No Automatic Reversal of Original Consumption

A warranty claim does not automatically reverse the inventory consumption recorded during the original repair.

If a defective component is physically removed or returned, the relevant custody and inventory operations must be explicitly recorded.

The original consumption history must remain intact.

### 10.5 Quality Control

Corrective work under warranty must undergo applicable quality-control procedures.

The requirements established by ADR-015 continue to apply.

A warranty claim must not be marked successfully resolved merely because corrective work was recorded as completed.

### 10.6 Customer Handover

The device must follow the custody and handover principles established by ADR-012.

Completion of warranty repair does not automatically establish customer acceptance or device handover.

## 11. Paid and Uncovered Work

A customer may request additional work while a warranty claim is being investigated or resolved.

The system must distinguish covered work from additional paid work.

Paid work must:

- Have an explicit scope.
- Receive the required customer authorization.
- Have its own quotation and approval records where applicable.
- Be linked to the relevant repair activities.
- Have corresponding inventory consumption recorded.

ADR-011 governs quotations and customer authorization.

The organization must not silently charge a customer for work represented as warranty-covered.

Likewise, the existence of an accepted warranty claim must not automatically make unrelated work free of charge.

## 12. Device Custody and Customer Protection

Warranty claims may require the customer to return the device to the organization.

The intake process must preserve device custody information in accordance with ADR-012.

The system should record:

- Device condition at claim intake.
- Accessories received, where relevant.
- Physical location.
- Responsible employee.
- Customer-reported damage or concerns.
- Relevant photographs or evidence.
- Custody transfers.
- Customer handover.

The system must distinguish the device's condition at original repair intake from its condition at warranty claim intake.

This is important when evaluating new damage or changed circumstances.

## 13. Warranty History and Auditability

Warranty and claim operations must be traceable.

The system should preserve:

- Warranty issuance.
- Warranty terms and applicable versions.
- Warranty corrections.
- Claim registration.
- Claim assignment.
- Inspection and diagnosis records.
- Evidence additions.
- Decision history.
- Exceptions and overrides.
- Reopening and closure.
- Corrective repair activities.
- Inventory consumption and returns.
- Quality-control outcomes.
- Customer handover.

Important operations must integrate with the application-level audit architecture established by ADR-009.

Claim records must not silently overwrite earlier findings or decisions.

A later accepted claim must not erase an earlier rejection, and a later rejection must not erase an earlier acceptance.

Corrections must preserve the original record and identify the actor, reason, and timestamp.

Credentials, authentication tokens, and unnecessary sensitive customer information must not be stored in claim records or audit details.

## 14. Permissions and Organization Isolation

The architecture should distinguish permissions for:

- Viewing warranty records.
- Issuing warranties.
- Correcting warranty information.
- Registering claims.
- Viewing claim evidence.
- Performing claim inspections.
- Recording diagnostic findings.
- Making coverage recommendations.
- Accepting claims.
- Rejecting claims.
- Approving exceptions.
- Reopening claims.
- Managing warranty corrective work.
- Viewing warranty and claim reports.

The implementation should allow organizations to assign claim decision authority separately from ordinary repair execution permissions.

Higher-risk or exceptional decisions may require additional approval.

Permissions must be enforced server-side.

Organization and branch boundaries must be respected.

The implementation must follow ADR-006 and ADR-009.

## 15. Transactional Consistency and Data Integrity

Warranty and claim operations must preserve consistency.

The implementation must ensure:

- Warranty issuance references valid completed work or an explicitly authorized exception.
- Warranty terms remain historically identifiable.
- Claim registration references the correct warranty and customer/device context.
- Claim decisions cannot be applied twice through duplicate requests.
- Accepted corrective work references the appropriate claim.
- Inventory consumption remains consistent with corrective repair execution.
- Quality-control requirements are not bypassed.
- Claim corrections preserve original records.
- Unauthorized users cannot alter decisions or warranty commitments.

Related operations must use appropriate database transactions and concurrency controls.

The system must prevent stale requests from silently overwriting newer decisions.

## 16. Reporting and Operational Insight

The initial architecture should support basic warranty reporting.

Useful information may include:

- Number of warranties issued.
- Number of claims submitted.
- Claims accepted, partially accepted, and rejected.
- Claims awaiting review.
- Claims by repair category.
- Claims by replacement component.
- Time required to resolve claims.
- Repeat failures associated with particular repair activities or parts.
- Warranty-related inventory consumption.
- Goodwill work.
- Warranty-related rework.

Reports should support operational improvement without treating raw claim counts as automatic measures of employee performance.

A claim may arise from several causes, and attribution requires appropriate evidence.

Advanced reliability analytics and statistical quality-management capabilities are outside the initial scope.

## 17. Initial Implementation Scope

The initial implementation should include:

1. Organization-scoped warranty records.
2. Task-level and component-level coverage references.
3. Explicit warranty duration and start/end dates.
4. Historical warranty terms.
5. Warranty issuance linked to completed repair work.
6. Customer warranty claim registration.
7. Claim lifecycle and explicit state transitions.
8. Claim inspection and diagnostic records.
9. Evidence linked to claims.
10. Explicit coverage decisions and reasons.
11. Partial acceptance and rejection.
12. Goodwill decisions and authorized exceptions.
13. Corrective repair activities linked to claims.
14. Inventory integration.
15. Quality-control integration.
16. Custody and handover integration.
17. Permissions and organization isolation.
18. Audit history.
19. Basic warranty and claim reporting.

The implementation should remain practical for a small repair operation.

## 18. Deferred Capabilities

The following capabilities are intentionally outside the initial scope:

- Manufacturer-wide warranty administration.
- Cross-organization warranty networks.
- Automated third-party warranty verification.
- Complex insurance or extended-warranty products.
- Automated legal interpretation of warranty terms.
- AI-based automatic claim acceptance or rejection.
- Advanced fraud-detection systems.
- Automated component failure prediction.
- Complex appeals and dispute-resolution workflows.
- Automated supplier reimbursement claims.
- Comprehensive warranty cost accounting.
- Advanced statistical reliability analysis.
- Customer self-service warranty portals.
- Automated integration with manufacturer diagnostic systems.

These capabilities may be considered later when actual operational requirements justify them.

## 19. Testing Requirements

Warranty implementation must include tests for:

### Warranty Issuance
- Warranties are linked to the correct organization and repair task.
- Warranty terms are preserved.
- Start and expiration dates are calculated correctly.
- Unperformed work does not receive ordinary warranty coverage.
- Corrections preserve previous information.

### Claim Registration
- Claims reference valid warranties.
- Claims are associated with the correct customer and device.
- Multiple claims can reference the same warranty.
- Duplicate submissions can be identified and handled explicitly.
- Expired warranties follow the applicable policy.

### Claim Assessment
- Inspection findings remain distinct from customer-reported problems.
- Claims can be inconclusive.
- Previous inspection, execution, and QC records can be referenced.
- Partial coverage works correctly.
- Rejections require documented reasons.
- Goodwill decisions remain distinct from contractual coverage.

### Corrective Work
- Accepted claims authorize only their defined scope.
- Additional paid work follows customer authorization rules.
- Warranty repair execution references the relevant claim.
- Inventory consumption is correctly linked.
- Failed QC does not silently resolve a claim.
- Customer handover follows custody rules.

### Security and Audit
- Organization isolation is enforced.
- Decision permissions are enforced.
- Unauthorized warranty changes are rejected.
- Exceptions and overrides are traceable.
- Previous decisions remain preserved.
- Sensitive information is not unnecessarily recorded.

### Concurrency
- Duplicate decisions do not create conflicting outcomes.
- Concurrent updates cannot silently overwrite claim history.
- Warranty issuance and claim registration remain transactionally consistent.

## 20. Alternatives Considered

### Alternative A: Treat Warranty Claims as Ordinary Repair Orders

This approach is simple but does not preserve the relationship between the original repair, warranty commitment, claim investigation, and coverage decision.

It also makes warranty reporting and responsibility tracking difficult.

Rejected because warranty claims require their own lifecycle and decision history.

### Alternative B: Automatically Accept Claims During the Warranty Period

This would simplify customer handling but ignore exclusions, unrelated failures, accidental damage, and other coverage conditions.

Rejected because an active warranty does not establish that every reported problem is covered.

### Alternative C: Store Warranty Conditions Only as Free-Text Notes

This is flexible but makes coverage evaluation, expiration handling, reporting, and historical consistency difficult.

Rejected because warranty commitments need structured, identifiable terms.

### Alternative D: Combine Claim Assessment and Corrective Repair Execution

This would blur the distinction between evaluating whether work is covered and performing the work itself.

Rejected because coverage decisions and repair execution have different responsibilities and permissions.

## 21. Consequences

### Positive Consequences

- Warranty commitments become identifiable and traceable.
- Customers can reference explicit coverage records.
- Claims have a defined lifecycle.
- Coverage decisions are based on recorded terms and evidence.
- Partial acceptance and goodwill decisions are supported.
- Warranty corrective work remains linked to original repairs.
- Inventory and quality-control records remain consistent.
- Organizations gain useful warranty and reliability information.
- Future supplier and manufacturer integrations have a clear foundation.

### Trade-offs

- Warranty management introduces additional domain concepts and workflows.
- Historical warranty terms require careful preservation.
- Claim investigations require structured evidence and decision records.
- Separate claim and repair lifecycles introduce additional relationships.
- Organizations must define their warranty policies before the system can evaluate them consistently.

These trade-offs are accepted because warranty handling is an important part of customer protection, repair accountability, and long-term operational reliability.

## 22. Implementation Guidance

The implementation should follow existing architectural principles:

- Modular monolith.
- Clear domain and application boundaries.
- Server-side business rules.
- PostgreSQL transactions and integrity constraints.
- Explicit permissions and organization isolation.
- Application-level auditability.
- Automated tests for critical business and security rules.

Warranty and claim operations should be exposed through application services rather than scattered across views, serializers, or model signals.

Warranty claims must remain distinct from repair execution, while integrating with the existing repair, inventory, quality-control, and custody capabilities.

Implementation should proceed incrementally, beginning with warranty issuance and claim registration before introducing more advanced assessment and reporting capabilities.

## 23. Final Decision Principle

A warranty is a defined commitment associated with completed repair work or another explicitly covered subject.

A warranty claim is a request to evaluate whether a reported problem falls within that commitment.

The existence of a warranty does not automatically establish coverage, and a claim decision must be based on applicable terms, recorded findings, and traceable evidence.

Warranty assessment, corrective repair execution, quality control, and customer handover must remain distinct responsibilities while preserving their relationships and operational history.
