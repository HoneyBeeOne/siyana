# ADR-016: Inventory and Parts Management Architecture

- **Status:** Accepted
- **Date:** 2026-12-20
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana must manage the parts and consumables required to perform smartphone repairs.

Repair activities may consume replacement components, use consumable materials, or remove defective components from customer devices. These operations affect inventory availability, repair cost, traceability, and operational accountability.

The architecture must support:

- Multiple organizations and branches.
- Multiple inventory locations within an organization or branch.
- Parts and consumables with different identification requirements.
- Stock receipts, consumption, returns, transfers, and adjustments.
- Reservations for approved repair work.
- Traceability between inventory movements and repair activities.
- Components that may require serial-number or batch-level tracking.
- Controlled corrections and preservation of inventory history.

Inventory must remain a distinct business capability rather than becoming a collection of stock fields embedded in repair orders or repair activities.

Siyana should initially support practical inventory management for a small repair operation without introducing a complete procurement, accounting, warehouse-management, or enterprise resource planning system.

## 2. Decision

Siyana will implement inventory as a distinct domain capability responsible for stock records, inventory locations, reservations, movements, and stock integrity.

Inventory changes will be represented through explicit, traceable business operations.

The system will maintain a clear distinction between:

1. Parts and consumables recorded in the organization's inventory.
2. Parts reserved for anticipated repair work.
3. Parts actually consumed during repair execution.
4. Parts returned to available inventory.
5. Components removed from customer devices.
6. Parts transferred between inventory locations.
7. Corrections and adjustments to recorded stock.

Repair execution will reference inventory records when components are used or removed, but inventory rules will remain within the inventory capability.

## 3. Inventory Ownership and Organization Boundaries

### 3.1 Organization Ownership

Inventory belongs to an organization.

An organization may operate multiple branches and inventory locations.

Inventory records must never be accessible across organizations unless a future, explicitly authorized integration establishes such access.

### 3.2 Branch and Location Scope

Inventory may be stored at:

- A branch's main stock location.
- A branch's secondary storage location.
- A central warehouse.
- Another explicitly registered organization-owned location.

Each inventory location must belong to exactly one organization.

A location may optionally be associated with a branch.

The architecture must distinguish the location where stock physically exists from the branch responsible for managing it.

### 3.3 Shared Inventory

The initial implementation will not assume that separate branches share an unrestricted stock balance.

Stock availability must be calculated or maintained at the relevant inventory location.

A branch may request or receive a transfer from another location, but the transfer must be explicitly recorded.

## 4. Part and Consumable Catalog

### 4.1 Part Identity

Siyana will maintain organization-scoped inventory item records.

An inventory item may represent:

- A smartphone replacement component.
- A repair consumable.
- A tool or other trackable stock item, if the organization chooses to manage it through inventory.

Examples include displays, batteries, charging ports, connectors, adhesives, and other repair materials.

### 4.2 Item Information

An inventory item may contain:

- Internal item code or SKU.
- Name and description.
- Category.
- Manufacturer or brand.
- Supplier reference, where applicable.
- Unit of measurement.
- Relevant device models or compatibility information.
- Tracking requirements.
- Active or inactive status.

The system must not assume that every component has a globally standardized part number.

Organizations may maintain their own internal item codes and descriptions.

### 4.3 Compatibility Information

An item may be associated with one or more device models or compatible device families.

Compatibility information is intended to support employee decisions and inventory search.

The initial implementation must not treat compatibility records as an authoritative guarantee that a part is suitable for a particular repair.

Compatibility data must remain editable and traceable to its source where practical.

### 4.4 Identification and Tracking

Not every inventory item requires the same identification method.

The architecture must support:

- Quantity-based tracking.
- Batch or lot tracking.
- Individual serial-number tracking.

Tracking requirements should be defined at item level.

For example:

- Adhesive may be managed by quantity.
- A batch of replacement displays may be tracked by lot.
- Individually serialized components may require unique identification.

