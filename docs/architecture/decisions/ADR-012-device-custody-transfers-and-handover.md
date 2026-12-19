# ADR-012: Device Custody, Transfers and Handover Architecture

- **Status:** Accepted
- **Date:** 2026-12-20
- **Decision owners:** Siyana project maintainers

## Context

Siyana manages smartphone repair operations involving the physical receipt, storage, inspection, handling, transfer, repair, and return of customer devices.

Throughout a repair engagement, a device may pass between employees, departments, branches, and ultimately the customer or an authorized representative.

The system must maintain reliable information about:

- Where a device is physically located.
- Who is responsible for its custody.
- Who transferred or received it.
- Its recorded condition at relevant custody transitions.
- Accessories and other items accompanying it.
- Whether a transfer or handover was acknowledged.
- Whether any discrepancies or incidents occurred.

Simply maintaining an editable branch or employee assignment would not provide sufficient historical accountability.

Siyana therefore requires an explicit custody mechanism that preserves the history of physical device movements and responsibility changes.

This decision builds on:

- ADR-006: Organization Isolation and Authorization.
- ADR-009: Audit Trail Architecture.
- ADR-010: Repair Order and Task Lifecycle.

## Decision

Siyana will implement a device custody mechanism based on explicit, traceable custody events.

Every significant change in physical custody must be represented by a recorded event rather than an untracked modification of the device's current location or assigned employee.

The system must distinguish:

1. Device registration and repair-order ownership.
2. Operational branch responsibility.
3. Physical device location.
4. Physical custodian.
5. Administrative responsibility for the repair order.

These concepts must remain separate because the employee responsible for managing a repair order may not be the employee physically handling the device.

Custody events must preserve historical information and be protected against ordinary modification or deletion.

## Device Identity and Registration

Every device associated with a repair order must have sufficient identifying information to distinguish it from other devices.

Depending on the device and available information, this may include:

- Manufacturer.
- Model.
- IMEI, where applicable.
- Serial number.
- Other identifying numbers.
- Device color.
- Storage capacity.
- Relevant physical characteristics.
- Customer-provided identification information.

Sensitive device identifiers must be subject to appropriate access controls and data-protection measures.

The system must not assume that every device has an available or verifiable IMEI.

Device identification should be confirmed during intake to reduce the risk of associating the wrong physical device with a repair order.

The initial implementation will follow ADR-010's one-device-per-repair-order rule.

## Registration Branch, Operational Branch and Physical Location

Siyana must distinguish three separate concepts.

### Registration Branch

The registration branch is the branch that originally accepted and registered the repair order.

It provides historical and administrative context.

It must not change automatically when a device moves to another branch.

### Operational Branch

The operational branch is the branch currently responsible for coordinating the repair work.

It may change through an authorized operational reassignment.

Changing the operational branch does not automatically constitute a physical custody transfer.

### Physical Location

The physical location identifies where the device is actually held.

It may represent:

- A branch.
- A storage area.
- A repair workstation.
- A designated secure storage location.
- An in-transit location.
- A customer or authorized collector.

The system should support sufficient location detail to establish where a device should physically be found.

The recorded physical location must be consistent with the latest confirmed custody events.

## Physical Custodian and Administrative Responsibility

The physical custodian is the employee, authorized person, or other accountable party currently responsible for the device's physical possession.

The administrative owner of a repair order is responsible for coordinating its operational progress.

These responsibilities must be represented separately.

For example, a branch manager may be administratively responsible for a repair order while a technician physically holds the device.

The system must not assume that the repair-order assignee is automatically the device custodian.

Changes in physical custody must be recorded explicitly.

## Device Intake and Initial Custody

Device intake establishes the initial custody record for a repair engagement.

The initial intake process must capture:

- Associated customer and repair order.
- Device identification.
- Person submitting the device.
- Receiving employee.
- Receiving branch.
- Initial physical storage or handling location.
- Reported problems.
- Initial condition assessment.
- Visible damage.
- Accessories and accompanying items.
- Relevant photographs or other evidence.
- Date and time of receipt.
- Customer acknowledgement of the recorded intake information.

