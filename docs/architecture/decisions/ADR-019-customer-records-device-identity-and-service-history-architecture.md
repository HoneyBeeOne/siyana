# ADR-019: Customer Records, Device Identity, and Service History Architecture

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana needs reliable customer and device records to support repair intake, customer communication, repair history, warranty claims, financial transactions, and future customer-facing capabilities.

These records are related, but they represent different domain concepts.

A customer represents an individual or organization that interacts with a repair business.

A device represents a physical item that may be submitted for inspection, diagnosis, repair, or another service.

A customer-device relationship records an association between a customer and a device. Such an association may represent ownership, possession, responsibility, or another explicitly identified relationship.

A service history represents the traceable history of services and related activities associated with a device and, where appropriate, a customer.

Combining these concepts into a single record would create ambiguity when devices change owners, representatives submit devices on behalf of others, or multiple customers interact with the same device over time.

Siyana therefore requires distinct customer, device, relationship, and service-history concepts with explicit links between them.

## 2. Decision

Siyana will implement customer records, device identity, customer-device relationships, and service-history access as distinct but integrated domain capabilities.

The architecture will follow these principles:

1. Customer records are organization-scoped.
2. Device records are organization-scoped.
3. Customer identity and device identity are separate.
4. Customer-device relationships are explicit and historically traceable.
5. The person requesting a service is not automatically assumed to be the device owner.
6. Device identifiers are useful evidence of identity but do not independently establish legal ownership.
7. Service history is derived from authoritative operational records rather than maintained as a separate editable copy.
8. Historical transactions must retain their original customer, device, and relationship context.
9. Duplicate detection and merging must be controlled, authorized, and auditable.
10. Personal and device information must be protected through organization isolation, permissions, and data minimization.

## 3. Domain Boundaries

The customer and device domain is responsible for:

- Customer identity records.
- Customer contact information.
- Individual and business customer classifications.
- Device identity records.
- Device descriptive attributes and identifiers.
- Customer-device relationships.
- Requester and representative associations.
- Duplicate detection and controlled record merging.
- Access to consolidated service history.

It is not responsible for implementing the business rules owned by other domains.

In particular:

- Repair orders and task lifecycles remain governed by ADR-010.
- Quotations and customer authorization remain governed by ADR-011.
- Device custody and handover remain governed by ADR-012.
- Inspection and diagnostics remain governed by ADR-013.
- Repair execution remains governed by ADR-014.
- Quality control remains governed by ADR-015.
- Inventory and parts remain governed by ADR-016.
- Warranty and repair claims remain governed by ADR-017.
- Payments, invoicing, and financial transactions remain governed by ADR-018.

The customer and device domain provides identity references and relationships to these capabilities without taking ownership of their operational records.

## 4. Organization-Scoped Records

Customer and device records will initially belong to one organization.

A customer interacting with two independent repair businesses may therefore have two separate customer records.

Likewise, the same physical device may have separate organization-scoped device records in different businesses.

This approach prevents one organization from automatically discovering another organization's customer directory, device records, or service history.

The initial architecture will not introduce a global customer identity or global device registry.

Cross-organization identity matching, customer-controlled portability, and authorized data sharing may be considered in a future decision.

All access must be scoped to the active organization and validated server-side.

Organization isolation must apply to:

- Customer records.
- Contact information.
- Device records and identifiers.
- Customer-device relationships.
- Duplicate detection and merging.
- Service-history queries.
- Exports and reports.
- Background jobs and integrations.

A record identifier must never be treated as proof that the current user is authorized to access the record.

## 5. Customer Records

A customer record represents an individual or business that interacts with the organization.

The initial implementation will support:

- Individual customers.
- Business or organizational customers.

Customer records should contain only information needed for legitimate operational purposes.

Depending on customer type and business requirements, attributes may include:

- Customer type.
- Display name.
- Legal or registered name, where applicable.
- Contact methods.
- Preferred communication channel.
- Relevant operational notes.
- Record creation and update timestamps.
- Record status.

The exact required fields may vary by customer type and applicable legal requirements.