The system should not force serial-number or batch tracking on every inventory item.

## 5. Inventory Stock Records

Inventory quantities must be associated with both an inventory item and an inventory location.

The system must distinguish:

- Physical quantity on hand.
- Quantity reserved for repair or other authorized operations.
- Quantity available for allocation.

The conceptual relationship is:

**Available quantity = Quantity on hand − Quantity reserved**

Reserved stock remains physically present in inventory. A reservation is not a stock movement and must not be recorded as consumption.

The system must not silently treat unavailable, reserved, damaged, or quarantined stock as available.

Where stock is held under different conditions, the architecture should allow its availability to be represented explicitly.

## 6. Inventory Movements

### 6.1 Movement-Based Architecture

Inventory changes must be represented through explicit movement records.

A movement must record, as applicable:

- Organization.
- Source location.
- Destination location.
- Inventory item.
- Quantity and unit.
- Batch or serial identification, where required.
- Movement type.
- Actor responsible.
- Timestamp.
- Related repair order or task, where applicable.
- Related repair activity, where applicable.
- Reason or supporting reference.
- Relevant notes and evidence.

Inventory history must remain traceable.

Ordinary inventory operations must not silently overwrite previous movement records.

### 6.2 Supported Movement Types

The initial architecture must support:

1. **Receipt:** Stock entering an organization's inventory.
2. **Consumption:** Stock used during an authorized repair activity.
3. **Return:** Previously issued stock returned to inventory.
4. **Transfer:** Stock moved between inventory locations.
5. **Adjustment:** An explicitly authorized correction to recorded stock.
6. **Reversal:** A compensating movement correcting an earlier erroneous movement.

Movement types must have explicit business rules.

The implementation should not allow arbitrary quantity changes without a corresponding recorded operation.

### 6.3 Receipts

A receipt increases stock at a specific inventory location.

A receipt may reference:

- Supplier.
- Purchase or delivery reference.
- Invoice or document reference.
- Batch or serial information.
- Receiving employee.
- Date and quantity.

The initial system does not need to implement a complete purchasing or supplier-payment workflow.

Stock may be received through a controlled manual operation.

### 6.4 Consumption

Consumption records that inventory has been used.

When a component is consumed during repair execution, the consumption movement must reference the relevant repair task and execution activity.

The movement must preserve the identity of the component or batch consumed when tracking requirements apply.

Consumption must not be inferred merely because a repair task was completed.

### 6.5 Returns

Unused components may be returned to inventory.

The return operation must reference the original issue or reservation where applicable.

A returned item must not automatically become available if its condition is uncertain.

The system should support an explicit disposition, such as:

- Available for use.
- Damaged.
- Quarantined.
- Requires inspection.

### 6.6 Transfers

Transfers between inventory locations must be explicit.

The architecture must preserve the relationship between the source and destination locations.

A transfer must not create or destroy stock merely because a user changes a location field.

The initial implementation may represent a transfer as one business operation containing corresponding source and destination movement records.

The system should prevent the same transfer from being applied more than once.

### 6.7 Adjustments

Inventory adjustments may be necessary because of:

- Physical stock counts.
- Data-entry errors.
- Damaged or lost parts.
- Unrecorded historical discrepancies.
- Other justified operational corrections.

Every adjustment must include a reason and the responsible actor.

Adjustments must not erase the history that led to the discrepancy.

Organizations may configure approval requirements for adjustments, particularly for high-value or sensitive components.

### 6.8 Reversals and Corrections

An incorrect movement must not be silently edited or deleted after it has affected stock.

Corrections should use explicit compensating movements linked to the original movement.

The system must preserve both the original operation and its correction.

This ensures that historical stock balances and repair records remain explainable.

## 7. Reservations and Allocation

### 7.1 Reservation Purpose

Siyana will support reserving inventory for anticipated repair work.

A reservation indicates that a quantity is allocated to a particular operational purpose.