The system must distinguish customer-reported problems from findings established through employee inspection.

### Initial Condition Assessment

The receiving employee must record the observable condition of the device.

The assessment should cover relevant areas such as:

- Screen condition.
- Housing and frame condition.
- Camera lenses.
- Buttons and connectors.
- Visible liquid or corrosion indicators.
- Existing cracks, dents, scratches, or deformation.
- Other relevant physical damage.

The inspection should not claim to establish internal conditions that cannot be observed without further examination.

Visible damage must be supported by photographic evidence.

Photographs are strongly encouraged for other intake inspections.

The system should preserve the relationship between evidence and the relevant device, repair order, inspection, and custody event.

### Accessories and Accompanying Items

The receiving employee must record all accessories and other items physically received with the device.

Examples include:

- Charger.
- Charging cable.
- Protective case.
- SIM card, where applicable.
- Memory card, where applicable.
- Stylus.
- Other accompanying items.

The system must distinguish items actually received from items merely reported by the customer.

Accessories must not be assumed to have been received simply because they are commonly supplied with a particular device.

### Customer Acknowledgement

The intake process should allow the customer or submitting person to acknowledge the recorded condition and accompanying items.

The acknowledgement should identify:

- The person providing acknowledgement.
- Their relationship to the customer.
- The information acknowledged.
- The date and time.
- The acknowledgement method.

The system must distinguish customer acknowledgement from employee confirmation.

A customer acknowledgement must not be interpreted as proof that the customer has authorized the proposed repair work. Repair authorization remains governed by ADR-011.

## Custody Events

A custody event records a significant physical possession or responsibility transition.

Custody events should include:

- Associated device.
- Repair order.
- Organization and branch context.
- Previous custodian, where applicable.
- New custodian, where applicable.
- Previous physical location.
- New physical location.
- Event type.
- Responsible employee.
- Event timestamp.
- Reason or purpose.
- Device condition assessment, where applicable.
- Accessories and accompanying items, where applicable.
- Supporting evidence.
- Acknowledgement information, where applicable.

The initial implementation should support event types such as:

- Initial receipt.
- Employee-to-employee transfer.
- Transfer to a repair workstation.
- Transfer to secure storage.
- Branch dispatch.
- Branch receipt.
- External service transfer, where applicable.
- Customer handover.
- Authorized collector handover.
- Return following an external service.
- Custody discrepancy.
- Authorized custody correction.

Not every internal movement requires the same level of documentation.

However, movements that change the accountable custodian, branch, or significant storage responsibility must be recorded.

### Custody History

Custody events must form a historical sequence.

The system must preserve previous custody records even when the current custodian or location changes.

Ordinary application operations must not silently overwrite or delete historical custody events.

The current custody state should be derived from confirmed custody events and any explicitly represented outstanding transfers.

The implementation must prevent contradictory custody records and must handle concurrent transfer attempts safely.

## Employee-to-Employee Transfers

When physical responsibility moves between employees, the transfer must be explicitly recorded.

The record should identify:

- Releasing employee.
- Receiving employee.
- Transfer reason.
- Date and time.
- Physical location.
- Device condition, where relevant.
- Accessories accompanying the device.
- Receiving acknowledgement.

The receiving employee should confirm acceptance of custody.

A transfer must not be treated as complete merely because an employee changes the assigned technician or repair-order owner.

The system should distinguish administrative reassignment from actual physical possession.

## Branch Transfers

A device may be transferred between branches for specialized repairs, workload balancing, customer convenience, or other operational reasons.

A branch transfer must have two distinct stages.

### Dispatch Confirmation

The sending branch must record:

- Origin branch.
- Intended destination branch.
- Device and repair order.
- Dispatching employee.
- Intended receiving party, where known.
- Dispatch timestamp.
- Reason for transfer.
- Device condition at dispatch.
- Accessories and accompanying items.
- Supporting evidence.
- Transport or handoff information, where applicable.

