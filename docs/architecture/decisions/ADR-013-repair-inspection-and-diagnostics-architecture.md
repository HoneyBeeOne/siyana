# ADR-013: Repair Inspection and Diagnostics Architecture

- **Status:** Accepted
- **Date:** 2026-12-20
- **Decision owners:** Siyana project maintainers

## Context

Siyana must support the technical examination of customer devices before, during, and sometimes after repair work.

A repair engagement may involve several distinct activities:

- Recording problems reported by the customer.
- Inspecting the device's visible physical condition.
- Performing initial functional checks.
- Investigating reported symptoms.
- Running technical tests and measurements.
- Identifying suspected or confirmed faults.
- Determining which repair tasks may address the identified problems.
- Recording findings that cannot yet be confirmed.

These activities provide the technical basis for quotations, repair planning, execution, and quality control.

However, customer-reported symptoms, employee observations, diagnostic test results, suspected causes, and confirmed faults are not interchangeable.

For example, a customer may report that a smartphone does not charge. An employee may observe that the charging port is visibly damaged. A diagnostic test may establish that the device does not draw the expected charging current. The actual cause may still be uncertain until further examination.

Treating all these statements as a single diagnosis would create unreliable technical records.

Siyana therefore needs a structured way to record inspections, diagnostic activities, findings, evidence, and test results without confusing technical investigation with repair authorization or execution.

This decision builds on:

- ADR-006: Organization Isolation and Authorization.
- ADR-009: Audit Trail Architecture.
- ADR-010: Repair Order and Task Lifecycle.
- ADR-011: Quotation and Customer Authorization Architecture.
- ADR-012: Device Custody, Transfers and Handover Architecture.

## Decision

Siyana will implement inspection and diagnostics as a distinct domain capability.

Inspection and diagnostic records will document technical examination activities and their results.

They will provide evidence and information that can support repair-task planning and quotations, but they will not independently:

- Authorize repair work.
- Approve quotations.
- Change customer authorization decisions.
- Mark repair tasks as completed.
- Mark quality-control activities as passed.
- Transfer physical device custody.

The system must distinguish:

1. Customer-reported symptoms and problems.
2. Employee observations.
3. Inspection activities.
4. Diagnostic activities and tests.
5. Diagnostic findings.
6. Suspected and confirmed causes.
7. Proposed repair actions.
8. Customer-authorized repair work.

These concepts must remain distinguishable throughout the repair history.

## Inspection and Diagnostic Concepts

### Customer-Reported Problems

Customer-reported problems describe symptoms, incidents, or concerns communicated by the customer or submitting person.

Examples include:

- Device does not power on.
- Battery drains quickly.
- Screen is unresponsive.
- Device overheats.
- Charging is intermittent.
- Camera produces unclear images.
- Device was exposed to liquid.

The system must identify these as customer-reported information.

It must record who provided the information and when it was recorded.

A customer-reported problem must not automatically become a confirmed technical finding.

### Employee Observations

Employee observations describe conditions directly observed during inspection or diagnostic work.

Examples include:

- Cracked display glass.
- Damaged charging connector.
- Missing screws.
- Visible corrosion.
- Loose internal connector.
- Unusual sound from a component.

Observations must identify the employee who recorded them and the relevant inspection or diagnostic activity.

The system must distinguish direct observations from interpretations or suspected causes.

### Inspections

An inspection is a recorded examination of a device or a particular aspect of its condition.

Inspections may include:

- Initial visual inspection.
- Physical condition assessment.
- External component inspection.
- Functional checks.
- Post-repair examination.
- Other defined examination activities.

An inspection must record its scope, responsible employee, date and time, and relevant observations.

### Diagnostics

Diagnostics are technical activities performed to investigate a reported or observed problem.

They may involve:

- Functional tests.
- Electrical measurements.
- Software-based diagnostic tools.
- Component-level investigation.
- Controlled disassembly and examination.
- Other appropriate technical procedures.

A diagnostic activity must record what was investigated, how it was investigated, and what results were obtained.

The system must not treat the act of performing a diagnostic test as proof that a fault has been identified.

## Inspection and Diagnostic Records

Each inspection or diagnostic activity must have a distinct record.

A record should include:

- Associated organization and branch.
- Associated device and repair order.
- Related repair tasks, where applicable.
- Activity type.
- Activity scope.
- Responsible employee.
- Date and time started.
- Date and time completed, where applicable.
- Procedures or methods used.
- Observations and results.
- Supporting evidence.
- Relevant notes.
- Activity outcome.

The system should distinguish activities that are:

- Planned.
- In progress.
- Completed.
- Interrupted.
- Unable to be completed.

An interrupted or incomplete activity must not be represented as a completed diagnostic examination.

The implementation may allow multiple inspection and diagnostic activities to be recorded against one repair order.