For example, a replacement display may be reserved for a repair task after the customer has authorized the relevant work.

### 7.2 Reservation Scope

Reservations should be associated with:

- Organization.
- Inventory location.
- Inventory item.
- Quantity.
- Relevant repair order or task.
- Employee or process responsible.
- Creation timestamp.
- Reservation status.

The system should support reservation release and cancellation.

### 7.3 Reservation Lifecycle

A reservation may be:

- Active.
- Partially fulfilled.
- Fulfilled.
- Released.
- Cancelled.

The system must preserve reservation history.

### 7.4 Reservations and Repair Authorization

A reservation does not authorize repair work.

Repair authorization remains governed by ADR-011.

Likewise, a reservation does not establish that a component has been consumed.

Consumption must be recorded when the component is actually used.

### 7.5 Availability and Concurrency

The system must prevent multiple concurrent reservations from allocating more stock than is available.

Reservation creation and stock availability checks must be transactionally consistent.

Stale requests must not bypass current availability.

## 8. Integration with Repair Execution

### 8.1 Separation of Responsibilities

Repair execution records work performed.

Inventory records stock changes.

These are separate responsibilities, but they must remain consistent when a repair activity consumes or returns an inventory item.

ADR-014 remains responsible for repair activity records.

This ADR is responsible for inventory movements and stock integrity.

### 8.2 Component Consumption During Repair

When an employee records that a replacement component was used:

1. The system identifies the relevant repair task and execution activity.
2. The employee identifies the inventory item and quantity.
3. The system validates the employee's authorization and inventory availability.
4. The system records the execution component usage.
5. The system records the corresponding inventory consumption.
6. Both operations succeed or fail together within the appropriate database transaction.

The system must not record successful consumption without the corresponding execution record, or vice versa.

### 8.3 Actual Usage and Reservations

Actual consumption may differ from the original reservation.

The system must support partial consumption and release of unused reserved quantities.

It must not assume that every reserved component will be used.

### 8.4 Components Removed from Customer Devices

A component removed from a customer's device is not automatically organization-owned inventory.

The architecture must distinguish customer-owned removed components from organization-owned stock.

If a removed component is retained temporarily by the repair business, its custody must be recorded in accordance with the device custody principles in ADR-012.

The component must not silently become available inventory.

If an organization later acquires ownership of a removed component through an explicitly recorded process, it may be registered as inventory under the applicable rules.

### 8.5 Rework and Replacement Components

If a repair requires additional components during rework:

- The additional consumption must be recorded.
- The new consumption must reference the relevant execution activity.
- Previous consumption records must remain intact.
- Any additional work requiring customer authorization must follow ADR-011.

A failed quality-control assessment does not automatically reverse component consumption.

Inventory returns must represent actual physical returns, not merely an unsuccessful repair outcome.

## 9. Item Condition and Stock Disposition

Not all physically present stock is usable.

The architecture should distinguish stock that is:

- Available.
- Reserved.
- Damaged.
- Quarantined.
- Under inspection.
- Otherwise unavailable.

The initial implementation should use explicit stock dispositions rather than assuming that all received or returned parts are immediately usable.

Changing an item's disposition must be traceable.

The system must prevent unavailable stock from being reserved or consumed through ordinary operations.

## 10. Supplier and Cost Information

Inventory records may reference suppliers and acquisition information.

The initial architecture should allow recording:

- Supplier identity.
- Supplier item reference.
- Receipt date.
- Purchase reference.
- Unit acquisition cost, where known.
- Currency.
- Relevant documentation.

However, this ADR does not establish a full purchasing, accounts payable, tax, or financial accounting system.

Cost information must not be confused with customer quotation prices.

Customer quotations remain governed by ADR-011.

The implementation should preserve the acquisition information associated with a receipt rather than relying exclusively on a mutable current item price.

A comprehensive inventory valuation methodology may be addressed separately if required.

## 11. Inventory History and Auditability

