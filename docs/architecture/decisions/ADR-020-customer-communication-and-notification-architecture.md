# ADR-020: Customer Communication and Notification Architecture

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decision owners:** Siyana project maintainers
- **Related ADRs:** ADR-006, ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013, ADR-014, ADR-015, ADR-017, ADR-018, ADR-019

## 1. Context

Siyana must support communication between repair businesses and their customers throughout the service lifecycle.

A repair business may need to communicate with a customer about:

- A newly registered repair order.
- Device intake and custody.
- Inspection findings and diagnostic results.
- Quotations and requests for authorization.
- Changes to the expected repair scope.
- Repair progress and delays.
- Quality-control results.
- Repair completion and collection.
- Warranty coverage and warranty claims.
- Payments, invoices, refunds, and outstanding balances.
- General questions, complaints, and other service-related matters.

Customers and employees may communicate through different channels, including:

- WhatsApp.
- SMS.
- Email.
- Telephone calls.
- In-person conversations.
- Future communication channels supported by integrations.

These interactions must be associated with the appropriate organization and, where relevant, the customer, device, repair order, task, quotation, invoice, warranty claim, or other business record.

Without a defined architecture, communication functionality could become scattered across business modules. Individual modules might independently implement message sending, provider-specific integrations, delivery tracking, and communication history.

This would create several risks:

- Inconsistent communication records.
- Tight coupling between business rules and external messaging providers.
- Duplicate or contradictory notifications.
- Inability to distinguish a message being sent from a customer actually receiving or responding to it.
- Accidental disclosure of customer or organization information.
- Unclear responsibility for failed messages.
- Treating a communication event as proof of customer authorization or another business decision.
- Difficulty replacing communication providers.
- Inconsistent audit history.

Siyana therefore needs a dedicated communication capability with clear boundaries between business events, communication records, notification requests, message delivery, and customer decisions.

## 2. Decision

Siyana will implement customer communication and notification functionality as a distinct application capability within the modular monolith.

The communication capability will:

1. Maintain organization-scoped communication records.
2. Associate communications with relevant customers and business records.
3. Support multiple communication channels through replaceable provider integrations.
4. Distinguish manually initiated communications from system-generated notifications.
5. Support organization-specific message templates.
6. Track message processing and provider-reported delivery information.
7. Respect customer communication preferences and applicable consent requirements.
8. Preserve communication history and relevant audit events.
9. Integrate with business modules through explicit application-level contracts and business events.
10. Keep communication transport separate from business authorization and other domain decisions.

The system will treat communication as a record of interaction and an operational capability, not as an alternative source of truth for business transactions.

## 3. Architectural Principles

### 3.1 Communication is a separate capability

Communication functionality will have explicit ownership within the application architecture.

Other modules may request communication through defined application interfaces, but they must not independently implement provider-specific messaging logic.

For example:

- The quotation capability determines whether a quotation exists and whether it has been approved.
- The repair execution capability determines the actual execution state.
- The warranty capability determines warranty coverage and claim outcomes.
- The financial capability determines payment and invoice states.
- The communication capability records and transports messages about those states.

Communication must not redefine or override the authoritative state owned by another capability.

### 3.2 Business events are distinct from notifications

A business event describes something that happened within Siyana.

A notification is a communication action that may be requested because of that event.

For example:

- A quotation revision is created.
- The application determines that a customer notification is appropriate.
- A notification request is created.
- A communication message is prepared.
- The selected provider attempts delivery.
- Provider-reported delivery information is recorded.

These are separate steps.

Not every business event requires a customer notification. Notification rules may depend on organization configuration, customer preferences, event type, and operational policy.

### 3.3 Communication does not establish authorization

Sending a quotation does not mean that the customer approved it.

Delivering an authorization request does not mean that the customer authorized the proposed work.

Receiving a message that appears to express approval does not automatically constitute a valid authorization record.

Customer authorization must continue to follow ADR-011.

If a future customer-facing communication channel supports authorization, it must invoke the appropriate authorization workflow and satisfy its identity, scope, evidence, and audit requirements.

A communication record may provide supporting evidence, but it is not itself the authoritative authorization decision.

### 3.4 Communication does not establish financial or operational outcomes

A message about a payment does not establish that payment occurred.

A notification that a repair is complete does not independently establish repair completion.

A message that a device is ready for collection does not establish customer handover.

The authoritative records and state transitions remain owned by their respective capabilities.

