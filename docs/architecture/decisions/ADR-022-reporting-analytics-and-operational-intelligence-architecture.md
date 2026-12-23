# ADR-022: Reporting, Analytics, and Operational Intelligence Architecture

- **Status:** Accepted
- **Date:** 2026-12-23
- **Decision owners:** Siyana project maintainers
- **Related decisions:** ADR-001, ADR-003, ADR-006, ADR-008, ADR-009, ADR-010, ADR-012, ADR-014, ADR-015, ADR-016, ADR-017, ADR-018, ADR-019, ADR-020, ADR-021

## 1. Context

Siyana manages interconnected operational capabilities, including customer records, devices, repair orders, repair execution, quality control, inventory, warranties, financial transactions, customer communications, and customer support.

These capabilities generate information that organizations need to monitor operations, evaluate performance, identify recurring problems, and make management decisions.

Examples include:

- Understanding the current workload of a branch.
- Identifying repair tasks delayed by authorization, parts availability, execution, or quality control.
- Measuring repair turnaround time.
- Understanding rework and quality-control outcomes.
- Monitoring inventory levels and parts consumption.
- Reviewing invoices, collections, refunds, and outstanding balances.
- Understanding warranty claims and recurring device problems.
- Monitoring customer complaints and support-case resolution.
- Comparing operational performance across branches.
- Identifying trends that may require changes to operational policies.

The information required for these purposes is distributed across multiple authoritative capabilities.

Without a defined reporting architecture, individual modules may implement inconsistent calculations, duplicate business rules, expose information beyond user permissions, or treat reports as independent records of business activity.

Siyana therefore needs a consistent reporting and operational intelligence architecture that derives useful information from existing operational records while preserving their authority.

The initial design should remain compatible with the modular monolith and PostgreSQL architecture established by earlier decisions.

## 2. Problem Statement

How should Siyana provide operational reports, historical analysis, and management insight while ensuring that:

- Existing capabilities remain authoritative for their business records.
- Metrics have explicit and consistent definitions.
- Reports respect organization and branch boundaries.
- Sensitive information is disclosed only to authorized users.
- Historical results are not silently distorted by later changes.
- Reporting queries do not unnecessarily interfere with operational workloads.
- The architecture remains practical for the project's current development stage.

## 3. Decision

Siyana will implement reporting as a dedicated application capability within the existing modular monolith.

The reporting capability will:

1. Read from authoritative operational records.
2. Use dedicated reporting and query services.
3. Calculate metrics according to explicit definitions.
4. Enforce organization isolation and applicable permissions.
5. Distinguish current operational state from historical activity.
6. Provide reusable query and aggregation logic for web interfaces and APIs.
7. Support controlled exports of authorized information.
8. Preserve the distinction between source records and derived reporting results.

### 3.1 Initial Data Source

The initial implementation will generate reports directly from the primary PostgreSQL database.

Reporting queries should use the authoritative records maintained by existing application capabilities.

The initial architecture will not introduce:

- A separate analytics database.
- A dedicated data warehouse.
- A distributed analytical processing system.
- A separate reporting service or microservice.
- A mandatory event-streaming platform.

These technologies may be considered later if demonstrated requirements justify their operational and architectural costs.

### 3.2 Reporting Authority

Reports and calculated metrics are derived information.

They must not independently authorize, execute, or record business operations.

A report showing that a task is awaiting quality control does not replace the repair-task or quality-control record.

A report showing an outstanding balance does not replace the invoice, payment, allocation, or adjustment records.

A report showing low stock does not itself reserve, purchase, transfer, or adjust inventory.

Any resulting business action must be performed through the authoritative capability responsible for that action.

## 4. Core Concepts

### 4.1 Report

A report is a structured presentation of information derived from one or more authorized data sources.

A report may contain:

- Records.
- Aggregated values.
- Calculated metrics.
- Grouped comparisons.
- Trends.
- Exceptions requiring attention.

A report is not an independent authoritative business record.

### 4.2 Operational Report

An operational report presents information about current or recent business activity to support daily work and operational decisions.

Examples include:

- Open repair orders.
- Tasks currently in progress.
- Tasks awaiting authorization.
- Devices awaiting handover.
- Open support cases.
- Current stock quantities.
- Outstanding customer balances.

Operational reports generally emphasize current state, actionable exceptions, and timely information.

### 4.3 Historical Analysis

Historical analysis evaluates recorded business activity over a defined period.

Examples include:

- Repair turnaround trends.
- Monthly parts consumption.
- Historical revenue and collection trends.
- Warranty claim frequency.
- Complaint trends.
- Quality-control outcomes.

Historical analysis must use the available historical records and must clearly identify limitations in historical reconstruction.

### 4.4 Metric

A metric is a defined measurement calculated from authoritative records.

A metric definition must identify, as applicable:

- Its business meaning.
- Its calculation method.
- Its source records.
- Its inclusion and exclusion rules.
- Its time basis.
- Its aggregation rules.
- Its treatment of corrections and incomplete records.
- Its applicable permissions.

A metric name alone is not a sufficient definition.

