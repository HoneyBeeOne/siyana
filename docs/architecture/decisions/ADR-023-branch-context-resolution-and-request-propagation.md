# ADR-023: Branch Context Resolution and Request Propagation

- **Status:** Accepted
- **Date:** 2026-12-24
- **Decision owners:** Siyana project maintainers

## Context

Siyana has reusable organization-context resolution and branch-access enforcement. A business operation that acts on a specific branch needs a single validated value that carries both the authorized organization membership and the accessible branch.

A branch identifier may originate from a URL, form, API payload, or session. None of these sources proves authorization. Access can also change after an organization context has been resolved: a membership can be revoked, a user or organization deactivated, an assignment removed, a branch deactivated, or a role permission withdrawn.

The current project has no application-owned request workflow or branch-selection interface. The root URL configuration currently exposes Django Admin only. Introducing global request middleware or session behavior now would couple the security boundary to a presentation workflow that does not yet exist.

## Decision

### 1. Explicit Branch Context

The branches module will expose an immutable BranchContext value containing:

- The already-resolved OrganizationContext.
- The resolved Branch that the membership is currently authorized to access.

The branch context is created only through resolve_branch_context. Callers provide an organization context and a branch identifier. The identifier is treated as untrusted input.

### 2. Resolution and Revalidation

resolve_branch_context will use the secure branch selector. Resolution must enforce all existing organization and branch-access rules, including:

- The organization context belongs to the authenticated user and an active membership.
- The organization and user remain active.
- The membership remains active.
- The branch belongs to the context organization and remains active.
- Assigned-branch scope has a current explicit assignment.
- Organization-wide scope has both the configured scope and the branches.access_all permission through an active role.

An inaccessible, inactive, foreign-organization, or nonexistent branch must not produce a usable branch context. These cases continue to be denied consistently.

The context is a snapshot for one request or use-case execution. Authorization-sensitive operations must resolve it at their execution boundary rather than treating a previously created context as a permanent grant. Long-running jobs must reconstruct and validate their context when they execute.

### 3. Request Propagation

Presentation code will resolve organization context first, then branch context, and pass the resulting context explicitly to application operations.

The context must not be stored globally, in module-level state, or in thread-local state. It must not be serialized into a session or trusted merely because it was previously resolved.

Views, API endpoints, and background jobs must pass context explicitly. Application services must not read branch identifiers directly from an HTTP request or session.

### 4. Selection Transport Deferred

The mechanism by which a user selects an organization or branch is a presentation concern and is not implemented by this decision.

When a browser session is introduced:

- A session may retain organization and branch identifiers as selection preferences only.
- Every request must reconstruct organization and branch contexts from the authenticated user and current database state.
- Stored identifiers must never be treated as authorization.
- A stale, deleted, inactive, or newly inaccessible selection must be rejected and the user directed to select an accessible context again.
- The application must not silently fall back to another branch when the selected branch becomes invalid.
- Organization changes must not reuse a branch selection from the previous organization.

For APIs, explicit organization and branch identifiers may be supplied through route parameters or another documented request contract. They remain untrusted identifiers and must pass through the same resolvers.

Global middleware is deferred. A future request integration should use the narrowest presentation-layer mechanism appropriate to the actual route structure, such as a view mixin, decorator, or API permission/context component. It must run after authentication and must not create a second authorization implementation.

## Consequences

### Positive

- Branch-scoped operations receive one explicit, typed context.
- The branch selector remains the single source of branch visibility rules.
- Browser sessions and API requests cannot bypass current authorization by replaying identifiers.
- The security boundary is independent of the eventual UI and API transport.
- Background jobs can use the same resolution contract without browser state.

### Trade-offs

- Presentation entry points must resolve and pass context explicitly.
- Context resolution performs database checks at the operation boundary.
- Session selection and request integration remain future presentation work.

## Testing Requirements

Tests must verify that:

- An assigned active branch resolves successfully.
- Unassigned branches are denied.
- Foreign-organization, inactive, and nonexistent branches are denied.
- Revoked memberships and inactive users or organizations are denied even if the organization context was resolved earlier.
- Removed assignments and withdrawn organization-wide permissions do not remain effective through an earlier context.
- Branch context retains the exact organization context used to resolve it.

## Alternatives Considered

### Trust a Branch ID Stored in the Session

Rejected because session state is a selection preference, not an authorization grant. Access can change while a session remains active.

### Add Global Branch Middleware Immediately

Deferred because no application-owned request routes or branch-selection workflow exist yet. Global middleware would impose implicit context behavior on routes that may not require a branch.

### Pass Branch IDs Directly to Every Application Operation

Rejected because each operation could implement inconsistent validation or accidentally omit a branch-access check.

### Store the Active Branch in Global or Thread-Local State

Rejected because implicit mutable context complicates concurrency, background processing, testing, and reasoning about authorization.

## Implementation Guidance

The initial implementation consists of the immutable branch-context value and its resolver in the branches service layer. Request/session selection and HTTP integration will be implemented when the first application-owned request workflow is introduced.