The system should not require an email address when another valid contact method, such as a telephone number, is sufficient.

Customer records must not require unnecessary personal information merely to register a repair.

### 5.1 Individual Customers

An individual customer represents a natural person interacting with the organization.

The system may record:

- Name.
- One or more telephone numbers.
- Email address, if provided.
- Preferred communication method.
- Relevant communication preferences.
- Limited operational notes.

The architecture must not assume that a telephone number or email address uniquely identifies a person.

Contact information can be shared, changed, reused, or entered incorrectly.

### 5.2 Business Customers

A business customer represents a company or other organization interacting with the repair business.

The system may record:

- Business or organization name.
- Relevant registration or tax identifiers where legitimately required.
- Business contact details.
- Authorized contacts or representatives.
- Relevant billing information.

A business customer may have multiple contacts.

The person communicating with the repair business on behalf of a business customer must be represented separately from the business customer itself.

The system must not assume that every contact associated with a business has authority to approve quotations, authorize work, or receive devices.

Such authority must be established and recorded according to the applicable business process.

## 6. Customer Contact Information

Customer contact information will be represented independently enough to support multiple contact methods.

The architecture should support:

- Multiple telephone numbers.
- Email addresses.
- Other explicitly supported communication methods in the future.
- Contact labels, such as primary, secondary, or business.
- Preferred contact methods.
- Active and inactive contact records where necessary.

Contact information changes must not silently rewrite historical evidence.

Where a historical transaction needs to preserve the contact details used at the time, the relevant transaction or communication record must retain an appropriate snapshot or immutable reference.

The system must distinguish between:

- Current customer contact information.
- Contact information recorded at the time of a transaction.
- Contact information supplied for a particular service request.

Changing a customer's current telephone number must not alter historical payment receipts, authorizations, or other records that need to preserve their original context.

The application must avoid treating contact details as authentication credentials.

## 7. Device Identity

A device represents a physical item that may receive services from the organization.

A device record is separate from:

- The customer who currently uses or owns it.
- The person who submits it.
- A repair order.
- An individual repair task.
- A device catalog entry describing its model.

The initial implementation will focus on smartphones while allowing the domain model to support other repairable device categories later.

### 7.1 Device Attributes

Depending on device category and available information, a device record may contain:

- Device category.
- Manufacturer.
- Model.
- Model variant.
- Color.
- Storage capacity.
- Physical description.
- Serial number.
- IMEI or other applicable identifiers.
- Other relevant distinguishing characteristics.

Not every attribute must be available or required.

The system must support devices whose identifiers are:

- Missing.
- Unreadable.
- Damaged.
- Inaccessible.
- Not applicable.
- Not yet verified.

An employee must be able to register a device when a reliable unique identifier is unavailable.

### 7.2 Device Catalog and Individual Device Records

The architecture must distinguish a model catalog from an individual physical device.

A device catalog entry describes a model or model variant.

An individual device record represents one physical device.

Multiple physical devices may refer to the same catalog entry.

The catalog must not be used as a substitute for an individual device record.

Device catalog management may later support standardized manufacturer and model data, but the initial implementation must not depend on external manufacturer databases.

### 7.3 Device Identifiers

The system may record identifiers such as:

- Serial numbers.
- IMEI numbers.
- Other manufacturer-issued identifiers.
- Organization-assigned internal references.

Identifiers must be associated with an identifier type and the relevant device.

The architecture must not assume that every device has every identifier type.

An identifier may be unavailable or uncertain, and the system must preserve that distinction.

Identifier values should be normalized where appropriate for comparison, while preserving the originally recorded value when necessary for traceability.

### 7.4 Identifier Uniqueness

Device identifiers must not be assumed to be globally unique across all organizations.

The initial system will enforce applicable uniqueness rules within the relevant organization and identifier type, subject to the limitations of the identifier.

A duplicate identifier may indicate:

- An existing device record.
- An incorrectly entered identifier.
- A shared or reused identifier.
- A replacement board or component.
- A device identity discrepancy.
- A legitimate exceptional case.