### 3.5 Provider independence

The application must not depend on a specific messaging provider.

Provider integrations will be implemented behind replaceable infrastructure adapters.

Business modules must not contain provider-specific API calls, credentials, payload formats, or delivery logic.

The initial implementation may support a limited number of channels and providers, but the architecture must permit additional providers without redesigning the business domain.

## 4. Communication Records

### 4.1 Communication record

Siyana will maintain a record for each relevant customer communication.

A communication record may contain:

- Organization.
- Communication direction.
- Channel.
- Communication purpose or category.
- Initiating employee or system actor, when applicable.
- Relevant customer.
- Relevant contact method.
- Related business records.
- Message content or an appropriately protected reference to it.
- Creation timestamp.
- Current processing state, where applicable.
- Provider reference, where available.
- Relevant delivery information.
- Links to associated notification requests.
- Relevant audit information.

The exact data model will be established during implementation.

### 4.2 Communication direction

The system must distinguish:

- Outbound communication initiated by Siyana or an employee.
- Inbound communication received from a customer or external party.
- Internal communication between employees, if introduced as a separate supported use case.

An inbound message must not automatically be treated as a verified statement from a particular customer.

The system must preserve the available sender information and its verification status.

### 4.3 Communication categories

Communication records should support meaningful categories, including:

- Service update.
- Quotation.
- Authorization request.
- Diagnostic update.
- Repair progress.
- Completion notification.
- Collection or handover coordination.
- Payment or invoice communication.
- Warranty communication.
- Customer inquiry.
- Complaint.
- Other operational communication.

Categories should be extensible without requiring every new category to become a separate business module.

### 4.4 Related business records

A communication may relate to one or more business records where appropriate.

Examples include:

- Customer.
- Device.
- Repair order.
- Repair task.
- Quotation revision.
- Invoice.
- Payment.
- Warranty commitment.
- Warranty claim.
- Custody or handover event.

Relationships must be explicit.

The system must not infer that a communication applies to every task or transaction associated with a customer or device.

Where a message concerns a specific quotation revision or repair task, that relationship should be preserved.

### 4.5 Historical integrity

Communication history must preserve what was actually recorded at the time.

Changes to customer contact information, templates, or business records must not silently rewrite historical communication records.

If a communication record requires correction, the correction must be authorized and traceable.

The system must distinguish:

- Original communication content.
- Subsequent annotations.
- Administrative corrections.
- Delivery-status updates.
- Follow-up communications.

The implementation should avoid destructive editing of historical communication content.

### 4.6 Employee-initiated communications

Employees may record communications that occur outside integrated channels.

Examples include:

- A telephone conversation.
- An in-person discussion.
- A message sent manually through an external application.
- A customer visit to the repair branch.

Such records should identify:

- The employee recording the interaction.
- The approximate or actual interaction time, where known.
- The communication channel.
- The relevant customer and business records.
- A concise summary or appropriate evidence.
- Whether the information is verified, reported, or otherwise uncertain.

The system must distinguish an employee's record of a conversation from a message that Siyana itself sent through an integrated provider.

## 5. Communication Channels

### 5.1 Channel abstraction

The application will define a provider-independent communication interface.

A channel adapter is responsible for translating application requests into provider-specific operations and translating provider responses into application-level results.

The communication domain must not depend on a specific provider's terminology or data structures.

### 5.2 Initial channel considerations

The architecture should accommodate:

**WhatsApp**
- Outbound service notifications.
- Customer replies where supported.
- Provider-specific message templates and policy requirements.
- Delivery and failure information where exposed by the provider.

**SMS**
- Short operational notifications.
- Delivery information where supported.
- Country and destination constraints.

**Email**
- Longer service communications.
- Quotations, invoices, and other appropriate documents or links.
- Delivery failures and provider-reported status.

**Telephone**
- Manually recorded calls initially.
- Future telephony integration if justified.

**In-person**
- Manually recorded conversations and customer interactions.

The initial implementation does not need to integrate every channel.

### 5.3 Provider adapters

Each integrated provider must be accessed through an infrastructure adapter.

The adapter is responsible for:

- Authentication with the provider.
- Provider-specific request formatting.
- Sending messages.
- Interpreting provider responses.
- Handling provider errors.
- Processing delivery callbacks or webhooks where supported.
- Mapping provider status values to Siyana's internal communication states.
- Protecting provider credentials.