A metric definition describes what is measured; it does not grant access
to the underlying information. The authorization layer must independently
determine which users may access the metric and at what organization or
branch scope.

### 4.5 Dimension

A dimension is a characteristic used to group, filter, or compare reporting information.

Examples include:

- Organization.
- Branch.
- Reporting period.
- Repair category.
- Device manufacturer or model.
- Task type.
- Employee or team.
- Inventory item.
- Warranty outcome.
- Support-case category.

Dimensions must be derived from authorized records and must not bypass access restrictions.

### 4.6 Reporting Period

A reporting period defines the time interval covered by a report.

It may be expressed as:

- A calendar day.
- A calendar week.
- A calendar month.
- A calendar year.
- A user-defined date range.

The reporting period must specify whether its boundaries are inclusive or exclusive and which timestamp determines inclusion.

The application must use the organization's configured timezone when interpreting organization-local calendar periods.

The timezone used to interpret a reporting period must be identifiable.
A later change to the organization's configured timezone must not silently
change the interpretation of an already generated or saved reporting
period. Where a report is retained or reproduced, its applicable timezone
and resolved period boundaries must be preserved.

### 4.7 Derived Reporting Result

A derived reporting result is a value or presentation calculated from source records.

It may be calculated when requested or obtained from a future controlled aggregation process.

A derived result must not be treated as a replacement for its source records.

### 4.8 Snapshot

A snapshot is a recorded representation of selected values at a particular point in time.

Snapshots may be useful for future historical reporting where reconstructing a past state from current records is not reliable or practical.

Snapshots must have explicit capture times, definitions, and source context.

A snapshot of selected aggregate values, a saved report result, and a
historical representation of operational state are different concepts.
None of them becomes an alternative authoritative source for the
underlying business records. Any retained result must identify what it
represents, when it was captured or generated, and the source context
available at that time.

The initial implementation does not require a general-purpose snapshot
framework.

## 5. Reporting Categories

The reporting architecture should support the following conceptual categories.

These categories do not require separate Django applications.

### 5.1 Operations

Operational reporting may include:

- Repair orders by status.
- Tasks by lifecycle state.
- Work awaiting authorization.
- Work awaiting parts.
- Work awaiting execution.
- Work awaiting quality control.
- Devices awaiting customer handover.
- Overdue or delayed work according to defined operational policies.

### 5.2 Technical Performance

Technical reporting may include:

- Completed repair activities.
- Quality-control outcomes.
- Rework frequency.
- Repeated repair attempts.
- Repair completion times.
- Workload distribution.
- Recorded diagnostic findings.
- Parts associated with repair activities.

Reports must distinguish work performed from work evaluated and accepted.

Employee activity measurements must not automatically be interpreted as
employee performance measurements. Comparisons should account for the
meaning and complexity of the work, relevant roles, and available
operational context. Simple activity counts or completion times must not
be presented as conclusive measures of individual effectiveness.

### 5.3 Inventory

Inventory reporting may include:

- Current stock quantities.
- Stock by location.
- Receipts and consumption.
- Transfers and adjustments.
- Parts usage trends.
- Stock shortages.
- Items approaching organization-defined reorder thresholds.

Inventory quantities and movements must remain authoritative under ADR-016.

### 5.4 Financial

Financial reporting may include:

- Invoiced amounts.
- Payments received.
- Outstanding balances.
- Refunds.
- Credit notes and adjustments.
- Payment-method summaries.
- Financial activity over a defined period.

Financial reports must distinguish invoiced amounts, cash received
(collections), payments allocated to invoices, refunds issued, net cash
movement, and outstanding balances. These measurements answer different
questions and must not be substituted for one another.

The initial reporting architecture must not invent accounting or revenue-recognition rules that have not been established by the financial capability.

### 5.5 Warranty

Warranty reporting may include:

- Active warranty commitments.
- Claims received.
- Claims by assessment outcome.
- Approved and rejected claims.
- Warranty remedies.
- Claim frequency by repair category or component.

A warranty report must not independently determine coverage or authorize a warranty remedy.

### 5.6 Customer Experience

Customer-experience reporting may include:

- Support cases by category.
- Complaint frequency.
- Cases by priority and status.
- Response and resolution measurements.
- Escalation frequency.
- Resolution outcomes.
- Service recovery actions.
- Communication delivery information where relevant.

A communication delivery event must not be treated as proof that a customer read, understood, or accepted a message.

### 5.7 Branch Management

Branch reporting may provide authorized comparisons of:

- Operational workload.
- Repair turnaround.
- Quality-control outcomes.
- Inventory activity.
- Financial activity.
- Customer support activity.

Branch comparisons must account for the user's branch permissions and the scope of the underlying records.

Comparisons must also use an explicitly defined historical branch
attribution rule. A task, transaction, or other event must not be
attributed to a branch solely because a related employee, device, or
record is currently associated with that branch.

### 5.8 Management Overview

A management overview may combine selected indicators from multiple reporting categories.

It must preserve the definitions, permissions, and source authority of each included metric.

A consolidated presentation must not imply that unrelated measurements share the same meaning or calculation basis.

