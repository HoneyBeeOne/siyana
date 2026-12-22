# ADR-021: Customer Support, Complaints, and Service Recovery Architecture

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decision owners:** Siyana project maintainers
- **Related decisions:** ADR-006, ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013, ADR-014, ADR-015, ADR-017, ADR-018, ADR-019, ADR-020

## 1. Context

Siyana manages the lifecycle of repair services, including customer records, devices, repair orders, quotations, authorization, custody, diagnostics, repair execution, quality control, warranties, financial transactions, and customer communications.

These capabilities create several situations in which a customer may need assistance beyond the normal repair workflow.

Examples include:

- Asking about an existing repair order.
- Requesting clarification about a quotation or service decision.
- Reporting a delay or an unsatisfactory customer experience.
- Complaining about communication, staff conduct, pricing, or handling of a device.
- Reporting a problem after a device has been handed back.
- Requesting assistance with an existing warranty claim.
- Disputing a service outcome or requesting further investigation.
- Requesting a goodwill gesture or another form of service recovery.

Customer communications provide channels through which these interactions occur. However, a communication record alone does not provide sufficient structure for managing an issue from initial receipt through investigation and resolution.

Warranty claims, repair orders, financial transactions, and quality-control records each manage their own domain responsibilities. None should become a general-purpose customer support system.

Siyana therefore needs a distinct capability for managing customer support cases, complaints, investigations, and service recovery.

The design must avoid duplicating existing business records or allowing support staff to bypass the rules governing other capabilities.

## 2. Problem Statement

How should Siyana represent, assign, investigate, track, escalate, and resolve customer support issues and complaints while maintaining clear boundaries between support management and the underlying operational capabilities?

The architecture must address:

1. Support inquiries that do not constitute complaints.
2. Formal or informal customer complaints.
3. Case ownership, assignment, prioritization, and escalation.
4. Investigation and evidence collection.
5. Relationships between cases and existing business records.
6. Resolution proposals and service recovery actions.
7. Customer communication throughout the case lifecycle.
8. Permissions, auditability, privacy, and organization isolation.
9. Multiple cases concerning the same customer, device, or repair order.
10. Traceable closure and reopening without losing historical information.

## 3. Decision

Siyana will implement a dedicated **Customer Support and Service Recovery capability**.

This capability will manage support cases as first-class, organization-scoped business records.

It will provide:

- Support inquiry management.
- Complaint registration and classification.
- Case ownership and assignment.
- Prioritization and escalation.
- Investigation records and evidence references.
- Links to relevant customer, device, repair, warranty, communication, and financial records.
- Resolution proposals and outcomes.
- Service recovery coordination.
- Customer-facing communication history through ADR-020.
- Auditable case lifecycle transitions.

The capability will coordinate with other modules through their established application services and domain boundaries.

It will not replace or duplicate the authoritative records maintained by those modules.

## 4. Core Concepts

### 4.1 Support Case

A support case represents a tracked customer-related issue, inquiry, request, or complaint requiring attention.

A case belongs to exactly one organization.

A case must have:

- A unique organization-scoped identifier.
- A case category.
- A current status.
- A priority.
- A creation timestamp.
- A creator or recorded source.
- An accountable owner or an explicit unassigned state.
- A recorded description of the issue.
- A history of significant lifecycle events.

A case may reference one or more existing business records.

A case may be created before a customer or device has been identified or verified.
Customer and device references are optional until the relevant identity is established.
The absence of a verified identity must be represented honestly rather than filled
with an assumed identity.

A case may be linked to another case when the records concern the same underlying
issue. Such relationships must preserve each case's independent history.

A case is not itself a repair order, warranty claim, invoice, payment, or communication.

### 4.2 Inquiry

An inquiry is a request for information, assistance, clarification, or guidance.

Examples include:

- Asking when a repair may be completed.
- Asking how a warranty works.
- Requesting clarification about a quotation.
- Asking about available services.
- Requesting an update about an existing case.

An inquiry does not automatically imply dissatisfaction or a complaint.

An inquiry may be resolved through a response without requiring an investigation.

### 4.3 Complaint

A complaint records an expression of dissatisfaction concerning a service, product, interaction, decision, or outcome.

Examples include:

- Dissatisfaction with repair quality.
- Dissatisfaction with a delay.
- Disagreement about a quotation or charge.
- A concern about device custody or handling.
- Dissatisfaction with communication or employee conduct.
- A report that a device is experiencing a problem after service.

A complaint is a classification of a support case, not a separate replacement for the case record.