Provider-specific identifiers may be stored as external references, but must not become the primary identity of Siyana communication records.

### 5.4 Provider replacement

Replacing a provider should not require changes to:

- Repair order rules.
- Quotation authorization rules.
- Warranty decisions.
- Financial calculations.
- Customer-device relationships.
- Other business-domain logic.

Provider-specific capabilities may differ.

The application must expose these differences explicitly rather than pretending that all providers offer identical functionality.

### 5.5 Channel availability

A channel may be unavailable because:

- The organization has not configured a provider.
- The provider is temporarily unavailable.
- The customer has no suitable contact method.
- The customer has opted out where applicable.
- The provider does not support the requested message type.
- The destination is invalid or unsupported.
- Provider policy or account restrictions prevent delivery.

The application must represent these conditions rather than silently treating the communication as successful.

## 6. Notification Architecture

### 6.1 Notification request

A notification request represents an application request to communicate a particular piece of information to a recipient.

It should contain sufficient information to determine:

- Organization.
- Intended recipient.
- Communication purpose.
- Relevant business event or record.
- Requested channel or channel-selection policy.
- Applicable template.
- Relevant business context.
- Requesting actor or system process.
- Creation time.
- Processing state.

A notification request is not the same as a communication message or provider delivery attempt.

### 6.2 Notification lifecycle

The initial architecture should support a lifecycle conceptually similar to:

1. Requested.
2. Validated.
3. Prepared.
4. Queued.
5. Processing.
6. Submitted to provider.
7. Delivered, where confirmed.
8. Failed, rejected, or cancelled.

Not every provider exposes every stage.

The implementation must preserve the distinction between internal processing states and provider-reported delivery states.

A provider accepting a request does not necessarily mean that the recipient received or read the message.

### 6.3 Notification triggers

Notifications may be requested in response to relevant business events.

Potential triggers include:

- Repair order registration.
- Device intake confirmation.
- Completion of inspection.
- Creation of a quotation revision.
- Request for customer authorization.
- Recording of customer authorization through a supported workflow.
- Repair progress changes.
- Quality-control outcome.
- Repair completion.
- Collection readiness.
- Handover coordination.
- Invoice creation.
- Payment receipt.
- Warranty claim updates.

The owning business capability remains responsible for determining whether the underlying event occurred.

Notification rules must not independently recreate business-state logic.

### 6.4 Notification policy

Organizations may configure which events generate notifications.

Configuration may include:

- Enabled notification categories.
- Preferred channels.
- Applicable templates.
- Language.
- Operational restrictions.
- Escalation or retry policies.
- Quiet hours, if supported.

The application must provide safe defaults.

Configuration must not allow an organization to bypass authorization, privacy, or other business rules.

### 6.5 Duplicate prevention

The architecture must account for duplicate notification requests.

For example, retrying a business transaction or processing the same event more than once must not automatically produce multiple identical customer notifications.

Where appropriate, notification requests should carry an idempotency key or another stable reference to the originating event and notification purpose.

Duplicate prevention must be scoped to the relevant organization and event.

The system must distinguish:

- A duplicate request.
- An intentional follow-up.
- A resend after failure.
- A new notification caused by a new business event.

### 6.6 Transactional consistency

When a critical business transaction creates an event that should lead to notification processing, the application must avoid losing the notification request between the business transaction and asynchronous processing.

The implementation should use a transactional event or outbox approach where justified.

The business record and the durable notification request or event must be committed consistently.

External provider calls must not be performed inside long-running database transactions.

Provider failures must not roll back an already committed business transaction.

Notification delivery is a best-effort external side effect. A valid business transaction must not depend on successful notification delivery. The application must preserve the notification request for processing and expose failures for appropriate operational handling.

### 6.7 Retry behavior

Retry policies must account for:

- Temporary provider failures.
- Network timeouts.
- Rate limits.
- Permanent rejection.
- Invalid destinations.
- Expired or unsupported templates.
- Duplicate submission risks.

Retries must be bounded and observable.

The system must avoid uncontrolled retry loops.

Where provider submission may have succeeded but the response was lost, the application must consider the risk of duplicate delivery before retrying.

## 7. Message Templates

### 7.1 Template purpose

Templates provide consistent communication while allowing organizations to adapt wording to their operational needs.

Templates may be used for:

- Repair order confirmations.
- Quotation notifications.
- Authorization requests.
- Repair progress updates.
- Completion notifications.
- Collection instructions.
- Invoice notifications.
- Payment confirmations.
- Warranty updates.