## 6. Operational Reporting

### 6.1 Purpose

Operational reporting should help authorized employees understand what currently requires attention.

The initial implementation should prioritize practical operational questions rather than large collections of charts.

Examples include:

- Which repair tasks require action?
- Which devices are waiting for handover?
- Which cases are awaiting customer information?
- Which inventory items are below their configured thresholds?
- Which invoices have outstanding balances?

### 6.2 Current-State Reporting

Current-state reports must derive their results from the current authoritative records.

The report must identify the relevant status or state being displayed.

Where a status is derived from multiple records, the derivation rules must be explicit.

For example, a repair order may contain multiple tasks with different statuses. A report must not assume that the entire order has one task-level status.

### 6.3 Actionable Exceptions

Reports may identify records that appear to require attention.

Examples include:

- Tasks waiting unusually long for an action.
- Missing required information.
- Unresolved custody discrepancies.
- Stock below a configured threshold.
- Support cases without an accountable owner.

An exception is an informational finding, not an automatic business decision.

The application must not silently modify a source record merely because a report identifies an exception.

### 6.4 Operational Freshness

The initial implementation should use current database records when generating operational reports.

The interface should avoid implying real-time updates when information is refreshed only when a page or report is requested.

If caching or scheduled aggregation is introduced later, its refresh behavior and freshness limitations must be visible where they materially affect decisions.

## 7. Historical Analytics

### 7.1 Purpose

Historical analytics should help organizations understand how operations have changed over time.

Examples include:

- Repair turnaround trends.
- Monthly task completion.
- Rework frequency.
- Parts consumption trends.
- Financial activity.
- Warranty claim trends.
- Complaint resolution trends.

### 7.2 Historical Source Records

Historical reports should use the most appropriate authoritative history available.

Potential sources include:

- Audit events under ADR-009.
- Repair lifecycle history.
- Custody events.
- Repair execution records.
- Quality-control records.
- Inventory movements.
- Financial transactions.
- Warranty claim history.
- Communication events.
- Support-case lifecycle history.

Not every current record necessarily contains enough history to reconstruct every past state.

The reporting capability must not claim historical accuracy that the source data cannot support.

### 7.3 Event Time and Recording Time

Where relevant, the architecture should distinguish:

- **Event time:** when the business event occurred.
- **Recording time:** when the system recorded the event.

These timestamps may differ.

Historical reports must define which timestamp determines inclusion in a reporting period.

Where a business event has an effective time distinct from when it
occurred or was recorded, the metric must define whether effective time
is relevant. Event time, recording time, and effective time must not be
silently treated as interchangeable.

The system must not silently substitute recording time for event time when the distinction materially affects a metric.

### 7.4 Corrections and Reversals

Historical reporting must respect the correction and reversal rules of the authoritative capability.

For example:

- A reversed inventory movement must remain distinguishable from an ordinary movement.
- A refunded payment must not be presented as though the original payment never existed.
- A corrected audit-related record must not erase the historical correction trail.
- A reopened support case must remain distinguishable from a case that was never resolved.

The reporting capability must not rewrite source history to produce a preferred historical result.

### 7.5 Historical Limitations

Where a report cannot reliably reconstruct an earlier state, it must either:

- Use an explicitly defined alternative measurement.
- Identify the limitation.
- Restrict the report to periods for which sufficient source history exists.

The application must not fabricate missing historical values.

Where historical completeness materially affects interpretation, the
report should identify whether the result is fully reconstructable,
partially reconstructable, or based on insufficient historical records.

## 8. Metric Definitions and Calculation Rules

### 8.1 Explicit Definitions

Every implemented metric must have a documented definition.

A definition should specify:

1. Metric name.
2. Business purpose.
3. Source capability and records.
4. Numerator, denominator, or calculation formula where applicable.
5. Inclusion criteria.
6. Exclusion criteria.
7. Time basis.
8. Grouping and aggregation rules.
9. Treatment of incomplete or corrected records.
10. Relevant limitations.
11. Measurement grain: what each counted or aggregated unit represents.
12. Treatment of missing or unknown values.
13. Treatment of zero denominators, where applicable.
14. Whether the metric is a count, sum, average, ratio, rate, or another measurement type.

Metric definitions must identify the entity or event being counted. For example, repair orders, repair tasks, devices, and customers are distinct measurement units.

Calculations involving relationships between multiple records must account for their cardinality and avoid unintended duplication caused by joins or aggregation.

### 8.2 Metric Consistency

The same metric must not have different meanings in different screens or reports without an explicit distinction.

Reusable metric calculations should be implemented in reporting services or another clearly designated application-level location.

Views, templates, and API serializers must not independently reimplement business calculations.

### 8.3 Repair Turnaround Time

Repair turnaround time requires an explicit start and end definition.

Possible start events include:

- Device intake.
- Repair-order creation.
- Task authorization.

Possible end events include:

- Task completion.
- Quality-control acceptance.
- Customer handover.

These events represent different operational measurements and must not be treated as interchangeable.

The metric definition must also specify:

- Whether waiting periods are included.
- How partial task completion is handled.
- How cancelled tasks are treated.
- How reopened tasks affect the calculation.
- Whether the result measures elapsed time or working time.

The initial implementation should not present an ambiguously defined universal repair-time metric.

### 8.4 Repair Quality and Rework

Quality-related metrics must distinguish:

- Repair execution.
- Quality-control evaluation.
- Rejected work.
- Rework activity.
- Final acceptance.

A rejected quality-control result is not necessarily proof of employee negligence or a permanent repair failure.

Metrics must reflect recorded outcomes without making unsupported judgments about individual employees.

### 8.5 Financial Metrics

Financial metrics must identify which financial records and amounts they represent.

For example, the following must remain distinct:

- Invoiced amount.
- Amount paid.
- Amount allocated to an invoice.
- Outstanding balance.
- Refund amount.
- Credit or adjustment amount.

Revenue, profit, cash flow, and accounting recognition must not be treated as synonyms.

Any future accounting-specific metrics must follow explicitly established financial and accounting policies.

In particular, reports must not equate cash received with payments
allocated to invoices. Refunds issued must remain distinguishable from
payments received, and net cash movement must use an explicitly defined
calculation and reporting period.

### 8.6 Inventory Metrics

Inventory metrics must distinguish:

- Current quantity.
- Available quantity, where reservations are implemented.
- Received quantity.
- Consumed quantity.
- Returned quantity.
- Transferred quantity.
- Adjusted quantity.

A movement total over a reporting period is not necessarily equal to the current stock balance.

The reporting capability must respect the inventory valuation and tracking rules established by the inventory capability.

### 8.7 Customer Experience Metrics

Customer-experience metrics must distinguish:

- Case creation.
- First meaningful response.
- Automated notification delivery.
- Customer acknowledgement, where explicitly recorded.
- Resolution.
- Closure.
- Reopening.

A notification sent or delivered must not automatically count as a meaningful human response.

Complaint outcomes must reflect recorded assessments rather than assuming that every complaint is substantiated.

### 8.8 Metric Versioning

A material change to a metric's meaning, source, or calculation must be
documented as a new definition version.

Where historical comparisons would otherwise be misleading, reports must
identify the applicable definition version or clearly disclose that
results use different definitions. A report must not silently combine
incompatible metric definitions into one historical series.

Each applicable definition version must retain its calculation rules,
measurement grain, inclusion and exclusion criteria, and treatment of
missing values and zero denominators.

The initial implementation does not require a general-purpose
user-configurable metric-definition engine.

## 9. Data Sources and Authority

### 9.1 Authoritative Sources

Reporting must use the relevant authoritative capability as its source.

Examples include:

| Reporting subject | Authoritative source |
|---|---|
| Organization and membership | Organization and authorization capabilities |
| Repair orders and tasks | ADR-010 |
| Custody and handover | ADR-012 |
| Repair execution | ADR-014 |
| Quality control | ADR-015 |
| Inventory and parts | ADR-016 |
| Warranty commitments and claims | ADR-017 |
| Invoices and financial transactions | ADR-018 |
| Customer and device identity | ADR-019 |
| Customer communications | ADR-020 |
| Support cases and service recovery | ADR-021 |

### 9.2 No Duplicate Business Authority

Reporting must not create independent editable copies of authoritative business records.

If a report needs information from another capability, it should query or consume an explicitly defined reporting projection of that information.

Any future projection or aggregation must have a clear source and update mechanism.

A reporting projection remains derived information and must never become an independent authority for business operations.

Its design must document, as applicable:

- Authoritative source records.
- Projection update and synchronization mechanism.
- Expected freshness and consistency limitations.
- Handling of source corrections, reversals, and deletions.
- Reconciliation procedures for detecting projection discrepancies.

### 9.3 Cross-Capability Reporting

A report may combine information from multiple capabilities when the business question requires it.

For example, a repair-performance report may combine:

- Repair task lifecycle.
- Execution activity.
- Quality-control outcomes.
- Inventory consumption.
- Customer handover.

Such a report must preserve the meaning and authority of each source.

A combined report must not imply causal relationships that the recorded data cannot establish.

### 9.4 Source References

Where practical, report rows should provide references to the underlying authorized business records.

Users must be able to distinguish a derived result from the source record on which it is based.

Opening a source record must perform its normal authorization checks.

A report must not act as a means of bypassing access restrictions on the underlying record.

## 10. Historical Accuracy and Corrections

### 10.1 Source History

Historical accuracy depends on the history maintained by the authoritative capabilities.

Reporting must use those histories where available rather than infer prior states from current values.

### 10.2 Immutable and Append-Oriented Records

Where an authoritative capability uses append-only records, movements, or events, reporting must respect that design.

For example:

- Audit history must follow ADR-009.
- Inventory movement history must follow ADR-016.
- Financial transaction history must follow ADR-018.
- Support-case history must follow ADR-021.

### 10.3 Corrections

Corrections must be represented according to the source capability's rules.

The reporting layer must not introduce a separate correction mechanism that conflicts with those rules.

