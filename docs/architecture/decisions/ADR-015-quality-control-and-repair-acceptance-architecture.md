# ADR-015: Quality Control and Repair Acceptance Architecture

- **Status:** Accepted
- **Date:** 2026-12-20
- **Decision owners:** Siyana project maintainers

## Context

Siyana manages repair orders containing multiple independently authorized repair tasks.

The architecture already establishes:

- Repair order and task lifecycle (ADR-010).
- Quotations and customer authorization (ADR-011).
- Device custody, transfers, and handover (ADR-012).
- Inspection and diagnostics (ADR-013).
- Repair execution (ADR-014).
- Audit history and security boundaries (ADR-006 and ADR-009).

These capabilities establish what the customer authorized, what was discovered about the device, and what work employees performed.

However, completing repair execution does not necessarily mean that the repair is successful.

A component may have been installed incorrectly. A connector may remain defective. A device may exhibit an unexpected fault after reassembly. A repair may resolve the original complaint while introducing another problem.

Siyana therefore needs a distinct quality-control capability to evaluate completed repair work before it is considered acceptable for customer handover.

Quality control should also provide a structured history that can support:

- Repair acceptance decisions.
- Rework and corrective actions.
- Customer dispute resolution.
- Warranty investigations.
- Employee training.
- Operational quality analysis.
- Future automation and repair-process improvement.

Without a defined quality-control architecture, acceptance decisions could become informal employee judgments or be represented by a simple task-completion status.

## Decision

Siyana will implement quality control as a distinct application and domain capability.

Quality control will evaluate repair results against applicable acceptance criteria and record the checks performed, their results, the responsible reviewer, and the resulting acceptance decision.

The architecture will follow these principles:

1. Quality control must remain distinct from repair execution.
2. Acceptance decisions must be supported by recorded checks and results.
3. Quality control must consider the authorized repair scope and relevant device condition.
4. Failed or inconclusive checks must not be silently treated as successful.
5. Rework must be traceable to the original execution and quality-control history.
6. Quality-control completion must not automatically constitute customer acceptance or device handover.
7. Acceptance criteria and their versions must remain traceable.
8. Quality-control records must be protected by organization isolation, permissions, and auditability.
9. The initial implementation must remain practical for a small repair operation.

## 1. Relationship Between Repair Tasks and Quality Control

Quality control should primarily evaluate individual repair tasks.

A repair order may contain multiple tasks, each with a different authorized scope and execution history.

The relationship should support:

- A task requiring no quality-control activity yet.
- A task undergoing quality control.
- A task passing quality control.
- A task failing quality control.
- A task requiring further investigation.
- A task requiring rework and subsequent quality control.

A repair order may therefore contain tasks with different quality-control outcomes.

The application must not assume that passing one task means that every task in the order has passed.

Order-level readiness for handover should be derived from the applicable task and custody conditions rather than from an isolated quality-control flag.

The repair task lifecycle remains governed by ADR-010.

## 2. Quality-Control Activities

Quality control must be recorded through structured activities.

A quality-control activity represents an evaluation of repair work or device condition.

Examples include:

- Verifying that a replacement screen functions correctly.
- Checking touch responsiveness.
- Testing charging functionality.
- Verifying camera operation.
- Checking relevant buttons and connectors.
- Inspecting reassembly and physical condition.
- Verifying that the original reported problem has been addressed.
- Checking that the repair did not introduce an additional defect.
- Performing relevant post-repair functional tests.

A quality-control activity should record, where applicable:

- Organization and branch.
- Repair order and task references.
- Activity identifier.
- Responsible reviewer.
- Other participating employees.
- Date and timestamps.
- Relevant acceptance criteria.
- Checks performed.
- Expected results.
- Actual results.
- Outcome.
- Evidence and notes.

A single repair task may require multiple quality-control activities.

The initial implementation should support structured checks without requiring a sophisticated quality-management platform.

## 3. Acceptance Criteria

Quality control must evaluate results against explicit acceptance criteria.

Criteria may originate from:

- Customer-reported requirements.
- Authorized repair scope.
- Initial inspection findings.
- Relevant diagnostic results.
- Manufacturer recommendations.
- Internal repair procedures.
- Applicable safety and operational requirements.

The system should distinguish between:

- A required check.
- An optional check.
- A check that cannot be performed.
- A check that is not applicable.

Acceptance criteria should be associated with the relevant task or quality-control activity.

Where criteria are based on a reusable template, the system should preserve the template version used for the assessment.

Changing a template in the future must not silently alter historical quality-control results.

The initial implementation should support manually defined checklists and reusable templates where practical.

It should not require a comprehensive configurable quality-management engine.

## 4. Quality-Control Results

Individual checks should support meaningful outcomes.

The initial outcome model should include:

