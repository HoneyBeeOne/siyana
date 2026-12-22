# ADR-018: Payments, Invoicing, and Financial Transactions Architecture

- **Status:** Accepted
- **Date:** 2026-12-22
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana must maintain reliable financial records throughout the repair lifecycle.

A repair business needs to record what it charges customers, what customers pay, how received payments are applied, what amounts remain outstanding, and what money is subsequently refunded or adjusted.

These activities are related to repair orders, quotations, repair tasks, inventory consumption, and warranty claims. However, financial transactions must remain distinct from those operational capabilities.

The platform must support common repair-business scenarios, including:

- A customer paying a deposit before repair work begins.
- A customer making multiple partial payments.
- A customer paying for several charges in one transaction.
- A repair order containing multiple tasks with different financial outcomes.
- A customer receiving a partial or full refund.
- A warranty claim resulting in covered corrective work.
- A customer receiving goodwill assistance.
- An authorized correction to an issued financial document.
- A customer having an outstanding balance or an available credit.

The architecture must preserve financial history and provide a reliable basis for reporting and future integrations.

Siyana should initially provide practical financial transaction management rather than attempting to become a complete accounting or enterprise resource planning system.

## 2. Decision

Siyana will implement payments, invoicing, and financial transaction management as a distinct domain capability within the modular monolith.

The capability will maintain explicit records for:

1. Customer charges and invoices.
2. Payments received.
3. Payment allocations.
4. Refunds and payment reversals.
5. Credit notes and financial adjustments.
6. Customer outstanding balances and available credits.
7. Receipts and financial transaction references.

Financial records will be linked to relevant business entities while retaining their own lifecycle, permissions, audit history, and integrity rules.

The system will not treat quotations, invoices, payments, payment allocations, and refunds as interchangeable concepts.

## 3. Core Financial Concepts

### 3.1 Quotation

A quotation is a proposal of prices and scope for work.

Quotation creation, revision, approval, and customer authorization remain governed by ADR-011.

An approved quotation does not automatically constitute an issued invoice or a received payment.

Financial documents may reference the applicable approved quotation revision.

### 3.2 Charge

A charge represents an amount that the organization intends to collect from a customer for an identifiable product, service, fee, or other authorized item.

A charge must have a clear business basis and must not imply that the associated work was authorized or performed.

Charges may originate from:

- Authorized repair work.
- Approved replacement parts.
- Accessories or products sold by the organization.
- Other explicitly supported business services.
- Authorized fees or adjustments.

Charges associated with repair work must be consistent with the relevant quotation and customer authorization.

### 3.3 Invoice

An invoice is a financial document recording amounts charged to a customer.

An invoice may contain multiple lines, each identifying the relevant item or service, quantity, unit price, applicable adjustments, and amount.

An invoice must preserve the financial information that was valid when it was issued.

An issued invoice must not be silently rewritten when prices, policies, or related business records subsequently change.

### 3.4 Payment

A payment represents money received, or an attempted receipt of money, from a customer.

A payment record must identify:

- The organization receiving the payment.
- The customer or responsible account.
- The amount and currency.
- The payment method.
- The relevant date and time.
- The employee or authorized process recording it.
- Its confirmation status.
- An external reference when applicable.
- Relevant supporting information that does not expose sensitive credentials.

A payment is not an invoice and does not automatically settle a particular invoice.

### 3.5 Payment Allocation

A payment allocation connects a confirmed payment to one or more outstanding financial obligations.

Allocations establish how received money is applied.

A payment may be allocated across multiple invoices, and an invoice may receive allocations from multiple payments.

The system must preserve allocation history and prevent allocations from exceeding the available unapplied payment amount or the eligible outstanding amount.

### 3.6 Refund

A refund represents money returned to a customer.

A refund must reference the original payment or payments from which the money is being returned.

A refund may be partial or complete.

A refund is a separate financial transaction and must not erase or rewrite the original payment.

### 3.7 Credit Note

A credit note reduces or corrects an amount previously charged to a customer.

It must reference the relevant issued invoice and identify the reason and affected amounts.

A credit note is distinct from a refund. Issuing a credit note does not by itself mean that money has been returned.

### 3.8 Financial Adjustment

A financial adjustment is an explicitly authorized correction to a financial position.

Adjustments must identify their reason, amount, direction, responsible employee, authorization where required, and relevant source records.

They must not be used to conceal missing payments, bypass refund procedures, or rewrite historical transactions.

## 4. Financial Domain Boundaries