### 10.4 Late-Recorded Information

A record may be entered after the event it describes occurred.

Historical reports must follow their documented event-time or recording-time rules.

Where late recording changes a previously generated result, the application should avoid presenting the earlier result as permanently final unless a snapshot or explicit reporting policy supports that claim.

### 10.5 Reproducibility

For important historical reports, the architecture should preserve enough information to explain:

- The reporting period.
- The calculation definition.
- The data sources.
- The filters and grouping rules.
- The generation time.

The initial implementation does not require every generated report to be permanently stored.

The architecture must distinguish:

- **Explainability:** identifying the period, definition, sources, filters, grouping rules, and generation time used for a report.
- **Reproducibility:** reconstructing the result originally presented, where sufficient source history and calculation information are available.
- **Historical restatement:** intentionally recalculating an earlier reporting period using subsequently recorded information or corrections.

A report that can be explained is not necessarily reproducible.

Where exact reproduction is required, the system must preserve sufficient information, potentially through a controlled snapshot or saved report result.

Historical restatements must be distinguishable from results originally generated for the same period.

The initial implementation does not require permanent storage of every report or a universal snapshot framework.

## 11. Organization and Branch Isolation

### 11.1 Organization Isolation

Every reporting query involving organization-owned information must be scoped to the authorized organization.

Organization isolation must be enforced server-side.

The application must not rely on user-supplied organization identifiers as proof of authorization.

### 11.2 Branch Scope

Branch-level reporting must respect the user's branch assignments and applicable permissions.

Organization-wide reporting must require explicit authorization.

A user assigned to one branch must not obtain another branch's information by changing a URL parameter, API filter, or export request.

Historical branch reporting must use the appropriate branch attribution recorded by the authoritative source.

Metrics used for branch comparisons must define which branch attribution
is measured, such as the branch responsible for intake, execution,
completion, or another explicitly identified event. These attribution
choices must be consistent across the compared periods and branches.

Changes to employee assignments, device locations, or other current organizational relationships must not silently rewrite historical attribution. Where the source does not preserve historical attribution, the report must disclose that limitation.

### 11.3 Cross-Organization Reporting

Cross-organization aggregation is outside the initial scope.

The reporting capability must not expose one organization's records to another organization.

Any future platform-level analytics must be separately designed, justified, and reviewed for privacy and authorization implications.

### 11.4 Isolation Across Reporting Paths

The same isolation rules must apply to:

- Web reports.
- API reports.
- Search and filters.
- Exports.
- Background aggregation.
- Cached results.
- Saved report configurations, if introduced.

### 11.5 Tenant Isolation Tests

Tests must verify that reports cannot expose records belonging to another organization, including through aggregation and grouped results.

## 12. Permissions and Sensitive Information

### 12.1 Report Access

Access to a report must be explicitly authorized.

The ability to view a source record does not automatically grant access to every report containing information about that record.

Conversely, access to a summary metric must not automatically grant access to sensitive underlying records.

### 12.2 Sensitive Information

Reports must minimize exposure of:

- Customer contact details.
- Device identifiers.
- Employee information.
- Financial details.
- Internal investigation notes.
- Customer complaints and sensitive case information.
- Other confidential operational information.

A report should expose only the information necessary for its intended purpose.

### 12.3 Aggregated Information

Aggregated information may still be sensitive.

Small groups, unique records, or combinations of dimensions may reveal information that is not obvious from a total alone.

The application should consider whether a user's access permits the requested grouping and level of detail.

The authorization design should consider disclosure risks arising from:

- Very small groups.
- Filters that isolate an individual record or person.
- Repeated queries whose results can reveal information through differences between aggregates.
- Combinations of dimensions that expose information unavailable through direct record access.

The initial implementation should apply appropriate role-based restrictions to sensitive dimensions and report detail levels. Sophisticated statistical privacy mechanisms are not required initially.

### 12.4 Employee Performance Information

Reports may show workload and operational activity where authorized.

However, the initial architecture must not automatically turn operational metrics into employee rankings, disciplinary conclusions, or performance scores.

Any future employee-performance evaluation must account for role, task complexity, working conditions, data quality, and applicable organizational policy.

### 12.5 Export Permissions

Export permission must be enforced independently of ordinary report viewing where appropriate.

An export must not expose more information than the user is authorized to retrieve.

## 13. Application Architecture

### 13.1 Reporting Module

Reporting should be implemented as a distinct logical application capability within the modular monolith.

It should contain the reporting-specific responsibilities, including:

- Report definitions.
- Query services.
- Metric calculations.
- Aggregation logic.
- Filter validation.
- Reporting permissions.
- Export preparation.
- Reporting-specific tests.

### 13.2 Layer Boundaries

The reporting implementation should respect the architectural layers established by ADR-008.

Presentation code should not contain substantial metric calculations.

Application services should coordinate report execution and authorization.

Domain rules belonging to existing capabilities must remain in those capabilities.

Infrastructure-specific query optimizations should remain separate from presentation logic.

### 13.3 Read-Oriented Design

Reporting services should be designed primarily for reading and calculating information.