- **Passed:** The check satisfied its acceptance criterion.
- **Failed:** The check did not satisfy its acceptance criterion.
- **Inconclusive:** Available evidence is insufficient to determine the result.
- **Not Performed:** The check was not performed.
- **Not Applicable:** The check does not apply to the task.

Each result should preserve relevant observations, measurements, and evidence.

Where applicable, the system should record:

- Expected value or condition.
- Actual value or condition.
- Measurement unit.
- Testing method.
- Relevant equipment.
- Supporting evidence.
- Reviewer notes.

The application must not automatically treat an incomplete checklist as passed.

A required check that remains unperformed or inconclusive must prevent an unconditional acceptance decision unless an explicitly authorized exception applies.

## 5. Quality-Control Decisions

Quality-control activities and their individual results must be distinguished from the final acceptance decision.

The initial decision model should include:

- **Pending:** Quality control has not reached a decision.
- **Accepted:** Required acceptance criteria have been satisfied.
- **Rejected:** One or more required criteria have failed.
- **Blocked:** Quality control cannot proceed because of an unresolved dependency or condition.

Acceptance must require that all applicable mandatory checks have been completed successfully.

A rejection should identify the relevant failed checks and explain the reason.

A blocked decision should identify what prevents the assessment from proceeding.

An inconclusive result must not silently become acceptance.

Where an exception is necessary, it must be explicitly recorded, justified, and authorized by an appropriately permitted person.

The initial implementation should avoid informal acceptance overrides.

## 6. Reviewer Responsibility and Independence

Quality-control activities must identify the employee responsible for the assessment.

The system should distinguish between:

- The employee who performed the repair.
- The employee who performs quality control.
- A supervisor who reviews or authorizes an exception.

Where practical, quality control should be performed by an employee other than the person who executed the repair.

However, the initial architecture should not require a different employee for every quality-control activity.

A small repair operation may have limited staffing.

Instead, the system should:

- Record the actual reviewer.
- Preserve the identity of the execution employee.
- Support configurable or role-based separation-of-duties rules where required.
- Make self-review visible in the historical record.
- Allow stricter review requirements for higher-risk repair categories.

The architecture should not assume that reviewer independence can always be guaranteed by organizational structure.

## 7. Relationship with Inspection and Diagnostics

Inspection and diagnostics establish device conditions, findings, suspected causes, and test results.

Quality control evaluates whether the completed repair meets the required acceptance criteria.

These capabilities must remain distinct.

For example:

- Initial diagnostics identify a suspected charging fault.
- The customer authorizes charging-port replacement.
- Repair execution records the replacement.
- Quality control checks charging functionality and other relevant conditions.

A diagnostic result may be reused as supporting evidence when appropriate.

However, the system must preserve the purpose and context of the original diagnostic activity.

A diagnostic result obtained before repair must not automatically be treated as proof that the repaired device passed post-repair quality control.

Quality-control activities may reference relevant inspection and diagnostic records.

## 8. Relationship with Repair Execution

Quality control must evaluate actual repair execution records.

The reviewer should be able to inspect:

- Authorized work.
- Execution activities.
- Components used or removed.
- Execution outcomes.
- Relevant exceptions.
- Supporting evidence.

The system should make it possible to identify whether the executed work corresponds to the authorized scope.

Quality control must not silently modify execution records.

If an execution record is incorrect, the correction process must preserve its history according to ADR-014 and ADR-009.

An execution activity being marked completed must not automatically pass quality control.

Likewise, a quality-control activity must not be used to conceal incomplete or unsuccessful repair execution.

## 9. Failed Quality Control and Rework

When quality control identifies a failure, the system must preserve the failure and its supporting evidence.

The system should support recording:

- Failed criterion.
- Observed problem.
- Relevant execution activity.
- Potential cause, where known.
- Required corrective action.
- Responsible employee or team.
- Subsequent execution activities.
- Subsequent quality-control results.

Rework must be traceable to the original repair and failed quality-control result.

The original failed assessment must not be overwritten when a later assessment passes.

Where rework is within the customer's existing authorization, execution may continue under that authorization.

Where additional work exceeds the authorized scope, the applicable quotation and authorization process must be followed.

Quality-control failure must not independently grant permission to perform additional work.

The task lifecycle and reopening rules remain governed by ADR-010.

## 10. Repeated and Partial Quality Control

The system should support repeated quality-control assessments.

For example, a task may:

1. Undergo an initial assessment.
2. Fail one or more checks.
3. Receive corrective work.
4. Undergo another assessment.
5. Pass the required checks.

Each assessment must remain independently traceable.

The system should also support partial assessments where only a defined subset of checks is being performed.

However, partial assessment must not be represented as final task acceptance unless all required criteria have been satisfied.