The organization may record a complaint even when the facts have not yet been verified.

Recording a complaint must not imply that the organization has accepted the customer's allegations or determined responsibility.

### 4.4 Case Reporter

The case reporter is the person or source through which an issue was received.

The reporter may be:

- A registered customer.
- A person acting on behalf of a customer.
- An employee recording an interaction.
- An unidentified or unverified external contact.
- An authorized organizational representative.

The reporter is not necessarily the device owner, repair-order customer, requester, or person authorized to make decisions about a repair.

Identity and authority must be established through the relevant existing capabilities and procedures.

### 4.5 Case Owner

The case owner is the employee or authorized organizational role accountable for coordinating the case.

Ownership is distinct from:

- The employee who created the case.
- The employee who performed an investigation.
- The employee who performed a repair.
- The employee who made a financial adjustment.
- The employee who communicated with the customer.

A case may involve multiple participants while retaining one accountable owner.

The organization may permit an explicit unassigned state for newly created cases, but it must remain visible for operational follow-up.

### 4.6 Investigation

An investigation is a recorded effort to understand the reported issue.

It may include:

- Review of existing business records.
- Employee observations.
- Customer-provided information.
- Internal findings.
- Evidence references.
- Questions requiring clarification.
- Findings from another authorized capability.

An investigation does not independently authorize repair work, change a warranty decision, approve a refund, or establish customer acceptance.

### 4.7 Resolution

A resolution records the organization's response and disposition of a case.

Possible outcomes include:

- Information provided.
- Explanation or clarification provided.
- Issue resolved through an existing operational process.
- Corrective action requested.
- Warranty claim initiated or updated.
- Financial adjustment requested and processed through the financial capability.
- Goodwill action approved and fulfilled.
- Complaint not substantiated.
- Complaint partially substantiated.
- Complaint substantiated.
- No further action justified.
- Customer withdrew the request.
- Case closed for another explicitly recorded reason.

The selected outcome must be supported by a recorded explanation.

### 4.8 Service Recovery Action

A service recovery action is an approved action intended to address a poor customer experience or restore customer confidence.

Examples include:

- An apology or explanation.
- Expedited review or handling.
- A follow-up inspection.
- A goodwill service.
- A discount or financial adjustment.
- A replacement or other approved remedy.
- Additional customer assistance.

A proposed service recovery action is not equivalent to an approved or completed action.

Any action involving another business capability must be authorized and executed through that capability.

### 4.9 Intake Channel

The intake channel records how the organization received or created the case.

Examples include:

- Telephone.
- In person.
- WhatsApp or another messaging service.
- Email.
- Website or customer application.
- Employee-created.
- Another explicitly identified channel.

The intake channel is case-source information. It is not a substitute for the communication records maintained under ADR-020.

The system must distinguish a known channel from an unknown or unverified source. It must not infer a channel merely from the existence of a communication record.

### 4.10 Duplicate Case Relationship

Cases may be linked when they represent duplicate reports of the same underlying issue.

The relationship should allow the organization to identify a primary case for coordinated handling while retaining the individual records.

Designating a primary case must not delete, silently merge, or overwrite the history of another case.

A case identified as a duplicate may be closed with an explicit duplicate-case outcome and a reference to the primary case.

The relationship, its creation, and any subsequent correction must be auditable.

Duplicate-case relationships must enforce the following integrity constraints:

- Both cases must belong to the same organization.
- A case must not be designated as a duplicate of itself.
- Relationships must not create circular duplicate references.
- A primary case must not be deleted while other cases depend on it as their
  designated primary case. Any future archival or consolidation process must
  preserve the relationship and historical references.

## 5. Case Classification

### 5.1 Categories

The initial implementation should support configurable or extensible case categories.

Suggested initial categories include:

- General inquiry.
- Repair-status inquiry.
- Quotation or pricing concern.
- Repair-quality complaint.
- Warranty-related concern.
- Delay or service-time complaint.
- Device custody or handling concern.
- Communication complaint.
- Staff conduct complaint.
- Payment or billing concern.
- Service request.
- Other.

The system must allow a case category to be changed when new information clarifies the nature of the issue.

Category changes must be recorded in the case history.

### 5.2 Complaint Classification

The system must distinguish between an ordinary inquiry and a complaint.

A case may initially be recorded as an inquiry and later classified as a complaint.

A complaint may also be recorded immediately when the initial report clearly expresses dissatisfaction.

Changing the classification must preserve the original information and the classification history.

### 5.3 Priority