They must not directly mutate authoritative business records.

If a report provides an action that changes operational state, the action must invoke the appropriate application service belonging to the authoritative capability.

### 13.4 Reusable Queries

Common filters and calculations should be reusable.

The implementation should avoid duplicating equivalent queries across multiple views and API endpoints.

However, reuse should not introduce unnecessary abstractions or a generic reporting framework before actual requirements justify one.

### 13.5 Django ORM and SQL

The implementation should use Django ORM where it provides clear and maintainable queries.

Carefully reviewed SQL may be used when necessary for complex aggregation or performance.

Any raw SQL must preserve organization isolation, permissions, and parameter safety.

### 13.6 Transactions and Consistency

Reports must use an appropriate consistency model for their purpose.

A report that combines several source records may observe changes occurring around the time it is generated.

The application should not imply that every multi-capability report represents a single globally synchronized business event.

Where a stronger consistency requirement exists, it must be explicitly identified and implemented.

For reports that require internally consistent results across multiple queries, the implementation must select an appropriate transaction and database consistency strategy.

The required consistency level should be based on the report's purpose and documented where it materially affects interpretation. The architecture does not require the strongest isolation level for every report.

## 14. Query Performance and Scalability

### 14.1 Primary Database Protection

Reporting queries share PostgreSQL resources with operational workflows.

Queries must be designed to avoid unnecessary load on repair, inventory, financial, and other critical operations.

### 14.2 Query Efficiency

The implementation should consider:

- Appropriate indexes.
- Selective filters.
- Bounded date ranges.
- Pagination.
- Aggregation in the database where appropriate.
- Avoidance of unnecessary related-object loading.
- Avoidance of N+1 query patterns.
- Query-plan inspection for important reports.
- Appropriate query timeouts.
- Reasonable limits on reporting periods and filter complexity.
- Protection against expensive or abusive query combinations.
- Controlled concurrency for expensive reports and exports.

### 14.3 Result Size

Reports returning detailed records must use pagination or another bounded retrieval mechanism.

The application must not load unbounded operational datasets into memory merely to display a report.

### 14.4 Caching

Caching may be introduced for expensive reports when its correctness and security implications are understood.

A cached result must be scoped to the relevant organization, permissions, filters, and reporting definition.

The initial implementation does not require a distributed cache.

Sensitive information must not be exposed through incorrectly shared cache entries.

Caching must have an explicit expiration or invalidation policy appropriate to the report's freshness requirements.

Changes to permissions must not leave previously authorized information accessible through stale cached results.

Where metric definitions are versioned, the applicable definition version must be reflected in cache identity or invalidation.

### 14.5 Scheduled Aggregation

Scheduled aggregation may be considered later for reports whose query cost or freshness requirements justify it.

Any scheduled process must define:

- Source records.
- Organization scope.
- Execution frequency.
- Failure handling.
- Retry behavior.
- Freshness guarantees.
- Reconciliation with authoritative records.

### 14.6 Scaling Beyond the Initial Architecture

A separate analytics database, read replica, warehouse, or analytical service may be considered when measured workload justifies it.

Such a change must preserve source authority, data isolation, and metric consistency.

It should be introduced through a separate architectural decision rather than assumed as part of the initial implementation.

## 15. API Architecture

### 15.1 API Access

Reporting endpoints should follow the API conventions established by ADR-005.

The API should expose reusable reporting capabilities rather than duplicate calculations implemented for the web interface.

### 15.2 Filtering

Supported filters may include:

- Date range.
- Branch.
- Status.
- Category.
- Employee or team.
- Device or repair category.
- Other explicitly supported dimensions.

Every filter must be validated and authorized server-side.

### 15.3 Pagination

Detailed report endpoints must support bounded result retrieval.

Aggregation endpoints should return clearly defined grouped results rather than silently truncating them.

### 15.4 Response Definitions

API responses should identify:

- The metric or report.
- Its relevant period.
- Applied filters where appropriate.
- Units and currency where applicable.
- Any important freshness or completeness limitation.
- The reporting timezone and resolved period boundaries, where relevant.
- The report generation timestamp and applicable data freshness or
  as-of point.
- The metric-definition version, where applicable.
- Whether the result is complete or subject to known historical
  limitations.

### 15.5 API Consistency

Web and API reporting must use shared application-level calculations and authorization rules.

The API must not become a less restrictive route to reporting data.

## 16. User Interface and Reporting Experience

### 16.1 Initial Interface

The initial reporting interface should favor clear operational tables, summaries, and filters.

Charts may be introduced where they materially improve understanding.

A sophisticated dashboard framework is not required.

### 16.2 Report Navigation

Reports should be organized by meaningful operational categories.

Users should see only reports they are authorized to access.

### 16.3 Filters and Periods

The interface should make selected reporting periods and filters visible.

Where timezone interpretation affects period boundaries, the interface
should identify the reporting timezone and make the interpreted period
clear to the user.

Users must be able to distinguish an unfiltered organization-wide result from a branch-specific or otherwise restricted result.

### 16.4 Metric Explanations