A duplicate detection result must not automatically establish that two records represent the same physical device.

The application must provide a controlled review process.

### 7.5 Sensitive Device Identifiers

Some identifiers, particularly IMEI and serial numbers, may be sensitive operational information.

Access must be restricted according to business need and permissions.

The system should avoid displaying full sensitive identifiers in contexts where a partial or masked value is sufficient.

Identifiers must not be included unnecessarily in application logs, analytics, notifications, or external integrations.

## 8. Customer-Device Relationships

A customer-device relationship represents an explicitly recorded association between a customer and a device.

It must not be assumed that a device has one permanent customer.

The architecture must support relationships such as:

- Owner.
- Current user.
- Person responsible for the device.
- Business or employer responsible for the device.
- Authorized representative.
- Other explicitly defined relationships.

The relationship type must communicate what is known rather than imply a stronger legal conclusion than the available evidence supports.

### 8.1 Relationship History

Relationships may change over time.

The system must preserve relevant historical associations, including:

- Customer.
- Device.
- Relationship type.
- Start date or effective date, when known.
- End date, when known.
- Recording employee.
- Recording timestamp.
- Source or basis of the relationship.
- Verification status, where applicable.
- Relevant notes.

A relationship may have an unknown start date.

The system must not invent historical dates merely because a record was created on a particular date.

Ending a relationship must preserve the historical record.

A new relationship must not silently overwrite an earlier one.

### 8.2 Ownership and Possession

The system must distinguish ownership from possession and submission.

A person who brings a device to the repair business is not automatically its legal owner.

The system may record that a customer declared ownership or presented the device as theirs.

Such a declaration is a recorded statement, not independent legal verification.

The architecture must allow the business to record the basis of an ownership or responsibility claim without presenting an unverified claim as an established legal fact.

### 8.3 Multiple Relationships

A device may have multiple relevant customer relationships.

For example:

- A parent may submit a device used by a child.
- An employee may submit a company-owned device.
- A family member may bring a device on behalf of its owner.
- A business may be responsible for devices used by several employees.

The model must not force all such cases into a single permanent owner field.

Where a particular workflow requires selecting a primary customer association, that selection must be explicit and must not erase other relationships.

## 9. Service Requester and Authorized Representative

The person requesting service must be distinguishable from the customer associated with the device.

A repair order may involve:

- The customer who is paying for the service.
- The person who physically submits the device.
- The declared device owner.
- The person authorized to approve work.
- The person authorized to receive the device.
- A business contact acting on behalf of an organization.

These roles may be held by the same person, but the system must not assume that they always are.

The repair order or relevant operational record must preserve the identity and role of the people involved.

Where an employee records that someone is acting as a representative, the record should include the basis or confirmation of that authority when appropriate.

Authority to submit a device must not automatically imply authority to:

- Approve a quotation.
- Authorize additional repair work.
- Receive a refund.
- Change customer contact information.
- Receive the device at handover.

Those permissions remain subject to the relevant business rules and authorization processes.

Customer authorization remains governed by ADR-011.

Device custody and handover remain governed by ADR-012.

## 10. Repair Order Associations

A repair order must reference the relevant organization-scoped customer and device records.

The order must preserve the identity context applicable when it was created.

The architecture must support the following distinctions:

- The customer associated with the order.
- The physical device being serviced.
- The person submitting the device.
- The declared owner or responsible party, where recorded.
- Other authorized representatives involved in the service.

A repair order must not depend on the current customer-device relationship to reconstruct its historical context.

If the customer-device relationship changes later, the existing repair order must continue to reference the historical association applicable to that transaction.

A device may have multiple repair orders over time.

Each repair order retains its own lifecycle, authorization, custody, execution, quality-control, and financial records.

The device record must not become a replacement for the repair-order record.

## 11. Service History

Service history provides a consolidated view of relevant operational records associated with a customer or device.

It is a read-oriented capability, not an independently editable source of business truth.

The service history must be assembled from authoritative domain records.

Depending on permissions and relevance, a device history may include:

- Repair orders.
- Reported problems.
- Inspection and diagnostic findings.
- Quotations and authorization decisions.
- Repair activities.
- Parts installed or removed.
- Quality-control results.
- Warranty records and claims.
- Device custody and handover events.
- Relevant invoices and payment records.

A customer history may include service interactions involving devices associated with that customer, subject to the applicable relationship and access rules.

### 11.1 No Duplicated Operational Truth

The service-history view must not create a second editable copy of the underlying operational records.

For example:

- Repair execution remains authoritative in the repair execution domain.
- Inventory consumption remains authoritative in the inventory domain.
- Payment records remain authoritative in the financial domain.
- Warranty decisions remain authoritative in the warranty domain.
- Custody events remain authoritative in the custody domain.

The history view references and presents these records.

Any future denormalized read model or search index must be rebuildable from authoritative records or otherwise have an explicitly documented consistency strategy.

### 11.2 Historical Accuracy

Historical records must preserve the facts applicable at the time of the transaction.

Updating a customer name, device description, or current relationship must not silently rewrite the historical meaning of an already completed repair order.

Where a historical snapshot is needed, it must be recorded explicitly.

Corrections must preserve the original information and record the correction history according to the relevant domain's rules.

### 11.3 Partial and Restricted History

A user may be authorized to view a repair order but not every associated financial or sensitive device detail.

Service-history queries must respect the permissions of the underlying records.

The system must not expose restricted information merely because it appears in a consolidated history view.

A history view must distinguish unavailable information from information that does not exist.

## 12. Duplicate Detection

The system should support identifying potential duplicate customer and device records.

Potential customer matching may consider:

- Similar names.
- Matching telephone numbers.
- Matching email addresses.
- Business identifiers.
- Other explicitly configured attributes.

Potential device matching may consider:

- Matching serial numbers.
- Matching IMEI values.
- Matching manufacturer and model.
- Similar descriptive attributes.
- Existing repair-order references.

Matching attributes are evidence for review, not proof of identity.

The system must not automatically merge customer or device records solely because one or more fields match.

The initial implementation should favor understandable matching rules and human review over complex probabilistic matching.

## 13. Controlled Record Merging

Authorized users may be allowed to merge duplicate customer or device records after review.

A merge is a significant and auditable business operation.

The process must:

1. Identify the records being considered.
2. Verify that they belong to the same organization.
3. Require appropriate permissions.
4. Record the reason for the merge.
5. Identify the surviving record.
6. Preserve the identity of the merged record.
7. Preserve relevant historical relationships and references.
8. Record the acting user and timestamp.
9. Ensure that dependent records remain accessible and traceable.
10. Prevent accidental cross-organization merging.

A merge must not silently delete historical records.

### 13.1 Historical References

Existing repair orders, financial records, warranty claims, custody events, and audit records must remain traceable after a merge.

Where references are redirected to a surviving record, the original identity and merge history must remain recoverable.

The system must distinguish between:

- A record being merged into another record.
- A record being deactivated.
- A record being corrected.
- A record being deleted where deletion is legally and operationally permissible.

These are different operations and must not be treated as interchangeable.

### 13.2 Reversibility

The architecture should preserve sufficient information to support controlled correction of an erroneous merge.

A reversal must itself be an auditable operation.

It must not attempt to erase the original merge event or pretend that the merge never occurred.

The exact operational mechanism may be defined during implementation, but historical traceability is mandatory.

## 14. Data Correction and Record Status

Customer and device records may contain errors or become outdated.

The architecture must support authorized corrections without silently losing historical information.

Possible record states may include:

- Active.
- Inactive.
- Merged.
- Restricted, where appropriate.

The initial implementation should avoid unnecessary lifecycle complexity.

A record being inactive must not make historical transactions inaccessible.

Deactivation must not be used to bypass financial, operational, or legal retention requirements.

Where correction affects an existing transaction, the correction must follow the rules of the domain that owns that transaction.

## 15. Privacy and Data Minimization

Siyana must collect and retain only information reasonably needed for legitimate operational purposes.