The financial capability owns:

- Customer charges and invoice records.
- Payment records and confirmation states.
- Payment allocation records.
- Refund records.
- Credit notes and financial adjustments.
- Financial balance calculations.
- Financial receipts and transaction references.
- Financial reporting and audit integration.

Other capabilities remain responsible for their own business rules.

In particular:

- Quotations and customer authorization remain governed by ADR-011.
- Repair order and task lifecycle remain governed by ADR-010.
- Repair execution remains governed by ADR-014.
- Inventory and parts movements remain governed by ADR-016.
- Warranty and repair claims remain governed by ADR-017.
- Significant financial events integrate with ADR-009.

Financial operations must use explicit application-level interfaces when interacting with other capabilities.

The financial domain must not directly control repair execution, inventory movements, customer authorization, or device custody.

## 5. Invoice Architecture

### 5.1 Invoice Creation

Invoices may be created from eligible charges associated with a customer, repair order, or other supported business transaction.

The system must preserve the source and business purpose of each invoice line.

An invoice may contain multiple lines, including different repair tasks where appropriate.

The system must not assume that every repair order requires exactly one invoice.

Multiple invoices may be associated with one repair order when the business workflow requires them.

### 5.2 Invoice Lifecycle

The initial invoice lifecycle will distinguish:

- **Draft:** The invoice is being prepared and may be edited.
- **Issued:** The invoice has been formally issued and its financial contents are preserved.
- **Voided:** An issued invoice has been invalidated through an explicitly authorized process, with its history retained.

The system must distinguish a voided invoice from an invoice that has been paid, partially paid, or credited.

An issued invoice must not be deleted.

Corrections to an issued invoice must use an appropriate credit note, replacement document, or other explicitly supported correction process.

### 5.3 Invoice Content Preservation

An issued invoice must preserve:

- Organization identity and relevant business details.
- Customer identity and applicable billing details.
- Invoice number and issue date.
- Currency.
- Invoice lines and descriptions.
- Quantities and unit prices.
- Discounts and other adjustments.
- Applicable tax information.
- Total amount.
- Relevant source references.
- Any required document revision or correction relationships.

Historical invoice contents must remain stable even if customer information, product descriptions, service prices, or organizational settings subsequently change.

### 5.4 Invoice Numbering

Invoice numbering must be organization-scoped and protected against accidental duplication.

Where statutory or jurisdiction-specific numbering requirements apply, the numbering implementation must be extensible to support them.

The system must not assume that one numbering strategy is valid for every country or organization.

### 5.5 Partial Invoicing

The system may support partial invoicing when the organization needs to charge for completed portions of a larger order or service.

Partial invoicing must preserve the relationship between invoice lines and their source charges.

The system must prevent accidental duplicate invoicing of the same eligible charge.

Any permitted repeated or split billing must be explicit and traceable.

## 6. Payment Architecture

### 6.1 Payment Methods

The initial architecture will support recording payments made through methods such as:

- Cash.
- Payment cards.
- Bank transfers.
- Mobile wallets.
- Other explicitly configured methods.

Payment methods must be represented in a way that allows additional methods to be introduced without redesigning the financial domain.

Recording a card payment must never require Siyana to store sensitive card credentials or security codes.

### 6.2 Payment Lifecycle

The system must distinguish payment attempts from confirmed receipts.

Initial payment states will include:

- **Pending:** The payment has been recorded but receipt is not yet confirmed.
- **Confirmed:** The organization has confirmed receipt of the funds.
- **Failed:** An attempted payment did not succeed.
- **Cancelled:** A pending payment attempt was cancelled.
- **Reversed:** A previously confirmed payment was subsequently reversed through a traceable process.

A payment must not be treated as available for allocation until it reaches the appropriate confirmed state.

The confirmation requirements may vary by payment method.

For example, cash may be confirmed when received by an authorized employee, while an external electronic payment may require confirmation from a provider or authorized reconciliation process.

The system must not assume that recording a bank transfer reference proves that funds have arrived.

### 6.3 Payment Records

A confirmed payment must preserve its original amount, currency, method, confirmation time, responsible actor, and relevant references.

Changing a payment method or correcting an erroneous payment record must follow an explicit correction or reversal procedure.

Confirmed payments must not be silently edited or deleted.

### 6.4 Deposits and Partial Payments

The system must support deposits and partial payments.

A customer may make a payment before an invoice is issued or before the full amount is known.

Such payments must be recorded as received funds and may remain unapplied until an eligible financial obligation exists.