Cases must support an explicit priority.

The initial priority levels should be configurable or represented by a small stable set, such as:

- Low.
- Normal.
- High.
- Urgent.

Priority reflects operational attention requirements.

It must not be confused with:

- Complaint validity.
- Customer importance.
- Financial value.
- Warranty eligibility.
- Repair severity.

Priority changes must be recorded with their reasons.

### 5.4 Severity and Risk

Priority alone may not sufficiently describe the nature of a case.

The system may support separate severity or risk classifications when justified by operational needs.

Examples include:

- Potential device damage.
- Suspected loss of customer property.
- Privacy or security concern.
- Repeated service failure.
- Potential legal or regulatory concern.

These classifications must not automatically determine fault or liability.

## 6. Case Lifecycle

### 6.1 General Principles

Case lifecycle states must represent the actual support-management process.

They must not duplicate the lifecycle states of repair orders, warranty claims, payments, or other business records.

The lifecycle must preserve history rather than overwrite prior decisions.

### 6.2 Initial States

The initial implementation should support the following conceptual states:

- **Open:** The case has been registered and requires attention.
- **In Progress:** The case is actively being handled.
- **Waiting for Customer:** Additional information or action is required from the customer.
- **Waiting for Internal Action:** The case depends on an internal employee or another organizational capability.
- **Escalated:** The case requires attention from a higher authority or designated role.
- **Resolved:** A resolution has been recorded, but closure may still require confirmation or follow-up.
- **Closed:** The case has been formally closed.

Assignment is independent of lifecycle status. A case may be assigned or unassigned
while remaining in an otherwise valid lifecycle state.

The implementation may use a simpler initial state model if it preserves the distinctions necessary for operational control.

### 6.3 State Transitions

State transitions must be explicit and validated.

The application must prevent invalid transitions.

Examples:

- A newly created case may remain unassigned or be assigned while Open.
- An assigned case may enter active handling without assignment itself changing
  the lifecycle status.
- An active case can wait for customer information.
- A waiting case can resume when the required information is received.
- A case may be escalated when its current handling authority is insufficient.
- A case may be resolved when an outcome is recorded.
- A resolved case may be closed after applicable follow-up.
- An authorized employee may reopen a resolved or closed case when new information
  or a continuing issue justifies further handling. Reopening returns the case to
  an appropriate active state, such as Open or In Progress.

The system must record the actor, timestamp, previous state, new state, and relevant reason for significant transitions.

### 6.4 Closure

A case must not be closed without a recorded closure outcome.

Closure should require:

- A resolution or closure reason.
- A responsible employee or authorized actor.
- A closure timestamp.
- Relevant supporting references where applicable.

Closure does not imply that every related repair, warranty, or financial process is complete.

A case may be closed while an independently tracked process continues, provided the closure reason clearly explains the relationship.

### 6.5 Reopening

Reopening is a recorded lifecycle event, not a permanent case status.

A case may be reopened when:

- The customer reports that the issue remains unresolved.
- New evidence changes the assessment.
- A previously agreed action was not completed.
- A related issue requires renewed investigation.

Reopening must return the case to an appropriate active state, such as Open or
In Progress, according to the work required.

Reopening must not erase or overwrite the previous resolution or closure history.

The system must record:

- The actor who reopened the case.
- The timestamp.
- The reason.
- The previous status.
- The resulting active status.

The case history must preserve the earlier resolution and closure events.

## 7. Case Assignment and Escalation

### 7.1 Assignment

Cases may be assigned to eligible employees.

Assignment is independent of the case lifecycle. Assigning, reassigning, or
unassigning a case must not by itself change its lifecycle status. A case may
remain Open while assigned, and a case in another valid state may be reassigned
without an implicit status transition.

The assignment model should support:

- Individual ownership.
- Assignment to an authorized support team or organizational role, if teams are introduced.
- Reassignment.
- Unassignment.
- Assignment history.

An employee's ability to receive a case does not automatically grant authority to approve financial, warranty, repair, or other restricted actions.

### 7.2 Ownership and Participants

The case owner is accountable for coordination.

Other employees may participate in:

- Investigation.
- Technical consultation.
- Customer communication.
- Approval.
- Follow-up.
- Service recovery execution.

Participation must not silently transfer case ownership.

### 7.3 Escalation

Escalation is the transfer of a case to a higher level of review or authority.

Escalation may be triggered by:

- Case priority.
- Failure to resolve an issue.
- Repeated complaints.
- A high-risk concern.
- A decision outside the current employee's authority.
- An unresolved disagreement.
- An operational policy.

