# ADR-028: Inspection and Diagnostics Records

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision owners:** Siyana project maintainers

## Context

ADR-013 establishes inspection and diagnostics as a distinct capability. Repair orders currently preserve the customer's reported issue and intake details, but employees cannot yet record structured technical examination, observations, diagnostic tests, or findings.

These records must be attributable, organization- and branch-scoped, and kept distinct from repair authorization, repair execution, and quality control. Technical conclusions may change as evidence accumulates; earlier findings must remain available rather than being silently overwritten.

## Decision

Siyana will introduce a structured inspection and diagnostics record workflow attached to repair orders.

The initial domain consists of:

- **Inspection/diagnostic activities:** A bounded examination or investigation, with a type, scope, responsible employee, branch, start/completion timestamps, method, notes, and lifecycle state.
- **Observations:** Directly recorded conditions or observations associated with an activity. These are not automatically technical conclusions.
- **Diagnostic tests:** A recorded test or measurement, including its method, expected and actual result, outcome, and optional measured value/unit.
- **Findings:** Employee-recorded technical conclusions associated with an activity. Findings have an explicit classification: suspected, confirmed, inconclusive, ruled out, or undetermined.

An activity may contain multiple observations, tests, and findings. Multiple activities may be associated with one repair order. A finding is a historical record; a later conclusion is recorded as a new finding, not an update that erases the earlier one.

## Lifecycle and integrity

Activities may be planned, in progress, completed, interrupted, or unable to be completed. Completion requires a completion timestamp. Non-completed activities must not have a completion timestamp. The application service controls transitions and records significant events in the append-only audit log within the same database transaction.

Observations, tests, and findings identify their author and creation time. The initial application does not provide destructive editing or deletion of these technical records. Corrections are recorded as additional records/audit events; a dedicated correction workflow may be added later.

## Authorization and isolation

The new `repairs.diagnostics.manage` permission is separate from `repairs.inspect`, `repairs.intake.create`, and `audit.view`. It is required to create and update inspection/diagnostic records. Viewing the repair order remains governed by `repairs.inspect`; technical records are only displayed to users with `repairs.inspect`.

Every query and service operation is constrained to the active organization and an accessible operational branch. The activity branch must belong to the repair order's organization. The activity's responsible employee must be the authenticated actor for the initial human-operated workflow.

The permission is seeded in the organization permission catalogue but is not automatically assigned to any role. Role grants are an explicit administrative decision.

## Boundaries

This milestone does not implement:

- Evidence file uploads or storage. Secure evidence storage, retention, access control, and sensitive-data handling must be designed first.
- Repair task creation or task-to-finding links. Findings must not create or authorize repair work.
- Quotations or customer repair authorization.
- Device disassembly permissions or customer consent capture for higher-risk diagnostics.
- Automated diagnosis, confidence scoring, or a reusable procedure catalogue.
- Quality-control or post-repair acceptance workflows.

The initial UI will provide a guided activity-recording flow and display the activity history on the repair-order detail page. Structured observations, tests, and findings will remain distinguishable in both storage and presentation.

## Audit events

The application records activity creation, lifecycle transitions, observation creation, test recording, and finding recording using the audit service. Audit details contain identifiers and safe summary metadata only; they must not contain credentials, full device identifiers, or unnecessary customer personal data.

## Testing requirements

Tests must cover:

- Organization and branch isolation for all reads and writes.
- Required permission enforcement and the absence of automatic role grants.
- Activity lifecycle and timestamp consistency.
- Responsible employee attribution.
- Separation of observations, test results, and findings.
- All finding classifications, including uncertainty and ruled-out outcomes.
- Preservation of earlier findings when new findings are recorded.
- Atomic audit recording for significant operations.
- No implicit repair-task creation, repair authorization, execution, or quality-control approval.

## Consequences

The system gains a traceable technical investigation history and a structured foundation for later repair tasks and quotations. The trade-off is additional domain models and a more deliberate documentation workflow for technicians. Evidence storage and higher-risk diagnostic consent remain explicit future decisions rather than being implemented prematurely.