The system must distinguish:

- Money received.
- Money allocated to invoices.
- Money remaining unapplied.
- Money returned to the customer.

A deposit must not automatically authorize repair work or replace the customer authorization process.

### 6.5 Multiple Payments

An invoice may be settled through multiple payments.

The system must preserve each payment independently and calculate the remaining amount using confirmed allocations and applicable financial adjustments.

### 6.6 External Payment References

Where a payment is processed by an external provider, the system may store provider identifiers and transaction references.

Sensitive credentials, authentication secrets, full card numbers, and security codes must not be stored in ordinary payment records.

Provider integrations must be replaceable and must not become the authoritative source for Siyana's internal financial history.

## 7. Payment Allocation Architecture

### 7.1 Allocation Rules

Payment allocations must explicitly identify:

- The source payment.
- The target invoice or eligible financial obligation.
- The allocated amount.
- The currency.
- The allocation time.
- The responsible actor or authorized process.
- Any relevant correction or reversal relationship.

Allocations must be organization-scoped and must not cross customer or organization boundaries.

### 7.2 Allocation Constraints

The system must enforce that:

- Only eligible confirmed payments can be allocated.
- An allocation cannot exceed the unapplied amount of its payment.
- An allocation cannot exceed the eligible outstanding amount of its target.
- Allocated amounts use compatible currencies.
- Reversed or invalidated payments cannot remain available for new allocations.
- Allocation changes preserve their history.

These constraints must be enforced on the server side and protected against concurrent operations.

### 7.3 Allocation Changes

An allocation must not be silently overwritten.

If an allocation was made incorrectly, the system must record an explicit reversal or correction and create a replacement allocation where appropriate.

The original allocation and its correction must remain traceable.

### 7.4 Unapplied Payments and Customer Credit

Confirmed payments that have not yet been allocated must remain identifiable.

The system may represent eligible unapplied funds as customer credit.

Customer credit must not be confused with an unpaid invoice balance.

The organization must be able to identify why funds remain unapplied and how they may be allocated or refunded.

Credit must remain associated with the correct customer and organization.

## 8. Refunds and Payment Reversals

### 8.1 Refund Recording

A refund must reference the original confirmed payment.

The refund record must identify:

- Original payment.
- Refund amount and currency.
- Refund method.
- Reason.
- Initiating employee.
- Authorizing employee where required.
- Refund status.
- Relevant external reference.
- Date and time.

The system must support partial refunds and multiple refunds against one original payment where the cumulative amount remains valid.

### 8.2 Refund Lifecycle

The initial refund lifecycle will distinguish:

- **Requested:** A refund has been requested.
- **Approved:** The refund has received the required authorization.
- **Pending:** The refund has been submitted or initiated but is not confirmed complete.
- **Completed:** The organization has confirmed that the money was returned.
- **Failed:** The refund attempt did not succeed.
- **Cancelled:** The refund request was cancelled before completion.

A refund request or approval must not automatically be treated as completed.

### 8.3 Refund Limits

The cumulative completed and pending refund amounts must be checked against the eligible refundable amount of the original payment.

The system must prevent accidental over-refunding.

Concurrency controls must protect this rule when multiple employees process refunds simultaneously.

### 8.4 Refunds and Allocations

When a refund concerns money previously allocated to an invoice, the financial records must preserve the relationship between:

- The original payment.
- Its allocation.
- The refund.
- Any resulting outstanding amount or customer credit.

The system must not silently leave an invoice appearing settled after a refund has reduced the funds available to settle it.

The appropriate financial consequences must be explicitly recorded.

### 8.5 Payment Reversals

A payment reversal represents the invalidation or withdrawal of a previously confirmed payment.

It is distinct from a voluntary customer refund.

A reversal must preserve the original payment and identify the reason and source of the reversal.

The system must determine and record the consequences for any existing allocations and outstanding amounts.

## 9. Credit Notes and Financial Adjustments

### 9.1 Credit Notes

Credit notes must reference the relevant issued invoice.

They may be used for cases such as:

- Returning or cancelling a charged service.
- Correcting an invoice amount.
- Applying an authorized discount after issuance.
- Reducing a charge following an approved business decision.

Credit notes must preserve their own issue date, number, amount, reason, and source relationships.

A credit note must not be confused with a refund.

### 9.2 Other Adjustments

The system may support explicitly authorized financial adjustments for exceptional cases.

Each adjustment must include:

- Amount and currency.
- Direction or financial effect.
- Reason.
- Related customer and business records.
- Requesting actor.
- Authorizing actor where required.
- Creation time.
- Supporting evidence or references where appropriate.

Adjustments must not be used as an unrestricted mechanism for changing balances.

### 9.3 Historical Preservation

Issued credit notes and confirmed adjustments must be preserved.

Corrections must be recorded through additional traceable transactions rather than destructive edits.

## 10. Customer Financial Position

### 10.1 Outstanding Balance

The outstanding amount for an invoice must be calculated from its issued amount, applicable credit notes and adjustments, and valid payment allocations.

The system must not rely on a manually editable balance as the authoritative source.

### 10.2 Customer Credit

Customer credit represents confirmed funds or valid credit amounts available to the customer but not currently applied to an outstanding obligation.

The system must distinguish available credit from money already refunded.

### 10.3 Financial Position Calculation

The system must provide a consistent view of:

- Issued invoice amounts.
- Credit notes.
- Confirmed payments.
- Payment allocations.
- Unapplied payments.
- Completed refunds.
- Reversals.
- Authorized financial adjustments.
- Outstanding balances.
- Available customer credit.

Financial calculations must use explicit rules and preserve the underlying transaction history.

### 10.4 Balance Snapshots

The system may maintain derived balance summaries for performance and reporting.

Such summaries must be rebuildable or verifiable from authoritative financial records.

They must not replace the underlying transactions as the source of truth.

## 11. Currency and Monetary Precision

Every financial document and transaction must identify its currency.

The initial implementation should support the organization's configured operating currency and be designed so that additional currencies can be supported later.

Monetary values must use exact decimal or equivalent fixed-precision representations.

Binary floating-point arithmetic must not be used for authoritative monetary calculations.

Rounding rules must be explicit and consistent.

The initial architecture will not automatically convert currencies or calculate foreign-exchange gains and losses.

A payment must only be allocated to a financial obligation with a compatible currency unless an explicitly designed currency-conversion capability is introduced later.

## 12. Discounts, Fees, and Taxes

Invoice lines and financial documents must distinguish:

- Base amounts.
- Discounts.
- Fees.
- Taxes.
- Final payable amounts.

The system must preserve the rules and values applied when a financial document is issued.

Tax behavior must be configurable and extensible because legal requirements differ across jurisdictions and may change over time.

The initial architecture will not attempt to implement a complete tax compliance or statutory filing engine.

Any required local electronic invoicing integration must be designed as a separate integration capability.

## 13. Integration with Repair Operations

### 13.1 Repair Orders and Tasks

Invoices and charges may reference repair orders and individual repair tasks.

The financial domain must support partial charges where different tasks have different prices or financial outcomes.

Financial status must not determine the operational status of a repair order or task.

A fully paid invoice does not prove that repair work was completed.

A completed repair does not prove that the customer has paid.

### 13.2 Customer Authorization

Charges for repair work must be consistent with the applicable customer-authorized scope under ADR-011.

A payment or deposit must not be interpreted as customer authorization for additional repair work.

Additional work requiring authorization must follow the existing authorization process.

### 13.3 Repair Execution

Repair execution remains governed by ADR-014.

The financial domain may reference completed work when generating eligible charges, but it must not control execution activities.

Payment status must remain independent from repair execution status.

### 13.4 Inventory

Inventory records and stock movements remain governed by ADR-016.

The cost of a component to the organization is not automatically the price charged to the customer.

Inventory consumption and customer billing must have explicit relationships without conflating their records.

### 13.5 Warranty and Claims

Warranty coverage and claim decisions remain governed by ADR-017.

Financial records must distinguish:

- Contractual warranty-covered work.
- Goodwill assistance.
- Customer-paid work.
- Other explicitly authorized arrangements.

Warranty-covered corrective work must not automatically create an ordinary customer charge.

Any uncovered or additional paid work must follow the appropriate customer authorization process.

The financial domain must preserve the reason a charge was or was not applied.

## 14. Receipts and Customer-Facing Documents

The system should generate payment receipts for confirmed payments.

A receipt must identify the organization, customer, payment reference, amount, currency, method, date, and relevant invoice allocation information where applicable.

A receipt is evidence of a payment, not a substitute for an invoice.

The system should support printable and shareable financial documents.

Generated documents must reflect the underlying authoritative financial records.

Reissuing a receipt must not create another payment transaction.

## 15. Permissions and Organization Isolation

Financial operations require explicit permissions.

The initial permission model must distinguish capabilities such as:

- Creating and editing draft invoices.
- Issuing invoices.
- Recording payments.
- Confirming payments.
- Allocating payments.
- Requesting refunds.
- Approving refunds.
- Completing or recording refunds.
- Issuing credit notes.
- Creating financial adjustments.
- Approving financial adjustments.
- Viewing financial reports.
- Exporting financial records.

The exact permission assignments may be configurable by organization.

Sensitive operations may require separation between the requesting and authorizing employees.

All financial operations must enforce organization isolation and applicable branch or organizational access restrictions.

Users must not access financial records merely because they can access a related repair order.

Server-side authorization is mandatory for web interfaces, APIs, background jobs, exports, and integrations.

## 16. Audit Trail and Financial History

Financial events are significant business events and must integrate with ADR-009.

The audit history must capture relevant events, including:

- Invoice creation and issuance.
- Invoice voiding and correction.
- Payment recording and confirmation.
- Payment failure and reversal.
- Payment allocation and reallocation.
- Refund request, approval, completion, and failure.
- Credit note issuance.
- Financial adjustments.
- Permission-sensitive financial actions.

Records must identify the actor or authorized process, organization, relevant business entities, timestamp, action, and appropriate contextual details.

The system must preserve historical financial records.

Credentials, authentication secrets, full card numbers, and unnecessary sensitive customer information must not be included in audit details.

Financial audit history must not be treated as a substitute for the authoritative financial transaction records.

## 17. Transactional Integrity and Concurrency

Financial operations must preserve consistency across related records.

Examples include:

- Confirming a payment and making it available for allocation.
- Creating an allocation and updating derived financial summaries.
- Issuing a credit note and recalculating the affected invoice balance.
- Completing a refund and recording its financial consequences.
- Reversing a payment and handling its existing allocations.

Operations that require multiple related changes must use appropriate database transactions.

The implementation must protect against:

- Duplicate payment confirmation.
- Duplicate external payment notifications.
- Duplicate invoice issuance.
- Over-allocation.
- Over-refunding.
- Concurrent balance changes.
- Repeated processing of the same external event.

Idempotency keys or equivalent safeguards must be used where external integrations or retryable operations could otherwise create duplicate financial transactions.

Financial constraints must be enforced on the server side and, where appropriate, supported by database constraints and locking.

## 18. Reporting

The initial financial reporting capability should provide useful operational visibility, including:

- Issued invoice totals.
- Confirmed payment totals.
- Outstanding customer balances.
- Unapplied payments and customer credits.
- Refund totals.
- Credit note totals.
- Payment methods used.
- Financial activity over configurable periods.
- Financial activity by branch where applicable.

Reports must distinguish issued amounts from received money.

The system must not present invoice totals as cash received or treat pending payments as confirmed revenue.

Reports must respect organization isolation and user permissions.

Advanced accounting statements, tax reporting, profitability analysis, and forecasting are outside the initial scope.

## 19. Initial Implementation Scope

The initial implementation should include:

1. Customer charges and invoice records.
2. Draft and issued invoice lifecycle.
3. Immutable issued invoice contents.
4. Invoice numbering with organization-level uniqueness.
5. Payment records and confirmation states.
6. Support for cash, card, bank transfer, and mobile wallet records.
7. Deposits and partial payments.
8. Explicit payment allocations.
9. Unapplied payments and customer credit.
10. Refund requests and completed refunds.
11. Payment reversals.
12. Credit notes and authorized financial adjustments.
13. Invoice outstanding-balance calculations.
14. Customer financial-position summaries.
15. Payment receipts.
16. Financial permissions and organization isolation.
17. Audit integration.
18. Basic financial reporting.
19. Automated tests for financial rules, integrity, and security.

Implementation should proceed incrementally, beginning with invoice and payment records, followed by allocations, refunds, adjustments, and reporting.

## 20. Deferred Capabilities

The following capabilities are explicitly deferred:

- Full double-entry accounting.
- General ledger and chart of accounts.
- Accounts payable and supplier accounting.
- Payroll and employee compensation.
- Bank reconciliation automation.
- Payment gateway integrations beyond the initial supported recording workflows.
- Automated recurring billing and subscriptions.
- Financing, lending, and interest calculations.
- Foreign-exchange conversion and accounting.
- Advanced tax calculation and filing.
- Statutory electronic invoicing integrations.
- Complex multi-currency accounting.
- Financial forecasting and advanced profitability analysis.
- Automated fraud detection.
- Advanced cash drawer and treasury management.
- Manufacturer or insurer reimbursement workflows.