### 7.2 Organization ownership

Organization-specific templates must be scoped to their organization.

An organization must not access or modify another organization's templates.

Siyana may provide platform-maintained default templates.

Organizations may customize their own templates without changing the platform defaults.

### 7.3 Template versions

Template changes must not silently alter the meaning of previously prepared or sent communications.

The system should preserve the template version or rendered content used for each communication.

Where a provider requires externally managed templates, the application must preserve the relationship between the local template definition and the provider's template reference.

### 7.4 Variable substitution

Templates may include controlled variables derived from authorized business records.

Examples include:

- Customer display name.
- Repair order reference.
- Device description.
- Branch contact information.
- Quotation reference.
- Amount due.
- Collection instructions.

Variable substitution must:

- Use explicitly permitted data.
- Avoid exposing unrelated customer or device information.
- Handle missing values safely.
- Escape or encode content appropriately for the destination channel.
- Avoid arbitrary execution or evaluation of template expressions.

Templates must not be allowed to execute application code or unrestricted queries.

### 7.5 Language and localization

Templates should support multiple languages.

The initial implementation should permit organization-level language configuration and appropriate language selection.

Language selection must be explicit and predictable.

The system must not assume that a customer's name, telephone country code, or physical location determines their preferred language.

### 7.6 Template validation

Before activation, templates should be validated for:

- Supported variables.
- Required content.
- Channel constraints.
- Provider-specific requirements.
- Organization ownership.
- Appropriate access permissions.

A template that cannot be rendered safely must not be sent.

## 8. Customer Contact Methods and Preferences

### 8.1 Contact methods

Customer records, as defined by ADR-019, may have multiple contact methods.

Examples include:

- Telephone numbers.
- Email addresses.
- Other supported communication identifiers.

Each contact method should have a type and relevant metadata.

The application should support a distinction between:

- A contact method recorded by an employee.
- A contact method verified through an appropriate process.
- A contact method supplied by an external system.
- A contact method that is invalid or no longer usable.

The system must not assume that a contact method belongs to the customer merely because it is associated with a customer record.

### 8.2 Preferred channels

A customer may express a preference for a particular channel.

The system should distinguish:

- Preferred channel.
- Available channel.
- Permitted channel.
- Verified destination.
- Channel selected for a particular communication.

A preference does not override legal requirements, provider restrictions, or organization policy.

### 8.3 Consent and communication restrictions

The architecture must support recording relevant consent and communication restrictions where required.

Such records should identify:

- The applicable organization.
- The relevant customer or contact method.
- The communication purpose or category.
- The recorded preference or consent state.
- The source of the information.
- The time recorded.
- The employee or process responsible, where applicable.
- Any withdrawal or subsequent change.

The exact legal basis and consent requirements depend on the communication purpose, channel, jurisdiction, and applicable law.

The implementation must not assume that permission for operational service updates automatically authorizes marketing communications.

Marketing communications are outside the initial scope of this ADR.

### 8.4 Contact changes

Changes to customer contact information must not rewrite historical communication destinations.

A communication record must preserve the destination actually used at the time, subject to appropriate privacy and retention controls.

## 9. Inbound Communications

### 9.1 Inbound message processing

Where a provider supports inbound messages, Siyana may receive and record them through a provider adapter.

Inbound processing should preserve:

- Organization and provider context.
- External message reference.
- Sender identifier.
- Receiving destination.
- Received timestamp.
- Available message content or protected reference.
- Provider verification information.
- Processing status.

### 9.2 Sender identification

A sender identifier must not automatically establish the identity or authority of a customer.

A telephone number or email address may be shared, reassigned, compromised, or used by a representative.

The system should distinguish:

- Identified sender.
- Verified contact method.
- Associated customer record.
- Confirmed authority for a particular business action.

These are separate concepts.

### 9.3 Association with customer records

Inbound messages may be associated with an existing customer when the association is sufficiently reliable.

Ambiguous matches must be presented for review.

The system must not automatically merge customer records or establish legal ownership based solely on an inbound sender identifier.

This follows the identity principles established in ADR-019.

### 9.4 Inbound messages and business workflows

An inbound message may initiate an employee review or a supported application workflow.

However, inbound messages must not automatically:

- Approve a quotation.
- Authorize additional repair work.
- Confirm payment.
- Change device custody.
- Accept a warranty claim.
- Complete a repair task.
- Confirm customer handover.