Inventory operations affect business assets and must be auditable.

The system must preserve:

- Who performed an operation.
- What item was affected.
- Which location was affected.
- The quantity involved.
- The movement type.
- When the operation occurred.
- The reason or related business reference.
- Any subsequent correction or reversal.

Important operations must integrate with the application-level audit architecture established in ADR-009.

Inventory movement history must not be treated as a replacement for the general audit trail.

The two records serve related but distinct purposes:

- Inventory movements explain stock changes.
- Audit records explain significant business and security actions.

Credentials, authentication tokens, and unnecessary sensitive customer information must not be stored in inventory records or audit details.

## 12. Permissions and Organization Isolation

Inventory operations must enforce organization isolation and explicit authorization.

The architecture should distinguish permissions for:

- Viewing inventory.
- Creating or editing item catalog information.
- Receiving stock.
- Creating reservations.
- Releasing reservations.
- Recording consumption.
- Returning stock.
- Initiating transfers.
- Receiving transfers.
- Recording adjustments.
- Approving sensitive adjustments.
- Viewing inventory history and cost information.

Permissions must be enforced server-side.

Branch assignments and location responsibilities must be respected.

Users must not gain access to another organization's inventory by manipulating request parameters, identifiers, or API calls.

The implementation must follow ADR-006.

## 13. Transactional Consistency and Concurrency

Inventory operations must preserve stock integrity under concurrent activity.

The implementation must ensure:

- Stock cannot be consumed beyond available quantity.
- Reservations cannot collectively exceed available stock.
- A transfer cannot be applied more than once.
- Duplicate requests cannot silently create duplicate movements.
- Consumption and repair execution records remain consistent.
- Corrections preserve the original movement.
- Inventory disposition changes cannot bypass availability rules.

Related operations must use appropriate database transactions and concurrency controls.

The system should use explicit business operations rather than allowing direct, unvalidated changes to stock balances.

Where a stock balance is maintained for efficient querying, it must remain consistent with the authoritative movement history.

## 14. Data Integrity and Historical Records

Inventory movements and completed business operations must be protected from ordinary modification and deletion.

Corrections should use compensating records.

Catalog information may be updated as business needs change, but historical movements must retain enough information to explain the original operation.

Deactivating an inventory item must not remove its historical references.

An item with historical movements must remain identifiable.

The system should preserve the distinction between current catalog information and historical transaction details.

## 15. Initial Implementation Scope

The initial implementation should include:

1. Organization-scoped inventory item catalog.
2. Inventory locations.
3. Location-specific stock tracking.
4. Basic unit-of-measure support.
5. Receipts.
6. Consumption linked to repair execution.
7. Returns and stock disposition.
8. Transfers between locations.
9. Controlled adjustments and reversals.
10. Reservations linked to repair orders or tasks.
11. Basic batch and serial tracking where configured.
12. Inventory history.
13. Permissions and organization isolation.
14. Transactional consistency and concurrency protection.
15. Audit integration.

The implementation should remain practical for a small repair operation.

It should not require every organization to use every tracking capability.

## 16. Deferred Capabilities

The following capabilities are intentionally outside the initial scope:

- Full procurement and purchase-order management.
- Supplier payment and accounts payable.
- Comprehensive accounting integration.
- Advanced warehouse optimization.
- Automated demand forecasting.
- AI-based stock recommendations.
- Automatic supplier ordering.
- Complex multi-stage procurement approvals.
- Advanced barcode and RFID infrastructure.
- Universal manufacturer part-number databases.
- Automated compatibility verification.
- Advanced inventory valuation and accounting methods.
- Inter-organization inventory sharing.
- Complex consignment and third-party ownership workflows.

These capabilities may be considered later when supported by actual operational requirements.

## 17. Testing Requirements

Inventory implementation must include tests for:

### Stock Integrity
- Receipts increase stock correctly.
- Consumption decreases stock correctly.
- Returns restore stock only when appropriate.
- Transfers preserve total stock across locations.
- Adjustments preserve movement history.
- Reversals correctly compensate for original movements.
- Unavailable stock cannot be consumed.

### Reservations
- Reservations reduce available quantity without changing physical quantity.
- Multiple reservations cannot exceed available stock.
- Partial fulfillment works correctly.
- Released reservations restore availability.
- Concurrent reservations cannot oversubscribe stock.

### Repair Integration
- Consumption is linked to the correct repair task and execution activity.
- Execution and inventory records succeed or fail together.
- Actual consumption may differ from reserved quantity.
- Failed QC does not automatically reverse consumption.
- Customer-owned removed components are not automatically registered as inventory.

### Security and Audit
- Organization isolation is enforced.
- Branch and location permissions are respected.
- Unauthorized adjustments are rejected.
- Inventory movements are traceable.
- Corrections do not erase original history.

### Concurrency
- Concurrent consumption cannot create negative stock.
- Duplicate operations do not create duplicate movements.
- Transfers cannot be applied more than once.
- Balance records remain consistent with movement history.

## 18. Alternatives Considered

### Alternative A: Store Stock Quantities Directly on Inventory Items

This approach is simple but does not preserve sufficient information about how stock changed.

It makes historical reconstruction, auditing, transfers, and corrections difficult.

Rejected because inventory changes require traceability.

### Alternative B: Store Component Usage Only on Repair Activities

This records which components were used but does not provide a reliable inventory-management model.

It cannot adequately support receipts, reservations, transfers, stock counts, or other inventory operations.

Rejected because repair execution and inventory management have distinct responsibilities.

### Alternative C: Implement a Full ERP-Style Inventory System Immediately

This could provide extensive procurement, accounting, warehouse, and valuation capabilities.

However, it introduces unnecessary complexity before Siyana has validated its core repair workflows.

Rejected for the initial implementation.

### Alternative D: Allow Manual Stock Corrections Without Movement Records

This may appear convenient for small businesses but makes stock discrepancies difficult to investigate.

Rejected because all meaningful stock changes must remain explainable.

## 19. Consequences

### Positive Consequences

- Inventory becomes an independent and reusable business capability.
- Stock changes remain traceable.
- Repair execution and inventory records remain consistent.
- Organizations can manage multiple branches and storage locations.
- Reservations improve operational planning.
- Batch and serial tracking can be introduced where needed.
- Inventory corrections do not erase historical information.
- Future procurement and accounting integrations have a clear foundation.

### Trade-offs

- Movement-based inventory requires more structured implementation than directly editing quantities.
- Transactional consistency introduces concurrency and testing requirements.
- Reservations and stock dispositions add operational complexity.
- Organizations must record inventory operations consistently to obtain reliable stock balances.
- Historical records require careful handling when catalog information changes.

These trade-offs are accepted because inventory integrity and repair traceability are central to Siyana's operational requirements.

## 20. Implementation Guidance

The implementation should follow the existing architectural principles:

- Modular monolith.
- Clear domain and application boundaries.
- Server-side business rules.
- PostgreSQL transactions and integrity constraints.
- Explicit permissions and organization isolation.
- Application-level auditability.
- Automated tests for critical business and security rules.

Inventory operations should be exposed through application services rather than scattered across views, serializers, or model signals.

The implementation should introduce the minimum abstractions needed to support the defined operations.

Stock balances may be stored or calculated according to practical performance requirements, provided that movement history remains authoritative and consistency is enforced.

Implementation should proceed incrementally, beginning with the item catalog, locations, receipts, and stock movements before integrating reservations and repair consumption.

## 21. Final Decision Principle

Inventory is the organization's traceable record of parts and consumables under its control.

Every meaningful stock change must have an explicit business operation and an explainable history.

Repair execution records what was done to a customer's device; inventory records what happened to the organization's stock.

These responsibilities must remain distinct while preserving transactional consistency wherever they interact.