These capabilities may be introduced through future ADRs or integrations when justified by actual business requirements.

## 21. Security and Sensitive Data

Financial records require appropriate access controls and protection.

The system must:

- Restrict financial access by organization and permission.
- Protect financial exports and generated documents.
- Avoid storing sensitive payment credentials.
- Validate external payment notifications.
- Record important financial actions.
- Prevent unauthorized modification or deletion of confirmed transactions.
- Apply appropriate data retention and backup practices.
- Avoid exposing financial information through unrelated operational interfaces.

External payment integrations must use secure, verifiable communication and must not be trusted solely because a client-side request reports success.

## 22. Alternatives Considered

### 22.1 Treating Payments as Invoice Status Changes

Rejected because payment receipt and invoice settlement are different events.

This approach would not adequately represent deposits, partial payments, multiple payments, refunds, or unapplied customer credit.

### 22.2 Storing Only a Customer Balance

Rejected because a mutable balance does not provide sufficient transaction history or explain how the balance was produced.

The authoritative financial position must be derived from traceable financial records.

### 22.3 Treating Refunds as Negative Payments

Rejected as the primary model because refunds have their own authorization, lifecycle, references, and relationship to original payments.

Refunds must remain independently identifiable.

### 22.4 Combining Financial Records with Repair Orders

Rejected because financial transactions have independent lifecycles and may span multiple orders, invoices, or services.

The financial capability should reference operational records without becoming embedded in repair-order lifecycle logic.

### 22.5 Building a Complete Accounting System Initially

Rejected because it would substantially increase implementation complexity and distract from Siyana's initial operational purpose.

The architecture should preserve the possibility of future accounting integration without requiring a general ledger in the first implementation.

## 23. Consequences

### Positive Consequences

- Clear separation between charges, invoices, payments, allocations, and refunds.
- Reliable representation of deposits and partial payments.
- Traceable financial corrections and reversals.
- Accurate distinction between outstanding balances and customer credit.
- Stronger financial auditability.
- Better integration with repair, inventory, and warranty capabilities.
- A foundation for future payment-provider and accounting integrations.
- Reduced risk of financial inconsistencies caused by mutable balance fields.

### Trade-offs

- More financial entities and relationships must be implemented.
- Allocation and refund logic requires careful transactional handling.
- Financial permissions require more granular configuration.
- Historical document preservation increases storage and implementation requirements.
- External payment confirmation and reconciliation may require additional integration work.

These trade-offs are justified by the need for reliable financial records.

## 24. Testing Requirements

Automated tests must cover at least:

### Invoice Tests

- Draft invoice creation and editing.
- Invoice issuance.
- Invoice-number uniqueness.
- Preservation of issued invoice contents.
- Invoice voiding and correction.
- Credit note relationships.
- Prevention of duplicate billing where applicable.

### Payment Tests

- Payment recording.
- Payment confirmation.
- Pending and failed payment behavior.
- Deposits and partial payments.
- Multiple payments against one invoice.
- Unapplied payments.
- External reference handling.
- Duplicate confirmation prevention.

### Allocation Tests

- Valid payment allocation.
- Multiple allocations from one payment.
- Multiple payments allocated to one invoice.
- Allocation limits.
- Allocation reversal and correction.
- Customer and organization isolation.
- Concurrent allocation attempts.

### Refund Tests

- Refund request and approval.
- Partial and full refunds.
- Refund completion and failure.
- Refund limits.
- Refund relationships to original payments.
- Allocation consequences.
- Concurrent refund attempts.

### Financial Integrity Tests

- Outstanding balance calculations.
- Customer credit calculations.
- Credit note effects.
- Authorized adjustments.
- Payment reversal effects.
- Currency compatibility.
- Monetary precision and rounding.
- Consistency of derived summaries.

### Security and Audit Tests

- Permission enforcement.
- Organization isolation.
- Unauthorized financial changes.
- Audit event creation.
- Sensitive payment data exclusion.
- API and background-process authorization.

## 25. Final Decision Principle

An invoice records an amount charged to a customer.

A payment records money received.

An allocation records how received money is applied to an outstanding obligation.

A refund records money returned.

A credit note or financial adjustment records an authorized change to a financial position.

These concepts must remain distinct, traceable, and consistent.

Customer balances must be derived from authoritative financial records rather than maintained as unexplained mutable values.

Financial activity must integrate with repair operations without becoming confused with customer authorization, repair execution, inventory movements, warranty assessment, or quality control.