A diagnostic activity may investigate more than one symptom, and a reported symptom may require multiple diagnostic activities.

## Inspection Stages

Siyana should support distinct inspection stages.

### Initial Inspection

Initial inspection occurs during intake or shortly afterward.

It focuses on recording the device's observable condition and identifying issues that can be established without unnecessary invasive examination.

It should include relevant information already required by ADR-012, including:

- Device identity.
- Visible physical condition.
- Existing damage.
- Accessories and accompanying items.
- Relevant photographs.
- Customer-reported problems.

The initial inspection must remain distinguishable from deeper technical diagnostics.

### Detailed Inspection

Detailed inspection may involve closer examination of particular components or device functions.

It may identify additional damage, irregularities, or conditions that require investigation.

The system must preserve the distinction between initial and subsequent inspection findings.

### Post-Repair Inspection

Post-repair inspection examines the device after repair work has been performed.

It may support quality-control activities and verification of the repaired condition.

However, post-repair inspection must not replace the formal quality-control requirements established by the relevant quality-control architecture.

The system must distinguish inspection observations from quality-control decisions.

## Diagnostic Tests and Procedures

A diagnostic test represents a specific technical examination or measurement.

A test record should identify:

- Test name or description.
- Purpose.
- Device or component being tested.
- Procedure or method followed.
- Relevant equipment or software, where applicable.
- Responsible employee.
- Date and time.
- Preconditions, where relevant.
- Expected result, where known.
- Actual result.
- Units of measurement, where applicable.
- Test outcome.
- Supporting evidence.

The system should allow employees to record tests that do not produce a conclusive result.

### Reusable Diagnostic Procedures

Siyana should be designed to support reusable diagnostic procedures.

A procedure may describe:

- Purpose.
- Applicable device or component categories.
- Required equipment.
- Required conditions.
- Steps to perform.
- Expected observations or measurements.
- Relevant safety precautions.
- Interpretation guidance.

However, the initial implementation should not require a comprehensive procedure library before diagnostic records can be created.

Employees should initially be able to record diagnostic activities using structured fields and descriptions.

Reusable procedure templates can be introduced incrementally as common workflows become established.

A diagnostic procedure must not automatically establish that a test was actually performed or passed.

The system must retain the actual execution record and result.

## Diagnostic Findings

A diagnostic finding is a recorded conclusion or observation arising from inspection or diagnostic activity.

A finding should include:

- Description.
- Related reported problem, where applicable.
- Related inspection or diagnostic activity.
- Affected device or component.
- Finding classification.
- Evidence supporting the finding.
- Responsible employee.
- Date and time.
- Relevant notes.

### Finding Classification

The system must distinguish at least the following categories:

1. **Observed:** A condition directly observed by an employee.
2. **Suspected:** A possible fault or cause that has not been established.
3. **Confirmed:** A fault or condition supported by sufficient diagnostic evidence.
4. **Inconclusive:** Available evidence does not establish a reliable conclusion.
5. **Ruled out:** An investigated possibility was not supported by the available results.
6. **Unable to determine:** The investigation could not establish the relevant condition.

These classifications must not be treated as interchangeable.

For example, a suspected motherboard fault must not be presented as a confirmed motherboard fault.

The system should allow findings to be refined as additional evidence becomes available.

A later finding must not silently overwrite the earlier finding.

### Confidence and Uncertainty

Siyana must allow employees to communicate uncertainty explicitly.

The system should not force an employee to select a confirmed diagnosis when the evidence is insufficient.

Where useful, employees may record:

- Why a finding is uncertain.
- What additional examination is required.
- What alternative causes remain possible.
- What limitations affected the investigation.

The initial implementation does not need a complex numerical confidence-scoring system.

Clear finding classifications and explanatory notes are sufficient initially.

## Evidence and Attachments

Inspection and diagnostic activities should support relevant evidence, including:

- Photographs.
- Videos.
- Measurement records.
- Diagnostic logs.
- Screenshots.
- Test reports.
- Other supporting files.

Evidence records should identify:

- Associated device.
- Repair order.
- Related inspection or diagnostic activity.
- Related finding or test, where applicable.
- Person who recorded or submitted the evidence.
- Timestamp.
- Evidence type.
- Description.

Original evidence must be preserved.

New evidence must be added as additional records rather than replacing previously recorded material.

Evidence must follow organization, branch, and object-level authorization rules.

The implementation should provide appropriate safeguards for sensitive information that may appear in diagnostic logs, screenshots, or other attachments.

Credentials, authentication tokens, and unnecessary customer personal data must not be deliberately collected as diagnostic evidence.

## Diagnostic Authorization and Safety

Inspection and diagnostics must respect the distinction between examining a device and performing repair work.

Routine non-invasive inspection may be performed as part of the agreed intake process.

However, diagnostic activities that introduce meaningful risk or require additional customer permission must be handled explicitly.