The system must establish the accountable party responsible for the device while it is in transit.

Dispatch alone must not be treated as confirmation that the receiving branch has accepted custody.

### Receipt Confirmation

The receiving branch must explicitly acknowledge receipt.

The receiving employee should verify:

- Device identity.
- Physical condition.
- Accessories and accompanying items.
- Relevant dispatch information.
- Any apparent discrepancy.

Receipt confirmation must record the receiving employee and timestamp.

Once receipt is confirmed, custody can be transferred to the receiving branch and its designated custodian.

### Discrepancies During Receipt

The receiving branch must be able to report discrepancies before accepting the transfer as complete.

Examples include:

- Device identity mismatch.
- Unexpected physical damage.
- Missing accessories.
- Incorrect accompanying items.
- Incomplete dispatch information.
- Other custody concerns.

A discrepancy must create an additional historical record.

The system must preserve the original dispatch information and the receiving branch's findings.

A disputed transfer must remain visible as an unresolved custody issue until appropriately investigated.

### Unconfirmed Transfers

Transfers that have been dispatched but not acknowledged must remain visible as outstanding movements.

The system must not automatically assume that the receiving branch has accepted custody.

The implementation should support escalation or investigation of overdue and unconfirmed transfers.

The sending branch and the designated in-transit custodian must remain identifiable until responsibility is explicitly transferred.

## Internal Movement and Storage

Devices may move between workstations, storage areas, inspection locations, and other controlled locations within a branch.

The implementation should support location changes where they are operationally significant.

Storage and handling procedures should allow a business to identify:

- The device's expected location.
- The responsible employee or team.
- Whether the device is awaiting inspection, repair, parts, quality control, or handover.
- Whether the device is held in designated secure storage.

An operational status change must not automatically imply a physical location change.

Likewise, moving a device physically must not silently change its repair-task status.

## Device Condition and Evidence During Custody Changes

Condition assessments should be recorded when a device enters or leaves a custody arrangement where a meaningful condition comparison is required.

This is particularly important for:

- Initial intake.
- Branch dispatch.
- Branch receipt.
- External service transfers.
- Customer handover.
- Reported damage or custody incidents.

The system should allow employees to attach photographs and relevant supporting evidence.

Evidence records should identify:

- The associated device.
- The relevant repair order.
- The associated custody event or inspection.
- The person who recorded or submitted the evidence.
- The timestamp.
- The evidence type.
- Relevant descriptions.

Original evidence must be preserved.

New evidence must be added as additional records rather than replacing previously recorded material.

Access to evidence must follow organization, branch, and object-level authorization rules.

## External Service Transfers

A device may occasionally need to leave the organization's premises for an external service, specialist repair, or other authorized activity.

Such movements must be recorded as custody transfers.

The system should identify:

- External recipient or service provider.
- Reason for transfer.
- Dispatching employee.
- Dispatch timestamp.
- Device condition.
- Accessories and accompanying items.
- Expected return information, where available.
- Receiving acknowledgement or available evidence of external receipt.

When the device returns, a separate receipt event must be recorded.

The implementation should not assume that an external service provider has integrated access to Siyana.

External custody evidence may initially be recorded by employees.

## Customer Handover

Customer handover represents the physical return of the device to the customer or an authorized collector.

It must be recorded as an explicit custody event.

The handover record should identify:

- Device and repair order.
- Releasing employee.
- Person collecting the device.
- Relationship to the customer.
- Basis of authority for delegated collection, where applicable.
- Handover timestamp.
- Device condition at handover.
- Accessories and accompanying items returned.
- Repair tasks and deliverables associated with the handover.
- Relevant customer acknowledgement.
- Supporting evidence, where appropriate.

The person collecting the device must not automatically be assumed to be the device owner or the customer who authorized the repair.

Where collection is delegated, the business must verify and record the collector's authority according to its applicable policy.

### Partial Handover

Siyana must support partial handover in accordance with ADR-010.