Any such action must pass through its authoritative business workflow.

### 9.5 Webhook security

Inbound provider callbacks and webhooks must be treated as untrusted external input until validated.

The infrastructure adapter must apply appropriate provider-specific verification, including signature verification where supported.

Processing must account for:

- Repeated callbacks.
- Out-of-order callbacks.
- Invalid payloads.
- Unexpected provider references.
- Malformed content.
- Unauthorized requests.

A webhook must not be trusted solely because it contains a plausible provider identifier.

## 10. Delivery Tracking and Communication States

### 10.1 Internal processing state

Siyana should maintain an internal processing state for each outbound communication.

The state model may include:

- Draft.
- Prepared.
- Queued.
- Processing.
- Submitted.
- Failed.
- Cancelled.

The final implementation may refine these states.

### 10.2 Provider delivery information

Provider-reported delivery information must be stored separately from internal processing state.

Where supported, provider statuses may indicate:

- Accepted by provider.
- Sent.
- Delivered.
- Read.
- Rejected.
- Failed.

Not all channels or providers expose the same information.

The application must not fabricate a delivery or read confirmation when the provider does not supply it.

### 10.3 Status history

Where provider callbacks or status changes occur, the system should preserve a traceable status history.

A later status update must not erase the earlier submission result.

The system should record:

- Status received.
- Source provider.
- Provider reference.
- Timestamp.
- Relevant response information.
- Processing outcome.

### 10.4 Delivery is not customer acknowledgement

The following concepts must remain distinct:

- Message prepared.
- Message submitted.
- Message accepted by provider.
- Message delivered.
- Message read, if reported.
- Customer acknowledged the content.
- Customer made a valid business decision.

A read receipt does not prove understanding or authorization.

### 10.5 Failure visibility

Failed communications must be visible to appropriately authorized employees.

The system should provide enough information to support investigation and correction without exposing unnecessary provider credentials or sensitive payloads.

A failed notification must not silently change the underlying repair, financial, or warranty state.

## 11. Security, Privacy, and Organization Isolation

### 11.1 Organization isolation

Communication records, templates, notification requests, provider configurations, and contact preferences must be organization-scoped.

Every operation must validate the active organization context.

A user must not be able to access another organization's:

- Customer communications.
- Message content.
- Contact methods.
- Provider credentials.
- Templates.
- Delivery information.
- Notification configuration.

This applies to:

- Web requests.
- API endpoints.
- Background jobs.
- Provider callbacks.
- Search.
- Reports.
- Exports.
- Administrative operations.

The isolation principles in ADR-006 remain authoritative.

### 11.2 Authorization

Permissions should distinguish relevant communication actions, including:

- Viewing communication history.
- Creating manual communication records.
- Initiating outbound communications.
- Managing templates.
- Managing provider configuration.
- Reviewing delivery failures.
- Processing inbound communications.
- Accessing restricted communication content.

The exact permission model will be established during implementation.

Access must follow least privilege.

A user who can view a repair order must not automatically receive unrestricted access to every communication record associated with its customer.

### 11.3 Sensitive information

Communication content may contain personal, financial, or device-related information.

The application should minimize the information included in outbound messages.

Messages should avoid including:

- Unnecessary personal identifiers.
- Device contents.
- Passwords or screen-lock credentials.
- Authentication secrets.
- Full payment credentials.
- Unrelated repair history.
- Internal employee notes.
- Information belonging to another organization.

Sensitive attachments and documents require their own access controls.

### 11.4 Provider credentials

Provider credentials must be stored and accessed through appropriate secret-management mechanisms.

They must not be exposed through:

- Customer-facing pages.
- API responses.
- Ordinary communication records.
- Application logs.
- Audit event payloads.
- Error messages.

Credentials must not be committed to the source repository.

### 11.5 Message content and logs

The application should avoid logging complete message bodies by default.

Operational logs should use identifiers and limited diagnostic metadata where possible.

Where message content must be retained, access and retention must be controlled.

### 11.6 Attachments

The architecture may later support communication attachments.

Attachments must follow the existing file-security and organization-isolation principles.

They must not become publicly accessible merely because a communication references them.

The initial implementation should avoid introducing unrestricted file attachments unless there is a concrete business requirement.

## 12. Auditability

The communication capability must integrate with the audit architecture in ADR-009.

Relevant events may include:

- Communication record created.
- Outbound message requested.
- Message submitted to provider.
- Provider delivery update received.
- Message failed.
- Message cancelled.
- Inbound message received.
- Communication record corrected.
- Template created or modified.
- Provider configuration changed.
- Customer communication preference changed.
- Consent recorded or withdrawn.
- Restricted communication content accessed, where required by policy.

Audit events should identify the actor or system process, organization, relevant entity, timestamp, and appropriate context.

Audit records must not contain provider credentials, authentication secrets, or unnecessary message content.

The audit trail must remain distinct from the communication record itself.

## 13. Integration with Existing Capabilities

The communication capability must integrate through explicit application-level contracts.

### 13.1 Customer and device identity — ADR-019

Communication records reference organization-scoped customer and device records.

The communication capability must respect explicit customer-device relationships and must not infer legal ownership or authority.

### 13.2 Repair orders and tasks — ADR-010

Repair order and task events may trigger relevant notifications.

Communication records may reference the order or individual task.

Partial task completion must not be represented as completion of the entire repair order.

### 13.3 Quotations and authorization — ADR-011

Quotation notifications may communicate a specific quotation revision.

A communication must preserve the relevant revision reference.

Sending or delivering an authorization request does not establish customer approval.

Authorization must be recorded through the authoritative authorization workflow.

### 13.4 Custody and handover — ADR-012

Notifications may communicate intake, transfer, collection, or handover information.

A notification does not itself establish custody transfer or customer handover.

The custody record remains authoritative.

### 13.5 Inspection and diagnostics — ADR-013

Diagnostic updates may be communicated to customers where appropriate.

The communication must not change diagnostic findings or imply certainty that the underlying inspection record does not support.

### 13.6 Repair execution — ADR-014

Repair progress notifications may be triggered by relevant execution events.

A notification must not replace execution records or establish that work was performed.

### 13.7 Quality control — ADR-015

QC outcomes may trigger customer notifications.

The communication must preserve the actual QC outcome and must not convert a rejected, blocked, or pending result into an accepted result.

### 13.8 Warranty — ADR-017

Warranty commitment and claim events may trigger relevant notifications.

A communication does not determine coverage, approve a claim, or establish a warranty outcome.

### 13.9 Financial transactions — ADR-018

Invoice, payment, refund, and balance information may be communicated.

The communication capability must use authoritative financial records.

It must not independently calculate or modify balances, record payments, or issue financial adjustments.

### 13.10 Audit trail — ADR-009

Communication actions and significant configuration changes must generate appropriate audit events.

The communication history and audit trail serve different purposes and must remain distinct.

## 14. Application and Infrastructure Boundaries

The implementation should follow the layered architecture established in ADR-008.

### 14.1 Presentation layer

The presentation layer may provide:

- Customer communication history.
- Manual interaction recording.
- Notification previews.
- Template management.
- Delivery-status visibility.
- Communication preferences.
- Failed-message review.

Presentation components must not directly call external providers.

### 14.2 Application layer

The application layer should coordinate:

- Creating communication records.
- Validating notification requests.
- Resolving recipients.
- Selecting templates.
- Applying communication policies.
- Scheduling delivery.
- Processing provider results.
- Recording inbound communications.
- Applying authorization checks.
- Creating audit events.

### 14.3 Domain layer

The domain layer should express communication concepts and rules without depending on external provider SDKs or HTTP APIs.

It should not contain provider-specific payloads, credentials, or transport implementations.

### 14.4 Infrastructure layer

The infrastructure layer should implement:

- Provider adapters.
- HTTP clients.
- Provider authentication.
- Message submission.
- Webhook verification.
- Provider status mapping.
- Background delivery mechanisms.
- External reference handling.

Infrastructure components must not independently make business decisions owned by other modules.

## 15. Background Processing and Reliability

### 15.1 Asynchronous delivery

External communication should generally be performed asynchronously.

A user action that creates a repair order or records a payment should not need to wait for an external messaging provider to respond.

The application should persist the business transaction and notification request before attempting external delivery.

### 15.2 Processing failures

A provider outage must not prevent the application from recording valid business transactions.

Failed notifications should remain available for investigation and appropriate retry.

### 15.3 Idempotency

Notification processing must be designed to tolerate repeated execution.

The system should use stable internal identifiers and provider references where available.

Repeated processing must not accidentally create duplicate communication records or duplicate business transactions.