Escalation must record:

- The previous owner or responsible role.
- The new owner or escalation destination.
- The reason.
- The actor initiating escalation.
- The timestamp.
- Any resulting decision or action.

Escalation must not bypass the authorization rules of the capability responsible for the requested action.

### 7.4 Service Targets

The architecture should allow future support policies to define response targets, resolution targets, and escalation rules.

The initial implementation should not impose universal fixed response or resolution deadlines.

Any future target must be interpreted according to organization policy, operating hours, and applicable case category.

A missed target must not automatically imply fault or determine a complaint outcome.

## 8. Investigation and Evidence

### 8.1 Investigation Records

A case may contain multiple investigation entries.

Each entry should record:

- The employee or authorized actor.
- The timestamp.
- The investigation activity or question.
- The observations or findings.
- Relevant references.
- Any resulting next step.

Investigation entries should be append-oriented.

Corrections should preserve the original record and record the correction separately.

### 8.2 Evidence

Evidence may include references to:

- Customer communications.
- Repair-order records.
- Inspection findings.
- Repair execution records.
- Quality-control results.
- Custody events.
- Warranty assessments.
- Financial records.
- Approved attachments or photographs.
- Employee observations.

The support capability should reference authoritative evidence rather than copy entire business records.

Evidence references must be organization-scoped and permission-checked.

### 8.3 Customer-Provided Information

Customer statements must be distinguished from independently verified findings.

The system must not present an allegation as an established fact merely because it was recorded in a case.

The source and context of important information should be preserved.

### 8.4 Attachments

The initial implementation may defer a dedicated evidence and attachment management subsystem.

If attachments are supported, they must follow the platform's file security, access-control, retention, and organization-isolation rules.

Sensitive information must not be exposed through public or guessable file references.

## 9. Relationships with Existing Capabilities

### 9.1 Customer Records — ADR-019

A case may reference a customer record.

The customer associated with a case must not automatically be treated as the owner of every related device or repair order.

Reporter identity, customer identity, device ownership, and authorization authority remain distinct.

A case may initially exist without a confirmed customer record when the identity is unknown or unverified.

Later association with a customer record must be explicit and auditable.

### 9.2 Device Identity and Service History — ADR-019

A case may reference one or more devices.

Device references must use the existing device identity capability.

The support capability must not create a competing device identity or independently maintain a duplicate service history.

### 9.3 Repair Orders and Tasks — ADR-010

A case may reference a repair order or one or more repair tasks.

The support capability may record that a customer is dissatisfied with a repair or requests further assistance.

It must not directly change repair-order or task lifecycle states.

Any requested repair work must be initiated through the repair-order and task capabilities.

### 9.4 Quotations and Authorization — ADR-011

A case may reference a quotation revision or authorization record.

A complaint or support conversation must not be interpreted as approval or rejection of a quotation.

Customer authorization must continue to follow the explicit authorization rules established by ADR-011.

### 9.5 Custody and Handover — ADR-012

A case may reference custody, transfer, or handover events.

A complaint about device handling must not modify custody history.

Corrections to custody records must use the established custody procedures and preserve audit history.

### 9.6 Inspection and Diagnostics — ADR-013

A case may request or reference an inspection or diagnostic investigation.

The support capability must not independently create technical findings or represent unverified customer statements as diagnostic results.

Technical inspection and diagnostic activities remain governed by ADR-013.

### 9.7 Repair Execution — ADR-014

A case may result in a request for corrective repair work.

The support capability must not authorize or record repair execution directly.

Any corrective work must follow the existing task authorization and repair execution rules.

### 9.8 Quality Control — ADR-015

A case may reference quality-control results or report dissatisfaction with a quality-control outcome.

The support capability must not override QC results or independently mark repair work as accepted.

A new quality-control evaluation must be initiated through the QC capability.

### 9.9 Inventory and Parts — ADR-016

A case may reference parts or inventory events relevant to an investigation.

The support capability must not create stock movements, reservations, consumption records, or inventory adjustments.

Any inventory action must be performed through the inventory capability.

### 9.10 Warranty and Repair Claims — ADR-017

A case may reference a warranty commitment or warranty claim.

A complaint concerning a repaired device may result in a warranty claim being initiated.

However:

- A complaint is not automatically a warranty claim.
- A support case does not establish warranty eligibility.
- A support employee cannot independently change warranty coverage.
- Warranty assessment and claim decisions remain governed by ADR-017.
- Corrective repair work resulting from a claim must follow the established repair workflow.