Important metrics should provide an explanation of their meaning and relevant calculation rules.

Where necessary, the interface should distinguish a metric from a similarly named measurement with a different definition.

### 16.5 Accessibility and Usability

Reports should remain understandable without relying exclusively on color, charts, or visual indicators.

Tables and summaries should provide clear labels, units, and empty-state explanations.

## 17. Exporting and Data Portability

### 17.1 Export Capability

The architecture should allow authorized users to export selected reports.

Potential initial formats include:

- CSV.
- XLSX, where justified.

PDF report generation may be considered for specific business needs.

### 17.2 Export Scope

An export must use the same authorization and organization-isolation rules as the corresponding report.

The system must validate filters and bound the amount of data exported.

### 17.3 Data Integrity

Exported values must preserve:

- Metric definitions.
- Units.
- Currency.
- Date and time meaning.
- Relevant reporting period.
- Applied filters.
- Report generation timestamp.
- Reporting timezone and resolved period boundaries, where relevant.
- Metric-definition identifiers or versions, where applicable.
- Relevant freshness and completeness limitations.

An export must not silently change the meaning of a metric. The exported
file should retain sufficient context for its contents to remain
interpretable outside Siyana.

### 17.4 Sensitive Data

Exports containing personal, financial, or confidential operational information require appropriate permissions.

Where justified, the system should record significant export events through the audit capability.

### 17.5 Initial Scope

A general-purpose data-export framework is not required initially.

Export formats and available reports should be introduced according to demonstrated operational requirements.

## 18. Auditability

### 18.1 Reporting Configuration

Significant changes to report definitions, permissions, or organization-level reporting configuration should be auditable where they affect access or business interpretation.

### 18.2 Report Access and Exports

The organization may require audit records for sensitive report access or data exports.

The initial implementation should prioritize auditable high-risk actions rather than recording every ordinary page view without a clear purpose.

### 18.3 Source Record Audit

Reporting must not replace the audit history of source capabilities.

Changes to repair, inventory, financial, warranty, or support records must remain auditable through their authoritative workflows.

### 18.4 Audit Data Minimization

Audit records must not unnecessarily duplicate sensitive report contents or exported customer information.

Audit events should capture sufficient context to explain the action without storing unnecessary confidential data.

## 19. Testing Requirements

The implementation must include tests for critical reporting, security, and consistency rules.

### 19.1 Metric Calculation

Tests should verify:

- Correct metric formulas.
- Inclusion and exclusion rules.
- Date boundaries.
- Empty datasets.
- Partial and incomplete records.
- Correct aggregation.
- Treatment of reversals and corrections.
- Distinction between similar but different metrics.
- Measurement grain and prevention of duplicate aggregation.
- Missing-value and zero-denominator behavior.
- Metric-definition version behavior.

### 19.2 Source Authority

Tests should verify:

- Reports read from the intended authoritative records.
- Reporting does not independently mutate operational records.
- Cross-capability reports preserve source meanings.
- Source references resolve through normal authorization checks.

### 19.3 Organization Isolation

Tests should verify:

- Organization-scoped reporting.
- Rejection of unauthorized organization filters.
- Isolation of grouped and aggregated results.
- Isolation of exports.
- Isolation of cached results, if caching is introduced.
- Cache invalidation or reauthorization after permission changes, if
  caching is introduced.

### 19.4 Branch Permissions

Tests should verify:

- Authorized branch access.
- Rejection of unauthorized branch filters.
- Explicit organization-wide access.
- Correct behavior for users with multiple branch assignments.

### 19.5 Sensitive Information

Tests should verify:

- Restricted report access.
- Field-level or report-level disclosure restrictions where applicable.
- Export permissions.
- No accidental exposure through API responses.
- Risks from small groups or combinations of filters that could expose
  sensitive information.

### 19.6 Historical Accuracy

Tests should verify:

- Correct event-time and recording-time handling.
- Effective-time handling where applicable.
- Timezone interpretation and date-boundary behavior.
- Historical branch attribution used in branch comparisons.
- Historical event interpretation.
- Treatment of corrected and reversed records.
- Reopening and lifecycle-event calculations.
- Explicit handling of unavailable historical information.

### 19.7 Performance

Important reports should have tests or measurable checks for:

- Bounded result sizes.
- Pagination.
- Query efficiency.
- Avoidance of obvious N+1 patterns.
- Reasonable query behavior with representative datasets.

Performance tests must be practical and should not rely on fragile timing assertions alone.

### 19.8 API and Interface Consistency

Tests should verify that web and API reporting use consistent calculations and authorization rules.

## 20. Consequences

### 20.1 Benefits

This decision provides:

- A consistent reporting architecture across Siyana.
- Clear separation between operational records and derived information.
- Reusable metric definitions.
- Consistent organization and branch isolation.
- A foundation for operational and historical reporting.
- Better visibility into operational bottlenecks.
- A practical path toward more advanced analytics.
- Reduced risk of duplicated business rules.

### 20.2 Costs

The architecture requires:

- Explicit metric definitions.
- Additional reporting query services.
- Careful permission design.
- Tests for cross-capability calculations.
- Attention to database query performance.
- Documentation of historical limitations.