Examples may include:

- Opening a device where this is not already covered by the applicable customer agreement.
- Performing tests that may risk additional damage.
- Resetting or modifying device software.
- Erasing or altering customer data.
- Performing other procedures with material consequences for the device or its contents.

The system should support recording the relevant customer permission before such activities are performed.

Where permission is required, the record should identify:

- The activity or procedure covered.
- The person providing permission.
- Their authority in relation to the device.
- The date and time.
- The method of acknowledgement.
- Any relevant limitations.

Permission to perform diagnostics must not be interpreted as authorization to perform proposed repairs.

Repair authorization remains governed by ADR-011.

The implementation must not assume that an employee can access customer data simply because the device is in the organization's custody.

## Relationship with Repair Tasks

Inspection and diagnostic activities must be linked to the relevant repair order and, where appropriate, individual repair tasks.

A single diagnostic activity may support multiple repair tasks.

A single repair task may also depend on findings from multiple diagnostic activities.

The system should preserve these relationships without requiring every diagnostic record to belong exclusively to one task.

Where a finding supports a proposed repair task, the relationship should be recorded explicitly.

For example:

- A charging problem may result in a diagnostic finding involving the charging connector.
- A display problem may result in separate findings concerning the display assembly and its connection.
- A device that does not power on may require multiple diagnostic activities before the cause can be established.

The system must not automatically create or authorize a repair task merely because a finding exists.

Task creation and lifecycle remain governed by ADR-010.

## Relationship with Quotations and Customer Authorization

Diagnostic findings may provide the technical basis for proposed repair work and quotations.

A quotation item should be traceable to relevant diagnostic findings or other documented justification where applicable.

The system should support:

- Linking proposed repair work to relevant findings.
- Identifying findings that remain suspected or inconclusive.
- Recording when a quotation is based on an incomplete diagnosis.
- Preserving the diagnostic information used when a quotation revision was prepared.

A quotation must not silently convert an uncertain finding into a confirmed fault.

Where new diagnostic information materially changes the proposed work, the quotation process must follow ADR-011.

In particular, material changes to an existing quotation must not bypass the required revision and customer reauthorization rules.

Diagnostic findings do not constitute customer approval.

Customer authorization remains a separate recorded decision.

## Relationship with Repair Execution

Diagnostic records describe investigation.

Repair execution records describe work performed.

These must remain separate.

For example:

- Identifying a damaged charging connector does not mean it has been replaced.
- Confirming a battery fault does not mean a battery replacement has been authorized.
- Recording a successful diagnostic test does not mean repair work has been completed.
- Identifying a suspected fault does not authorize an employee to attempt a repair.

Repair execution must follow the authorization and task lifecycle rules established in ADR-010 and ADR-011.

## Relationship with Quality Control

Diagnostic activities and quality-control activities serve different purposes.

Diagnostics investigate device problems and technical conditions.

Quality control verifies whether completed repair work and relevant device functions meet applicable acceptance criteria.

A diagnostic test may be reused as part of a quality-control procedure where appropriate, but its original purpose and context must remain identifiable.

The system must not automatically treat a diagnostic finding or test result as a quality-control pass.

Quality-control decisions must follow the applicable quality-control architecture.

## History and Corrections

Inspection and diagnostic records must preserve the history of technical investigation.

The system must not silently replace earlier findings when new evidence becomes available.

For example, an initially suspected fault may later become confirmed, ruled out, or inconclusive.

The earlier finding must remain available for historical inspection.

Corrections to inspection or diagnostic records must use an authorized correction or addendum mechanism.

A correction should preserve:

- The original record.
- The corrected or additional information.
- The reason for correction.
- The person requesting the correction.
- The person authorizing it, where required.
- The timestamp.
- Supporting evidence, where applicable.

The original record must remain available.

New diagnostic findings should normally be recorded as new findings rather than corrections to earlier findings.

Significant inspection and diagnostic actions must be recorded through the audit mechanism established in ADR-009.

## Security and Access Control

Inspection and diagnostic operations must respect organization isolation and authorization rules established in ADR-006.

The system must ensure that:

- Employees access inspection and diagnostic records only within their authorized organization and branch scope.
- Diagnostic activities are performed by appropriately authorized personnel.
- Findings and test results are attributable to their responsible employees.
- Sensitive evidence and device identifiers receive appropriate protection.
- Cross-organization references are rejected.
- Unauthorized modification of historical records is prevented.
- Administrative privileges do not accidentally bypass these controls.

The system must deny unauthorized access and operations by default.

## Implementation Boundaries

The initial implementation should provide:

- Customer-reported problem records.
- Initial inspection records.
- Detailed inspection and diagnostic activity records.
- Structured observations and findings.
- Distinction between suspected, confirmed, inconclusive, ruled-out, and undetermined findings.
- Diagnostic test descriptions and results.
- Evidence attachments.
- Links between findings and repair tasks.
- Links between diagnostic findings and quotation items.
- Historical preservation and authorized corrections.
- Organization and branch access controls.
- Audit integration.

The initial implementation should avoid:

- Requiring an extensive diagnostic procedure catalogue.
- Building an automated diagnostic engine.
- Automatically identifying faults from photographs or videos.
- Automatically creating repair tasks from diagnostic findings.
- Automatically authorizing repair work.
- Treating diagnostics as repair execution.
- Treating diagnostic results as quality-control approval.
- Introducing a complex confidence-scoring framework before operational evidence justifies it.

Future integrations with diagnostic equipment, automated testing tools, and other technical systems should be possible without making them prerequisites for the initial implementation.

## Testing Strategy

Tests should verify that:

- Customer-reported problems are distinguishable from employee observations.
- Initial inspection and detailed diagnostics are distinguishable.
- Inspection and diagnostic activities identify responsible employees.
- Incomplete or interrupted activities are not represented as completed.
- Test records preserve procedures and actual results.
- Measurement values preserve their units.
- Suspected findings are not represented as confirmed.
- Inconclusive findings can be recorded.
- Ruled-out findings remain in history.
- Findings can be linked to multiple relevant tasks where appropriate.
- Diagnostic findings do not automatically create repair tasks.
- Diagnostic findings do not authorize repair execution.
- Quotations can reference relevant findings.
- Uncertain findings remain distinguishable when used to support quotations.
- Material diagnostic changes can be reflected through quotation revisions.
- Diagnostic permission is distinguishable from repair authorization.
- Sensitive diagnostic evidence is appropriately protected.
- New findings do not overwrite previous findings.
- Corrections preserve original records.
- Unauthorized organization and branch access is rejected.
- Significant activities create appropriate audit records.
- Concurrent updates do not silently destroy diagnostic history.

## Consequences

### Positive

- Establishes a consistent technical investigation history.
- Separates customer-reported problems from verified technical findings.
- Preserves uncertainty instead of encouraging unsupported diagnoses.
- Provides traceability between diagnostics, repair tasks, and quotations.
- Supports better technical decision-making.
- Improves dispute investigation and evidence preservation.
- Provides a foundation for reusable diagnostic procedures.
- Supports future integration with diagnostic equipment and automated testing.
- Keeps technical investigation separate from customer authorization and repair execution.

### Trade-offs

- Requires employees to record more structured technical information.
- Introduces additional domain concepts and relationships.
- Requires appropriate evidence storage and access controls.
- May increase the time needed to document complex diagnostic work.
- Requires clear operational distinctions between inspection, diagnostics, repair execution, and quality control.
- Reusable diagnostic procedures will require maintenance as devices and repair practices evolve.

## Alternatives Considered

### Recording All Findings as Free-Text Repair Notes

Rejected as the primary approach because free-text notes alone do not provide sufficient structure for distinguishing observations, suspected causes, confirmed findings, and test results.

Free-text notes may remain available as supporting descriptions.

### Treating Every Diagnostic Finding as a Repair Task

Rejected because a finding does not necessarily imply that repair work is required, approved, or even technically feasible.

Task creation and authorization must remain separate decisions.

### Combining Diagnostics with Repair Execution

Rejected because investigation and repair work have different purposes, permissions, records, and completion criteria.

### Treating Every Finding as Confirmed

Rejected because technical investigations may be incomplete or inconclusive.

The system must represent uncertainty explicitly.

### Requiring a Complete Diagnostic Procedure Library Before Implementation

Rejected because it would delay the initial system and require extensive procedure content before actual operational workflows have been established.

Structured diagnostic records should be implemented first, with reusable procedures introduced incrementally.

### Automatically Determining Faults from Diagnostic Evidence

Deferred because automated interpretation would introduce additional technical complexity and reliability requirements.

The initial implementation should preserve evidence and employee-recorded conclusions without depending on automated diagnosis.

## Implementation Guidance

The initial implementation should:

- Introduce inspection and diagnostic records as distinct domain concepts.
- Record customer-reported problems separately from employee observations.
- Support initial inspection and subsequent detailed diagnostics.
- Record diagnostic activities, tests, and results.
- Preserve uncertainty through explicit finding classifications.
- Attach evidence to relevant activities and findings.
- Link findings to repair tasks and quotation items where appropriate.
- Record additional permission for diagnostic procedures when required.
- Keep diagnostics separate from repair authorization, execution, and quality control.
- Preserve historical findings and evidence.
- Integrate significant actions with ADR-009's audit mechanism.
- Enforce organization and branch isolation under ADR-006.

The exact data model, diagnostic procedure catalogue, evidence-storage implementation, and detailed permission workflows will be refined during technical implementation.