The initial architecture must establish the following safeguards:

- Do not require unnecessary personal information.
- Restrict access to sensitive identifiers.
- Avoid storing device contents.
- Avoid storing customer passwords or account credentials.
- Avoid storing screen-lock credentials as ordinary customer or device attributes.
- Do not expose personal information through unrestricted search or reports.
- Avoid placing sensitive information in technical logs.
- Apply organization isolation to every query and background process.
- Preserve appropriate audit history for sensitive operations.

If a repair workflow requires temporary access information, it must be handled through a separately designed and restricted mechanism rather than ordinary customer notes.

This ADR does not authorize collecting or retaining device credentials.

## 16. Retention, Archiving, and Deletion

Customer and device records may be connected to operational, financial, warranty, and legal records.

The architecture must therefore avoid simplistic deletion behavior.

Retention and deletion policies must account for:

- Applicable legal obligations.
- Financial record retention.
- Warranty and claim obligations.
- Audit requirements.
- Customer privacy requests.
- Operational requirements.
- Organization policies.

Where deletion is permitted, it must be controlled and auditable.

Where a record must remain for historical or legal reasons, the system should consider restricting or minimizing personal information rather than breaking historical references.

The precise retention periods and legal rules must be established through appropriate legal and regulatory review for the jurisdictions in which Siyana is deployed.

This ADR does not prescribe universal retention periods.

## 17. Search and Retrieval

The system should support organization-scoped search for:

- Customers.
- Contact details.
- Devices.
- Serial numbers and other permitted identifiers.
- Repair orders.
- Relevant service history.

Search must respect permissions and data visibility rules.

Sensitive identifiers should not be exposed in unrestricted search results.

Search results should provide enough context to help employees distinguish similar records without unnecessarily exposing personal information.

Search must not become a mechanism for discovering records belonging to another organization.

Advanced search, external identity resolution, and AI-based matching are deferred.

## 18. Permissions and Authorization

Access to customer and device information must be governed by explicit permissions.

Potential capabilities include:

- View customer records.
- Create customer records.
- Update customer information.
- View contact information.
- View sensitive device identifiers.
- Create device records.
- Update device descriptions and identifiers.
- Manage customer-device relationships.
- Record requester and representative information.
- View service history.
- Detect potential duplicates.
- Merge customer records.
- Merge device records.
- Export customer or device information.

These capabilities may be grouped into practical roles during implementation.

The architecture must not assume that every employee who can register a repair order can access every sensitive customer or device field.

All authorization decisions must be enforced server-side.

Organization and branch restrictions must be applied consistently.

Privileged operations, including merging and sensitive data exports, require explicit authorization and audit records.

## 19. Auditability

Significant customer and device operations must integrate with ADR-009.

Auditable events should include, where applicable:

- Customer creation.
- Significant customer updates.
- Contact information changes.
- Device creation.
- Device identifier changes.
- Customer-device relationship creation or termination.
- Ownership or responsibility declarations.
- Representative authority records.
- Duplicate review decisions.
- Customer or device merges.
- Merge corrections or reversals.
- Sensitive exports.
- Changes to restricted records.

Audit events should identify:

- Acting user.
- Organization.
- Relevant branch context, where applicable.
- Action.
- Affected entity.
- Timestamp.
- Reason or contextual details where appropriate.

Audit records must not unnecessarily duplicate sensitive personal information or credentials.

The audit trail remains an operational history, not a substitute for the authoritative customer or device record.

## 20. Transactional Consistency

Customer, device, and relationship operations must preserve referential integrity.

Important consistency requirements include:

- A repair order cannot reference a customer or device from another organization.
- A customer-device relationship cannot connect records from different organizations.
- A merge cannot cross organization boundaries.
- A merge must preserve dependent record references.
- Concurrent updates must not silently overwrite important relationship history.
- Duplicate creation must be handled safely under concurrent requests.
- Historical repair-order context must remain stable when current customer or device records change.

Operations that modify multiple related records must use appropriate database transactions.