However, a physical device is handed over as a whole. Individual repair tasks and deliverables may have different completion and resolution states.

A partial handover means that the device is returned to the customer after some tasks have been resolved while other tasks remain outstanding.

The system must therefore:

- Identify the tasks and deliverables covered by the handover.
- Preserve the state of tasks not included in the handover.
- Record the disposition of outstanding tasks.
- Establish whether further repair work will require the device to be returned.
- Record customer acknowledgement.
- Ensure that applicable financial, safety, and operational conditions are satisfied.

An unresolved task must not silently become completed merely because the device has been returned.

If the device must remain available for further work, the system must not record a completed customer handover.

Partial handover must not automatically close the entire repair order.

### Final Handover

Final handover must identify the physical return of the device and the applicable completed repair work.

The system should verify that:

- Required quality-control activities have been completed.
- Outstanding tasks have an appropriate disposition.
- Applicable delivery conditions have been satisfied.
- The receiving person has been identified.
- The handover has been recorded.
- Custody has been transferred out of the organization's possession.

Repair-task completion, device handover, and repair-order closure remain separate events.

## Custody Incidents and Disputes

Siyana must support the recording and investigation of custody-related incidents.

Examples include:

- Reported device damage.
- Missing accessories.
- Device identity discrepancies.
- Unconfirmed transfers.
- Unauthorized possession.
- Incorrect storage location.
- Disagreement about the condition at receipt or handover.
- Other unexplained custody discrepancies.

An incident record should identify:

- Associated device and repair order.
- Relevant custody event or period.
- Date and time of discovery.
- Person reporting the incident.
- Description.
- Supporting evidence.
- Responsible investigator or manager.
- Investigation findings.
- Resolution and corrective actions.

Investigations must not overwrite the original intake, dispatch, receipt, or handover records.

The system should preserve both the original evidence and subsequent findings.

## Corrections to Custody Records

Historical custody records must not be silently edited to conceal mistakes or discrepancies.

Corrections must use a separate, explicitly authorized correction record.

A correction record should preserve:

- The original event.
- The corrected information.
- The reason for correction.
- The person requesting the correction.
- The person authorizing it, where required.
- The timestamp.
- Supporting evidence, where applicable.

The original event must remain available for historical inspection.

Corrections must not be used to fabricate an unrecorded transfer or conceal an actual custody incident.

The current custody state must be recalculated or reconciled using the original event and its authorized correction.

## Relationship with Repair Orders and Tasks

Custody records must remain associated with the relevant device and repair order.

Task execution and custody are related but separate concepts.

For example:

- A task may be awaiting parts while the device remains in secure storage.
- A task may be completed while the device remains in the organization's custody awaiting collection.
- A device may be transferred to another branch without changing the original repair-order registration branch.
- A device may be returned after partial task completion while other tasks remain unresolved.

A repair-task state transition must not automatically imply a physical custody transition.

Similarly, a custody transition must not automatically mark repair tasks as completed.

## Security and Access Control

Custody operations must respect the organization isolation and authorization rules established in ADR-006.

The system must ensure that:

- Employees can access custody records only within their authorized organization and branch scope.
- Custody transfers are performed only by appropriately authorized personnel.
- Receiving acknowledgement is attributable to the receiving employee.
- Historical custody records cannot be silently modified.
- Sensitive device identifiers and evidence are appropriately protected.
- Cross-organization device references are rejected.
- Administrative privileges do not accidentally bypass custody controls.

The system must deny unauthorized custody operations by default.

## Auditability

Significant custody events must be recorded through the audit mechanism established in ADR-009.

This includes:

- Initial device receipt.
- Custodian changes.
- Significant internal movements.
- Branch dispatch.
- Branch receipt.
- Transfer discrepancies.
- External service transfers.
- Customer handover.
- Partial handover.
- Custody incidents.
- Authorized corrections.
- Custody-related access or security exceptions.

Critical audit records must be written consistently with the business operation they describe.

The custody history and audit trail serve related but distinct purposes.