### 20.3 Risks

Potential risks include:

- Inconsistent metric definitions.
- Misleading comparisons between branches.
- Historical reports based on incomplete source history.
- Excessive reporting load on the primary database.
- Exposure of sensitive information through aggregation.
- Treating operational measurements as unsupported employee-performance judgments.
- Treating derived values as authoritative business records.

These risks must be addressed through explicit definitions, source authority, permission enforcement, testing, and careful query design.

## 21. Alternatives Considered

### 21.1 Allow Each Capability to Implement Its Own Reports Independently

Rejected as the general architecture.

Individual capabilities may provide local summaries, but independent reporting implementations risk inconsistent calculations, duplicated filters, and different authorization behavior.

Shared reporting services should provide consistency where information crosses capability boundaries.

### 21.2 Build a Separate Analytics Database Immediately

Rejected for the initial implementation.

A separate analytics database introduces synchronization, data duplication, operational maintenance, and consistency concerns before the project has demonstrated a need for them.

It may become appropriate when reporting workload or analytical requirements justify the additional architecture.

### 21.3 Introduce a Data Warehouse Immediately

Rejected for the initial implementation.

A warehouse would add substantial modeling, ingestion, storage, and operational complexity.

The initial requirements can be addressed through dedicated reporting queries against PostgreSQL.

### 21.4 Use External Business Intelligence Software as the Source of Truth

Rejected.

External BI tools may become useful for future visualization or advanced analysis, but they must not replace Siyana's authoritative operational records or its authorization boundaries.

### 21.5 Store Every Generated Report Permanently

Rejected as a universal requirement.

Most operational reports should be generated from current source records.

Permanent report storage should be introduced only for specific requirements involving snapshots, reproducibility, regulatory obligations, or formal reporting.

### 21.6 Introduce a Generic Configurable Reporting Engine

Deferred.

A fully configurable report builder would add abstraction and security complexity before actual user requirements are understood.

The initial implementation should favor explicit, well-defined reports.

## 22. Initial Implementation Scope

The first implementation should include:

1. A dedicated logical reporting capability within the modular monolith.
2. Direct reporting queries against the primary PostgreSQL database.
3. Shared reporting application services.
4. Organization-scoped reporting.
5. Branch-level reporting subject to explicit permissions.
6. A small set of useful operational reports.
7. Explicit definitions for every implemented metric.
8. Basic date-range and supported dimension filters.
9. Bounded result sets and pagination for detailed reports.
10. Consistent web and API reporting calculations.
11. Tests for metric correctness, authorization, and organization isolation.
12. Basic query-performance review.
13. Clear distinction between derived results and authoritative source records.
14. Documentation of important metric definitions and limitations.

The initial implementation should begin with operational reports that answer concrete daily management questions.

Historical metrics should be introduced only when the required source history and calculation definitions are available.

## 23. Explicitly Deferred

The following are outside the initial scope:

- Dedicated data warehouse.
- Separate analytics database.
- Distributed analytical processing.
- Mandatory read replicas.
- Real-time streaming analytics.
- General-purpose snapshot framework.
- General-purpose user-configurable report builder.
- Advanced business intelligence dashboards.
- Machine-learning predictions.
- AI-generated management recommendations.
- Automated employee performance scoring.
- Automated profitability optimization.
- Predictive inventory purchasing.
- Advanced forecasting.
- Cross-organization analytics.
- External BI platform integration.
- Complex scheduled-report distribution.
- Universal permanent report storage.
- Automated causal analysis.

These capabilities may be reconsidered when actual operational requirements justify them.

## 24. Implementation Principles

The implementation must follow these principles:

1. Authoritative operational capabilities remain the source of truth.
2. Reporting is a read-oriented application capability.
3. Metrics must have explicit and consistent definitions.
4. Current state and historical activity must remain distinguishable.
5. Historical accuracy must not exceed the capabilities of source records.
6. Organization isolation applies to every reporting path.
7. Branch permissions must be enforced server-side.
8. Sensitive information must be minimized and protected.
9. Web and API reports must share calculation and authorization rules.
10. Reporting must not silently modify operational records.
11. Query performance must protect critical operational workflows.
12. Caching and aggregation must preserve scope, freshness, and correctness.
13. Advanced analytics infrastructure must be justified by measured requirements.
14. The initial implementation must favor useful reports over premature general-purpose frameworks.

## 25. Review and Acceptance

This ADR is proposed for review.

It should be accepted when the project maintainers agree that:

- Reporting has a clear architectural boundary.
- Existing capabilities remain authoritative for their own records.
- PostgreSQL is an appropriate initial reporting data source.
- Operational reporting and historical analytics are sufficiently distinguished.
- Metric definitions and historical limitations are adequately addressed.
- Organization isolation and permissions apply to all reporting paths.
- Performance and scalability considerations are practical.
- The initial implementation scope is appropriate for Siyana's current development stage.

Once accepted, this ADR will guide the design and implementation of Siyana's Reporting, Analytics, and Operational Intelligence capability.