A case may remain open while a related warranty claim is being assessed.

### 9.11 Payments and Financial Transactions — ADR-018

A case may reference invoices, charges, payments, refunds, or adjustments.

A complaint or support conversation must not itself create or authorize a financial transaction.

Any financial remedy must be approved and recorded through the financial capability.

The support capability may record:

- A requested refund.
- A proposed adjustment.
- An approved remedy reference.
- A completed financial transaction reference.
- The outcome communicated to the customer.

It must not maintain an independent financial balance or duplicate the authoritative payment history.

### 9.12 Customer Communication — ADR-020

Customer communication is the primary channel for receiving and responding to support inquiries and complaints.

A case may reference multiple communication records.

Communication records may be associated with a case when the relationship is known.

A communication record must not automatically create a case unless an explicit and authorized workflow is implemented.

Inbound messages must not be treated as proof of customer identity, authorization, payment, acceptance, or legal agreement.

The support capability may request an outbound communication through ADR-020.

Delivery status and customer acknowledgement remain distinct from case resolution.

A case may be resolved even if a notification fails, but the organization must be able to identify and handle the communication failure where follow-up is required.

## 10. Resolution and Service Recovery

### 10.1 Resolution Record

A case resolution must contain:

- The outcome classification.
- A concise explanation.
- The responsible actor.
- The resolution timestamp.
- Relevant supporting references.
- Any follow-up action required.

The resolution record must distinguish between:

- What the customer requested.
- What the organization investigated.
- What the organization determined.
- What action was approved.
- What action was actually completed.
- What was communicated to the customer.

### 10.2 Resolution Without Agreement

A case may be resolved or closed even when the customer disagrees with the outcome.

The system must preserve the customer's disagreement and the organization's reasoning.

The case must not falsely indicate customer acceptance merely because an employee closed it.

### 10.3 Service Recovery Proposals

A service recovery proposal must be distinct from an approved action.

A proposal may require approval according to organization policy.

The proposal should identify:

- The intended remedy.
- The reason for the proposal.
- The employee making the proposal.
- The required approval authority.
- The decision and timestamp.
- The relevant case and business records.

### 10.4 Service Recovery Approval

Approval must be enforced by the application.

Approval of a service recovery proposal at the support-case level does not itself
authorize an operation governed by another business capability.

For example, a case-level approval must not independently authorize:

- A refund, payment reversal, or financial adjustment.
- A warranty coverage decision or warranty remedy.
- Repair execution or a change to an authorized repair scope.
- Inventory receipt, consumption, transfer, or adjustment.
- A device custody transfer or customer handover.

The relevant authoritative capability must enforce its own permissions, approval
requirements, and business rules. The support case must retain a reference to the
resulting authorized action where applicable.

The system must not assume that case ownership grants authority to approve every remedy.

Approval limits may depend on organization policy, employee role, branch responsibility, remedy type, or financial value.

The initial implementation should support explicit authorization without introducing an unnecessarily complex policy engine.

### 10.5 Service Recovery Execution

An approved action must be completed through the appropriate capability.

Examples:

- A financial refund must be processed through ADR-018.
- A warranty remedy must follow ADR-017.
- A corrective repair must follow ADR-010 and ADR-014.
- A new inspection must follow ADR-013.
- A customer notification must follow ADR-020.
- A custody correction must follow ADR-012.

The support case may track the status and reference of the action, but must not become its authoritative execution record.

### 10.6 Goodwill Actions

Goodwill actions must be distinguished from contractual or warranty obligations.

A goodwill action does not automatically establish:

- A defect.
- A warranty entitlement.
- An admission of liability.
- A permanent change to service terms.
- A general entitlement for other customers.

The reason, approval, and execution of goodwill actions must be recorded.

## 11. Permissions and Authorization

### 11.1 General Principle

Access to support cases must follow ADR-006 and the authorization boundaries established by the other capabilities.

The application must deny access by default.

A user's ability to view or manage a support case must not automatically grant access to every related business record.

### 11.2 Initial Permission Categories

The architecture should distinguish permissions for:

- Viewing cases.
- Creating cases.
- Updating permitted case information.
- Assigning and reassigning cases.
- Changing priority.
- Classifying or reclassifying complaints.
- Recording investigation entries.
- Adding evidence references.
- Escalating cases.
- Recording resolutions.
- Closing or reopening cases.
- Proposing service recovery.
- Approving service recovery.
- Viewing restricted case information.