The implementation must consider database constraints, service-layer validation, and concurrency behavior together.

Application-level validation alone is insufficient for important integrity guarantees.

## 21. Integration with Existing Architecture Decisions

### 21.1 ADR-006: Organization Isolation and Authorization

Customer and device records are organization-scoped.

All access paths must enforce organization isolation, including APIs, background jobs, reports, exports, and service-history queries.

### 21.2 ADR-009: Audit Trail Architecture

Significant customer and device changes, relationship changes, merges, and sensitive operations must produce appropriate audit events.

Historical information must remain traceable.

### 21.3 ADR-010: Repair Order and Task Lifecycle

Repair orders reference organization-scoped customer and device records.

The order preserves the customer and device context applicable when it was created.

The customer and device domains do not take ownership of repair-order lifecycle rules.

### 21.4 ADR-011: Quotation and Customer Authorization

Customer identity and representative information support quotation delivery and authorization.

The customer record alone does not establish authority to approve work.

Authorization must be recorded according to ADR-011.

### 21.5 ADR-012: Device Custody, Transfers and Handover

The device record identifies the physical item.

Custody events identify where the device is, who holds it, and how responsibility changes.

A customer-device relationship must not be treated as proof of current physical custody.

### 21.6 ADR-013: Repair Inspection and Diagnostics

Inspection and diagnostic records reference the relevant device and repair order.

The customer and device domains do not own diagnostic findings or their lifecycle.

### 21.7 ADR-014: Repair Execution

Repair activities reference the relevant repair task and device through the repair-order context.

The device's service history may present execution records without duplicating them.

### 21.8 ADR-015: Quality Control and Repair Acceptance

Quality-control records remain authoritative in the quality-control domain.

Service history may display relevant outcomes subject to permissions.

### 21.9 ADR-016: Inventory and Parts Management

Parts installed or removed from a device remain traceable through repair execution and inventory records.

The customer and device domains must not independently maintain a competing inventory history.

### 21.10 ADR-017: Warranty and Repair Claims

Warranty records and claims reference the relevant repair work and covered subject.

A customer-device relationship may help establish context but does not automatically establish warranty eligibility or legal ownership.

Warranty decisions remain governed by ADR-017.

### 21.11 ADR-018: Payments, Invoicing, and Financial Transactions

Financial records reference the applicable customer and repair-order context.

Changing current customer information must not silently alter historical invoices, payments, refunds, or financial records.

Financial records remain authoritative in the financial domain.

## 22. Initial Implementation Scope

The initial implementation should include:

1. Organization-scoped customer records.
2. Individual and business customer types.
3. Multiple customer contact methods.
4. Organization-scoped device records.
5. Device category, manufacturer, and model references.
6. Device descriptive attributes.
7. Optional serial numbers and applicable identifiers.
8. Customer-device relationships.
9. Distinction between requester, owner, responsible party, and representative.
10. Repair-order associations with customers and devices.
11. Read-oriented customer and device service-history queries.
12. Basic duplicate detection.
13. Controlled customer and device record merging.
14. Record correction and deactivation.
15. Permissions and organization isolation.
16. Audit history for significant changes.
17. Tests for historical integrity and tenant boundaries.

The implementation should begin with the smallest useful set of customer and device attributes.

Additional fields should be introduced when supported by concrete operational requirements.

## 23. Deferred Capabilities

The following capabilities are outside the initial implementation scope:

- Global customer identity across organizations.
- Global device identity registry.
- Cross-organization service-history sharing.
- Customer-controlled data portability.
- Customer portal and mobile application.
- Manufacturer device database integrations.
- Automatic device identification.
- Automated legal ownership verification.
- AI-based duplicate detection.
- Advanced identity resolution.
- Customer relationship management campaigns.
- Marketing automation.
- Device telemetry and remote diagnostics.
- Automated synchronization with external customer databases.
- Complex data-retention automation.
- Advanced privacy request workflows beyond the initial supported operations.

These capabilities may be considered through future ADRs when concrete requirements justify them.

## 24. Testing Requirements