The application should distinguish between:

- An individual check result.
- An assessment activity.
- The overall quality-control decision for the task.

## 11. Evidence and Documentation

Quality-control activities may include:

- Photographs.
- Videos.
- Functional test results.
- Measurements.
- Diagnostic equipment output.
- Screenshots.
- Inspection observations.
- Reviewer notes.

Evidence must be associated with the relevant quality-control activity or check.

Previously recorded evidence must not be silently replaced.

Corrections must preserve historical information.

Evidence access must follow the organization's security and data-protection rules.

In particular:

- Credentials and authentication tokens must not be recorded.
- Unnecessary customer data must not be captured.
- Evidence access must respect organization and branch boundaries.
- Physical custody must not imply unrestricted access to customer data.

The initial implementation should provide basic evidence association and secure storage integration.

## 12. Device Condition and Repair Acceptance

Quality control should evaluate both the repair result and relevant device condition.

Where possible, it should compare post-repair condition with the documented initial inspection.

This is important because:

- A device may have had pre-existing damage.
- A reported fault may be unrelated to the authorized repair.
- A new issue may have appeared during repair.
- Some functions may not have been testable at intake.
- A device may have limitations that were documented before execution.

The system should preserve the distinction between:

- Pre-existing conditions.
- Conditions related to the repair.
- Newly discovered conditions.
- Conditions that remain unexplained.

A quality-control failure must not automatically establish employee fault.

Similarly, a passed quality-control assessment must not imply that every device function has been verified.

The assessment should make clear which checks were actually performed.

## 13. Repair Acceptance and Customer Handover

Quality-control acceptance and customer acceptance are separate events.

A task passing quality control means that the repair has satisfied the applicable internal acceptance criteria.

It does not mean:

- The customer has inspected the device.
- The customer has accepted the repair.
- The device has been handed over.
- Payment has been completed.
- The repair order is closed.

Customer handover remains governed by the relevant task, order, and custody processes.

The system should make quality-control status available to the handover process.

Only tasks satisfying the applicable quality-control and operational conditions should become eligible for handover.

Partial handover must continue to follow ADR-010 and ADR-012.

## 14. Exceptions and Waivers

There may be situations where a required check cannot be performed.

Examples include:

- Missing equipment.
- Device functionality preventing a particular test.
- A customer-imposed limitation.
- A component or service dependency.
- A test that could risk customer data or device condition.

The system should not silently convert such situations into successful results.

If an exception or waiver is permitted, the record should include:

- The affected criterion.
- Reason for the exception.
- Relevant limitations.
- Person requesting the exception.
- Person authorizing it.
- Timestamp.
- Supporting evidence or notes.

Exceptions must be subject to appropriate permissions.

The architecture should not treat an exception as equivalent to a passed check.

The final acceptance decision should preserve visibility of any outstanding limitations.

## 15. History, Corrections, and Auditability

Quality-control history must be traceable.

Significant events should include:

- Assessment creation.
- Reviewer assignment.
- Assessment start.
- Individual check results.
- Assessment completion.
- Acceptance or rejection.
- Exceptions and waivers.
- Reassessment.
- Corrections.
- Rework references.

Audit records must follow ADR-009.

Historical assessments must not be silently overwritten or deleted through ordinary application workflows.

Where an error is discovered, an authorized correction must preserve the original information and record the correction.

A later successful assessment must not erase an earlier failed assessment.

## 16. Permissions and Security

Quality-control operations must respect organization isolation, branch access, and role-based authorization.

The initial permission model should distinguish capabilities such as:

- View quality-control records.
- Create assessments.
- Perform checks.
- Record results.
- Submit an assessment for review.
- Accept or reject a repair.
- Authorize exceptions.
- Correct historical records.

Not every capability must be independently configurable in the initial implementation.

However, the architecture must avoid assuming that every employee can perform every quality-control operation.

Users must not be able to access or modify another organization's quality-control records through manipulated identifiers, URLs, API requests, or file references.

The implementation must follow ADR-006.

## 17. Transactions and Consistency

Quality-control decisions may affect task eligibility for handover.

The application must ensure that acceptance decisions and relevant task-state changes remain consistent.

For example:

- An assessment cannot be accepted while mandatory checks remain unresolved.
- A failed assessment cannot be treated as accepted through a stale concurrent request.
- A correction must not silently change a historical acceptance decision.
- Rework must not erase the original failed assessment.

State transitions should be validated server-side.

Where a quality-control decision and a related task transition form one business operation, they should be coordinated within an appropriate transaction.

Concurrency-sensitive operations must be protected against conflicting updates.

## 18. Initial Implementation Scope

The initial implementation should provide:

1. Quality-control activities associated with repair tasks.
2. Structured acceptance criteria and checks.
3. Individual check results.
4. Reviewer identification.
5. Assessment outcomes.
6. Acceptance and rejection decisions.
7. Repeated assessments.
8. Rework references.
9. Basic evidence association.
10. Exception recording with appropriate authorization.
11. Audit integration.
12. Permissions and organization isolation.
13. Quality-control status integration with task handover eligibility.

The initial implementation should avoid:

- A comprehensive quality-management system.
- Advanced statistical process control.
- AI-based defect detection.
- Automatic quality acceptance.
- Mandatory independent reviewers for every task.
- Complex approval hierarchies.
- A universal manufacturer test database.
- Automatic hardware testing integrations.
- Advanced employee performance scoring.

These capabilities may be evaluated later when operational evidence justifies them.

## 19. Testing Requirements

The implementation must include tests covering at least the following cases.

### Acceptance Criteria

- Required checks must be completed before acceptance.
- Failed required checks prevent unconditional acceptance.
- Inconclusive checks cannot silently become passed.
- Not-applicable checks require appropriate justification where necessary.
- Historical criteria versions remain identifiable.

### Reviewer Responsibility

- Reviewer identity is recorded.
- Execution employee and reviewer can be distinguished.
- Applicable separation-of-duties rules are enforced.
- Unauthorized users cannot make acceptance decisions.

### Rework

- Failed assessments remain available after rework.
- Subsequent assessments do not overwrite earlier results.
- Rework respects customer authorization.
- Additional work requires the appropriate authorization process.

### Device Condition

- Pre-existing conditions remain distinguishable from newly discovered conditions.
- Quality-control evidence is associated with the correct task.
- An unperformed test is not represented as a successful test.

### Handover

- A task cannot become eligible for handover before required acceptance.
- Passing quality control does not itself record customer acceptance or device handover.
- Partial handover follows the established task and custody rules.

### Exceptions

- Exceptions require appropriate permissions.
- Exception reasons and authorizers are recorded.
- Exceptions remain distinguishable from passed checks.

### Security and Consistency

- Cross-organization access is rejected.
- Manipulated identifiers cannot bypass authorization.
- Quality-control transitions are validated server-side.
- Concurrent assessments cannot create inconsistent acceptance decisions.
- Significant events generate appropriate audit records.

## Consequences

### Positive Consequences

- Repair acceptance becomes an explicit and traceable business capability.
- Repair execution and quality evaluation remain separate.
- Failed repairs and corrective work remain visible.
- Acceptance decisions become more consistent.
- Managers gain better visibility into repair quality.
- Warranty investigations gain structured quality-control history.
- Future automation and testing equipment can integrate with a defined quality-control boundary.

### Trade-offs

- Quality-control records require additional employee input.
- Acceptance criteria need to be maintained.
- Some repairs may take longer because of mandatory checks.
- Separation of duties may be difficult for very small teams.
- Exception handling introduces additional business rules.

These trade-offs are justified by the importance of repair reliability, customer protection, and operational accountability.

## Alternatives Considered

### 1. Treat Execution Completion as Quality Acceptance

Rejected.

Completing repair work does not prove that the repair meets the applicable acceptance criteria.

### 2. Store Quality Results in Repair Task Notes

Rejected.

Free-text notes cannot adequately represent individual checks, criteria, results, reviewer responsibility, repeated assessments, and exceptions.

### 3. Combine Quality Control with Repair Execution

Rejected.

Performing work and evaluating its result are separate responsibilities. Combining them would weaken traceability and accountability.

### 4. Require Independent Review for Every Repair

Rejected for the initial implementation.

A strict universal requirement would be impractical for a small operation.

The architecture should support independence and stricter review rules where appropriate without making the initial system unusable.

## Implementation Guidance

Implementation should proceed incrementally:

1. Define the quality-control domain model and its relationship with repair tasks.
2. Define acceptance criteria and check-result structures.
3. Implement assessment creation and lifecycle transitions.
4. Implement reviewer responsibility and permissions.
5. Implement acceptance and rejection decisions.
6. Add repeated assessments and rework references.
7. Add exception and waiver handling.
8. Add evidence association and secure access.
9. Integrate quality-control decisions with task and handover eligibility.
10. Integrate audit records and tenant-isolation tests.

The application layer should coordinate quality-control decisions and enforce business rules.

Domain logic should remain independent of HTTP requests and presentation details.

The implementation should favor explicit acceptance criteria and state transitions over excessive abstraction.

## Final Decision Principle

Quality control is the structured evaluation of completed repair work against applicable acceptance criteria.

It must preserve the distinction between work performed, work evaluated, repair acceptance, customer acceptance, and device handover.

This separation is fundamental to Siyana's requirements for repair reliability, traceability, customer protection, and operational accountability.