Custody records describe physical possession and responsibility.

Audit records describe significant system and business actions, including who performed them.

## Testing Strategy

Tests should verify that:

- Devices have sufficient identifying information.
- Initial intake records the required condition and accessory information.
- Visible damage requires supporting photographic evidence.
- Customer-reported problems remain distinct from employee inspection findings.
- Customer acknowledgement is distinguishable from employee confirmation.
- Physical custodian and administrative repair-order responsibility are separate.
- Registration branch, operational branch, and physical location remain distinct.
- Custody changes create historical events.
- Ordinary operations cannot silently overwrite or delete custody events.
- Employee-to-employee transfers require appropriate receiving acknowledgement.
- Branch dispatch and receipt are separate events.
- Dispatch alone does not confirm receiving custody.
- Unconfirmed transfers remain visible.
- The in-transit custodian is identifiable.
- Receiving branches can report discrepancies.
- Discrepancies preserve original dispatch and receipt information.
- Physical location changes do not automatically alter repair-task status.
- External service transfers and returns are traceable.
- Customer handover identifies the actual collecting person.
- Delegated collection requires appropriate authority.
- Partial handover identifies resolved tasks and preserves outstanding task states.
- Returning the device does not automatically complete unresolved tasks.
- Handover does not incorrectly close the repair order.
- Custody incidents preserve original evidence.
- Corrections preserve original events and require appropriate authorization.
- Cross-organization and unauthorized branch access is rejected.
- Significant custody events create appropriate audit records.
- Concurrent or contradictory custody transitions are rejected or safely reconciled.

## Consequences

### Positive

- Provides reliable physical device accountability.
- Establishes clear responsibility during employee and branch transfers.
- Preserves initial device condition and accessory evidence.
- Improves investigation of damage and missing-item disputes.
- Supports multi-branch repair operations.
- Distinguishes administrative assignment from physical possession.
- Supports partial and final customer handover.
- Preserves historical custody information.
- Improves operational transparency and customer confidence.
- Establishes a foundation for future custody automation and tracking integrations.

### Trade-offs

- More detailed custody records and transfer workflows.
- Additional employee responsibilities during intake and handover.
- Branch transfers require coordination between sending and receiving employees.
- Evidence storage requires appropriate access, retention, and privacy policies.
- Outstanding and disputed transfers require operational monitoring.
- Partial handover requires careful coordination with repair-task and order-closure rules.

## Alternatives Considered

### Editable Current-Custodian and Location Fields Only

Rejected because it would not preserve a reliable history of physical possession or responsibility changes.

### Automatic Transfer Acceptance on Dispatch

Rejected because dispatch does not establish that the receiving branch actually received and accepted the device.

### Treating Administrative Assignment as Physical Custody

Rejected because the employee coordinating a repair order may not physically possess the device.

### Overwriting Incorrect Custody Records

Rejected because it would destroy historical evidence and make investigations unreliable.

### Treating Partial Task Completion as Partial Physical Device Handover

Rejected as a literal physical model because the device is a single object. Partial handover must represent the return of the whole device with an explicit record of which tasks and deliverables have been resolved and which remain outstanding.

## Implementation Guidance

The initial implementation should:

- Establish explicit device custody records and custody events.
- Separate registration branch, operational branch, and physical location.
- Separate physical custodian from administrative repair-order responsibility.
- Record device identity, initial condition, accessories, and receiving employee at intake.
- Require photographs for visible damage.
- Support employee-to-employee custody transfers.
- Support branch dispatch and receiving confirmation as separate events.
- Track devices while in transit.
- Allow discrepancies to be recorded without destroying original evidence.
- Support external service transfers and returns.
- Record customer and authorized-collector handover.
- Support partial handover while preserving outstanding task states.
- Preserve original custody events when corrections are made.
- Protect custody records through organization and branch authorization.
- Record significant events through ADR-009's audit mechanism.

The exact data model, transfer state transitions, evidence-storage mechanism, incident workflow, and retention policies will be refined during technical implementation.