The implementation must include tests for:

### Customer Records

- Individual customer creation.
- Business customer creation.
- Contact information management.
- Multiple contact methods.
- Customer updates and historical transaction preservation.
- Organization isolation.

### Device Records

- Device creation with complete identifiers.
- Device creation without identifiers.
- Multiple devices referencing one model.
- Device identifier validation.
- Duplicate identifier detection.
- Sensitive identifier access restrictions.
- Organization isolation.

### Customer-Device Relationships

- Multiple relationships for one device.
- Relationship history.
- Relationship termination.
- Ownership declarations versus verified information.
- Requester and owner distinctions.
- Cross-organization relationship rejection.

### Repair-Order Integration

- Customer and device references.
- Historical context preservation.
- Changes to current customer information.
- Changes to current device information.
- Service-history retrieval.

### Duplicate Detection and Merging

- Potential duplicate identification.
- Authorized and unauthorized merge attempts.
- Cross-organization merge rejection.
- Historical reference preservation.
- Audit event creation.
- Controlled correction of an erroneous merge.

### Service History and Privacy

- History assembled from authoritative records.
- Restricted financial information not exposed to unauthorized users.
- Sensitive identifiers not exposed through unrestricted history queries.
- Organization isolation across history queries and exports.

Tests must verify security boundaries and historical integrity, not only successful CRUD operations.

## 25. Alternatives Considered

### 25.1 Store Customer and Device Information Directly on Repair Orders

Rejected as the primary model.

This would duplicate customer and device information across orders and make long-term service history difficult to maintain.

Repair orders should reference stable organization-scoped customer and device records while preserving the historical context relevant to each transaction.

### 25.2 Treat Every Device as Permanently Owned by One Customer

Rejected.

Devices may be transferred, shared, company-owned, or submitted by representatives.

A permanent single-owner relationship would not represent these situations accurately.

### 25.3 Use Globally Shared Customer and Device Records

Rejected for the initial architecture.

Global records introduce privacy, authorization, data ownership, and cross-organization consistency concerns.

Organization-scoped records provide a clearer initial security boundary.

### 25.4 Automatically Merge Matching Records

Rejected.

Matching contact details or device identifiers do not prove that two records represent the same person or physical device.

Merging requires review, authorization, and traceable history.

### 25.5 Maintain a Separate Editable Service-History Database

Rejected as the authoritative model.

Duplicating operational facts would create competing sources of truth and consistency problems.

A service-history view may use optimized read models in the future, but those must remain derived from authoritative records.

### 25.6 Require Every Device to Have a Unique Manufacturer Identifier

Rejected.

Some devices have missing, unreadable, unavailable, or inapplicable identifiers.

The intake process must support reliable registration using available descriptive information and an organization-assigned reference.

## 26. Consequences

### Positive Consequences

- Clear separation of customer identity and device identity.
- Support for changing ownership and representative-based submissions.
- Better long-term device service history.
- Reduced duplication of customer and device information.
- Stronger organization-level privacy boundaries.
- More reliable integration with repair, warranty, and financial records.
- Auditable duplicate resolution and record correction.
- A foundation for future customer-facing capabilities.

### Trade-offs

- More explicit relationships than a simple customer field on a repair order.
- Additional permission and validation requirements.
- More complex handling of duplicate records.
- Historical context must be deliberately preserved.
- Consolidated service history requires queries across multiple domain records.
- Some customer and device information may need controlled snapshots to preserve historical accuracy.

These trade-offs are accepted because customer and device identity are foundational concepts used throughout Siyana.

## 27. Final Decision Principle

A customer is not a device, and a device is not a repair order.

A customer-device relationship is an explicitly recorded association, not an assumption of permanent ownership.

The person requesting service, the person submitting a device, the owner, and the authorized representative may be different people or organizations.

Customer and device records must remain organization-scoped, privacy-aware, and historically traceable.

Service history must present information from authoritative operational records without creating a competing source of truth.

Siyana must preserve the identity and context of historical transactions even when current customer information, device relationships, or record status changes.