These are conceptual permission categories. The initial implementation may map them to a smaller practical set of Django permissions and organization roles.

### 11.3 Restricted Actions

The following actions require authorization from their respective capabilities:

- Repair authorization.
- Repair execution.
- QC decisions.
- Warranty eligibility and claim decisions.
- Financial refunds and adjustments.
- Inventory changes.
- Custody and handover changes.
- Customer authorization.

Support permissions must not override these restrictions.

### 11.4 Branch Scope

Case visibility and assignment must respect organization membership and applicable branch restrictions.

A case involving multiple branches must not become visible to an employee merely because one related record belongs to that employee's branch.

Cross-branch access must be explicit and authorized.

## 12. Auditability and History

### 12.1 Case History

The case must maintain a traceable history of significant events, including:

- Case creation.
- Classification changes.
- Priority changes.
- Assignment and reassignment.
- Status transitions.
- Escalations.
- Investigation entries.
- Evidence references.
- Resolution decisions.
- Service recovery proposals and approvals.
- Closure and reopening.
- Important corrections.

### 12.2 Audit Trail Integration

Significant actions must integrate with the audit architecture established by ADR-009.

Audit records should identify:

- Actor.
- Organization.
- Branch context where applicable.
- Action.
- Case or related entity.
- Timestamp.
- Relevant structured context.

Audit records must not unnecessarily duplicate sensitive case content.

### 12.3 Corrections

Important historical records must not be silently overwritten.

Corrections must preserve the original information and record who made the correction, when, and why.

Ordinary editable case metadata may be updated under controlled permissions, but significant decisions and historical events must remain traceable.

## 13. Organization Isolation and Data Protection

### 13.1 Organization Isolation

Every support case must belong to one organization.

Case queries, related records, attachments, search, reporting, background jobs, and exports must enforce organization isolation.

A case must never expose another organization's data through a related-record reference.

### 13.2 Related Record Validation

Every relationship between a case and another business record must be validated.

The referenced record must:

- Exist.
- Be accessible to the current organization.
- Be of the expected type.
- Be accessible to the acting user under applicable permissions.

The application must not trust identifiers supplied by a browser or API client.

### 13.3 Data Minimization

Support cases may contain sensitive customer statements and operational information.

The system should collect only information necessary to investigate and resolve the issue.

Avoid storing:

- Passwords.
- Device unlock credentials.
- Authentication secrets.
- Unnecessary identity documents.
- Unnecessary payment credentials.
- Unrelated personal information.

Sensitive information received through a communication channel must be handled according to the applicable privacy and security rules.

### 13.4 Access to Sensitive Cases

Certain cases may require restricted access, such as those involving employee conduct, privacy concerns, or sensitive disputes.

The architecture should allow future restricted-case access controls.

The initial implementation should not introduce an elaborate confidentiality classification framework unless a real operational requirement justifies it.

### 13.5 Retention

Case retention and deletion must follow applicable legal, organizational, and privacy requirements.

The support capability must not independently delete authoritative records belonging to other modules.

Any future anonymization or deletion process must preserve necessary financial, legal, and audit obligations.

## 14. Application Architecture

### 14.1 Module Boundary

Customer Support and Service Recovery must be a distinct logical capability within Siyana's modular monolith.

It should own:

- Support cases.
- Case classifications.
- Case lifecycle.
- Assignment and escalation history.
- Investigation records.
- Case resolution records.
- Service recovery proposals and their approval references.
- Case-to-business-record relationships.

It must not own authoritative customer, device, repair, warranty, financial, inventory, communication, or custody records.

### 14.2 Application Services

Business operations should be implemented through explicit application services.

Examples include:

- CreateSupportCase.
- UpdateCaseClassification.
- AssignCase.
- ChangeCasePriority.
- RecordInvestigation.
- AddCaseReference.
- EscalateCase.
- RecordCaseResolution.
- ProposeServiceRecovery.
- ApproveServiceRecovery.
- RecordServiceRecoveryCompletion.
- CloseCase.
- ReopenCase.

These are illustrative operation names, not a requirement to create one class per operation.

The implementation should use practical service boundaries and avoid unnecessary abstraction.

### 14.3 Transaction Boundaries

A case operation and its corresponding audit record should be committed consistently.

Where a support action requests work from another capability, the system must preserve the distinction between the request and the actual business operation.

Cross-capability operations should use explicit application-service interfaces.

The support case must not directly modify another module's internal data structures.

### 14.4 Asynchronous Work

Future features may include:

- Automated escalation reminders.
- Follow-up reminders.
- Customer satisfaction requests.
- Case aging notifications.
- Operational support summaries.

These should use background processing where appropriate.

A failed notification or background job must not silently erase a valid case or resolution record.

### 14.5 User Interface

The initial interface should support:

- Case listing and filtering.
- Case creation.
- Case detail and history.
- Assignment and priority management.
- Investigation entries.
- Related-record references.
- Resolution and closure.
- Service recovery tracking.

The interface should make the current owner, status, priority, next action, and related records easy to identify.

The interface must not imply that a support case can directly approve a repair, refund, or warranty claim.

## 15. API Architecture

If an API is exposed, it must follow ADR-005.

API operations must:

- Enforce organization isolation.
- Enforce permissions.
- Validate related-record references.
- Validate lifecycle transitions.
- Preserve audit history.
- Avoid exposing internal-only case information to unauthorized users.

API representations should distinguish between:

- Case status.
- Complaint classification.
- Investigation findings.
- Resolution outcome.
- Service recovery approval.
- Service recovery execution status.

A customer-facing API, if introduced later, must expose only information appropriate to the authenticated customer and their verified authority.

## 16. Reporting and Operational Insight

The support capability should provide a foundation for future operational reporting.

Potential measures include:

- Open cases.
- Cases by category.
- Cases by priority.
- Cases by branch.
- Cases by owner.
- Case age.
- Time to first response.
- Time to resolution.
- Cases reopened during the reporting period.
- Escalation frequency.
- Complaint trends.
- Resolution outcomes.
- Service recovery actions.

Metrics must be defined carefully.

For example, time to first response must distinguish an automated notification from a meaningful human response when the business intends to measure employee responsiveness.

Reports must respect organization isolation and applicable permissions.

The initial implementation should prioritize accurate operational records over a sophisticated analytics subsystem.

## 17. Testing Requirements

The implementation must include tests for critical business and security rules.

### 17.1 Case Lifecycle

Tests should verify:

- Valid and invalid status transitions.
- Required resolution information.
- Closure requirements.
- Reopening behavior.
- Preservation of historical records.
- Correct actor and timestamp recording.

### 17.2 Assignment and Escalation

Tests should verify:

- Authorized assignment.
- Unauthorized assignment rejection.
- Reassignment history.
- Escalation authorization.
- Explicit handling of unassigned cases.
- Branch and organization restrictions.

### 17.3 Complaint Handling

Tests should verify:

- Inquiry and complaint classification are distinct.
- Reclassification preserves history.
- A complaint does not automatically establish fault.
- A resolution can record customer disagreement.
- Complaint closure does not imply customer acceptance.

### 17.4 Related Records

Tests should verify:

- Valid same-organization references.
- Rejection of cross-organization references.
- Correct handling of missing or inaccessible records.
- A case can reference multiple relevant records.
- Related records remain authoritative in their respective modules.

### 17.5 Service Recovery

Tests should verify:

- Proposals are distinct from approvals.
- Approval permissions are enforced.
- Case ownership does not automatically grant approval authority.
- Financial actions use the financial capability.
- Warranty actions use the warranty capability.
- Repair actions use the repair workflow.
- Completion references are recorded accurately.

### 17.6 Audit and Data Protection

Tests should verify:

- Significant case events are audited.
- Unauthorized users cannot access restricted cases.
- Organization isolation applies to list, detail, search, and API operations.
- Sensitive information is not unnecessarily copied into audit records.
- Corrections preserve historical information.

## 18. Consequences

### 18.1 Positive Consequences

- Customer issues become traceable business records.
- Inquiries and complaints are managed consistently.
- Responsibility and ownership become visible.
- Escalations have an explicit history.
- Investigations can reference authoritative operational evidence.
- Service recovery becomes controlled and auditable.
- Support staff can coordinate across modules without bypassing their boundaries.
- Complaint trends can inform operational improvement.
- Customer communication becomes connected to the issue it concerns.

### 18.2 Trade-offs

- A new capability introduces additional records and lifecycle rules.
- Support staff require appropriate permissions and training.
- Linking cases to existing records requires careful validation.
- Some customer issues may span multiple capabilities and take time to resolve.
- Reporting must distinguish case outcomes from the outcomes of related repair, warranty, and financial processes.
- The organization must define practical support policies and approval responsibilities.

### 18.3 Risks

Potential risks include:

- Treating every inquiry as a complaint.
- Treating an allegation as a verified finding.
- Allowing support staff to bypass authorization in another capability.
- Duplicating financial or warranty records.
- Closing cases without recording meaningful outcomes.
- Treating notification delivery as customer acknowledgement.
- Exposing sensitive case information to employees without a legitimate need.
- Allowing a case reference to expose another organization's data.

These risks must be addressed through explicit domain boundaries, application-level authorization, validation, audit history, and tests.

## 19. Alternatives Considered

### 19.1 Manage All Issues Through Communication Records

Rejected.

Communication records capture interactions but do not provide sufficient structure for ownership, investigation, escalation, resolution, and service recovery.

### 19.2 Manage Complaints as Warranty Claims

Rejected.

Many complaints have no warranty relationship.

Even when a complaint concerns repair quality, the support process and warranty assessment remain distinct.

### 19.3 Add Support Fields to Repair Orders

Rejected.

Customer issues may concern multiple repair orders, general service quality, billing, communication, or other matters unrelated to a single repair order.

Adding support workflows to repair orders would blur domain boundaries.

### 19.4 Use a General CRM or Ticketing System as the Source of Truth

Deferred.

External systems may be useful for future integrations, but Siyana must retain authoritative organization-scoped records for its own operational support workflow.

### 19.5 Build a Full Customer Relationship Management Platform

Rejected for the initial scope.

Marketing campaigns, sales pipelines, customer segmentation, loyalty programs, and advanced customer engagement are outside the immediate requirements.

## 20. Initial Implementation Scope

The first implementation should include:

1. Organization-scoped support cases.
2. Optional customer and device references, including cases with unknown or
   unverified identities.
3. Recorded intake channels and sources, including an explicit unknown state.
4. Case categories distinguishing inquiries and complaints.
5. Priority and lifecycle status.
6. Case ownership, assignment, reassignment, unassignment, and assignment history,
   independently of lifecycle status.
7. Investigation entries.
8. References to existing business records.
9. Duplicate-case relationships and primary-case designation without deleting
   individual case histories.
10. Resolution outcomes and explanations.
11. Closure and auditable reopening events.
12. Basic service recovery proposals and approval references.
13. Enforcement of authorization by the authoritative capability responsible
    for each resulting action.
14. Communication references through ADR-020.
15. Audit integration through ADR-009.
16. Permission enforcement and organization isolation.
17. Tests for lifecycle, assignment, reopening, duplicate relationships,
    authorization, intake-source handling, and related-record boundaries.

The initial implementation should remain a practical support-management capability rather than a complete enterprise ticketing platform.

## 21. Explicitly Deferred

The following are outside the initial scope:

- Full CRM functionality.
- Sales pipelines and lead management.
- Marketing campaigns.
- Customer satisfaction survey platforms.
- Automated sentiment analysis.
- AI-based complaint classification or resolution.
- Automated legal or liability determinations.
- Complex SLA and escalation policy engines.
- Advanced workforce scheduling.
- Dedicated call-center functionality.
- Live chat and chatbot platforms.
- Public customer community or discussion forums.
- Cross-organization case sharing.
- Advanced analytics and predictive complaint detection.
- External ticketing-system synchronization.
- Automatic compensation or refund decisions.

These capabilities may be reconsidered when real operational requirements justify them.

## 22. Implementation Principles

The implementation must follow these principles:

1. A support case is a coordination record, not a replacement for existing business records.
2. Inquiries and complaints must remain distinguishable.
3. A complaint is a report of dissatisfaction, not proof of fault.
4. Customer identity and authority must be established explicitly.
5. Case ownership must be distinct from approval authority.
6. Investigation findings must be distinguishable from customer statements.
7. Resolution must be recorded with an explanation and accountable actor.
8. Service recovery proposals must be distinct from approval and execution.
9. Other capabilities remain authoritative for their own business operations.
10. Significant lifecycle events must be auditable.
11. Organization isolation and least-privilege access must apply throughout.
12. The initial implementation must favor clear workflows over premature complexity.

## 23. Review and Acceptance

This ADR is proposed for review.

It should be accepted when the project maintainers agree that:

- Customer support and complaint management deserve a dedicated capability.
- Case lifecycle and ownership boundaries are sufficiently clear.
- Existing capabilities remain authoritative for their own business operations.
- Service recovery cannot bypass established authorization rules.
- Organization isolation, permissions, and auditability are adequately addressed.
- The initial scope is appropriate for Siyana's current development stage.

Once accepted, this ADR will guide the design and implementation of the Customer Support and Service Recovery capability.