### 15.4 Operational visibility

The application should provide operational visibility into:

- Pending notifications.
- Processing notifications.
- Failed notifications.
- Provider availability problems.
- Retry activity.
- Unprocessed inbound messages.

The initial implementation should favor simple, observable background processing over introducing a complex distributed messaging platform.

## 16. API Considerations

Communication functionality may be exposed through the API architecture established in ADR-005.

API endpoints should:

- Enforce organization isolation.
- Apply explicit permissions.
- Validate related business-record references.
- Avoid exposing provider credentials.
- Distinguish notification requests from communication records.
- Provide clear processing results.
- Support idempotency where appropriate.
- Avoid exposing unrestricted message content.

Provider webhooks should use dedicated endpoints with provider-specific authentication and validation.

External provider payloads must be translated into internal application representations before reaching domain logic.

## 17. Initial Implementation Scope

The initial implementation should focus on a small, reliable communication foundation.

It should include:

1. Organization-scoped communication records.
2. Communication direction and category.
3. Links to customers and relevant business records.
4. Manually recorded telephone and in-person interactions.
5. A provider-independent outbound communication interface.
6. A basic notification request and processing lifecycle.
7. Organization-owned message templates.
8. Basic customer contact-method and preference handling.
9. Delivery and failure status recording.
10. Appropriate permissions and audit events.
11. Organization-isolation tests.
12. Tests for the distinction between communication and business authorization.

Actual channel integrations should be introduced incrementally.

The first integrated provider should be selected based on real operational requirements, provider availability, legal and policy requirements, and implementation complexity.

The architecture must not require WhatsApp, SMS, or email integration to be completed before the core communication records and workflows can be used.

## 18. Explicitly Deferred

The following capabilities are outside the initial scope:

- Marketing campaigns.
- Bulk promotional messaging.
- Customer segmentation for marketing.
- Automated marketing journeys.
- Chatbots.
- AI-generated customer responses.
- AI-based customer sentiment analysis.
- Automated negotiation or quotation approval.
- Voice assistants.
- Full call-center functionality.
- Multi-provider intelligent routing.
- Complex escalation engines.
- Customer-facing live chat.
- Customer portal functionality.
- Advanced analytics on communication behavior.
- Cross-organization communication.
- A universal messaging inbox across unrelated platforms.
- Automatic identity verification based solely on telephone numbers or email addresses.

These may be considered through future ADRs if justified.

## 19. Consequences

### 19.1 Positive consequences

- Communication history becomes consistent and traceable.
- Business rules remain independent of messaging providers.
- Providers can be replaced or expanded without redesigning core business modules.
- Customer communication can be associated with relevant repair and financial records.
- Failed notifications become visible and manageable.
- Customer preferences and consent can be handled explicitly.
- Duplicate notification risks can be reduced.
- Organization isolation applies consistently to communication data.
- Business events remain authoritative.
- Future integrations can reuse a stable communication interface.

### 19.2 Costs and trade-offs

- The communication capability introduces additional domain concepts and application workflows.
- Provider integrations require ongoing maintenance.
- Delivery status is limited by what external providers expose.
- Asynchronous processing introduces operational complexity.
- Message retention and privacy require careful design.
- Organization-specific templates require validation and version management.
- Inbound message processing introduces identity and security challenges.
- Provider-specific capabilities cannot always be normalized without losing information.

These costs are justified by the importance of reliable customer communication and the need to keep external services separate from Siyana's business rules.

## 20. Future Review

This ADR should be revisited when:

- The first real communication provider is selected.
- The initial notification lifecycle is implemented.
- Inbound communication becomes a production requirement.
- Customer-facing authorization through a communication channel is considered.
- Legal or provider requirements materially affect consent or retention.
- Multiple providers or advanced routing become necessary.
- A customer portal or live-chat capability is introduced.

Provider-specific implementation details may require supplementary ADRs without changing the core principles established here.

## 21. Final Decision Principle

Siyana will treat customer communication as a first-class, organization-scoped application capability with provider-independent business interfaces, traceable communication records, controlled notification processing, and explicit security and privacy boundaries.

Business events may trigger communications, but communications must never become substitutes for authoritative business records or decisions.

A message being prepared, sent, delivered, or read does not by itself establish customer authorization, payment, repair execution, quality acceptance, warranty approval, custody transfer, or handover.

The owning business capability remains the authoritative source of truth for each business decision and transaction.
