# ADR-007: Custom Django User Model

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owners:** Siyana project maintainers

## Context

Siyana requires a user identity and authentication model that supports employees, managers, organization administrators, and other people interacting with the platform.

As established in ADR-006, a user represents a global identity and may have memberships in multiple organizations.

Authentication identity must remain separate from organization membership, roles, and branch assignments.

Django provides built-in authentication models and extension points. Choosing the user model before the initial database migration is important because changing it later can require substantial database and migration work.

## Decision

Siyana will define a custom Django User model by extending Django's AbstractUser.

The custom model will be configured as the project's authentication user model before the first database migration.

### 1. Authentication Identity

Username will be the primary login identity.

- Every user must have a unique username.
- Users will authenticate using their username and password.
- Email addresses will be optional.
- Email will not be used as the primary login identifier.

Username uniqueness will be enforced consistently by the database and application.

### 2. Email Addresses

Email addresses will be optional.

When provided, they may support:

- Account recovery.
- Notifications.
- Future email-dependent workflows.
- Future verification procedures.

Email verification requirements will be introduced when the corresponding features are implemented.

Email addresses must not be assumed to be verified merely because they are stored.

### 3. Django Authentication Infrastructure

Siyana will use Django's established authentication infrastructure wherever practical.

The project will retain the relevant capabilities provided by AbstractUser, including:

- Password hashing and verification.
- Authentication integration.
- Standard permission infrastructure.
- Account activity status.
- Django authentication forms and administrative integration, adapted where necessary.

Authentication logic should not be reimplemented without a demonstrated requirement.

### 4. Global Identity and Organization Membership

The User model represents a person's global account.

Organization-specific information must not be embedded directly into the User model when it belongs to an organization membership.

In particular:

- Organization membership belongs in a separate model.
- Organization-specific roles belong to memberships.
- Branch assignments belong to memberships or related authorization models.
- A user's permissions in one organization must not automatically apply to another.

These requirements follow ADR-006.

### 5. Account Status

Django's account activity mechanism will be used to prevent inactive accounts from authenticating.

Account deactivation must not be confused with organization membership revocation.

An account may be active while one of its organization memberships is inactive.

Similarly, revoking one membership must not automatically deactivate the user's account or affect memberships in other organizations.

### 6. Security

The implementation must:

- Use Django's password hashing mechanisms.
- Never store plaintext passwords.
- Apply appropriate password validation.
- Protect authentication endpoints against abuse.
- Avoid exposing sensitive authentication information in logs or API responses.
- Enforce authorization independently of authentication.

Authentication establishes identity; it does not grant access to organization data by itself.

## Consequences

### Positive

- Siyana has a customizable user model from the beginning.
- Django's established authentication infrastructure is retained.
- Employees do not need email addresses to use the platform.
- One account can belong to multiple organizations.
- Global identity remains separate from organization-specific authorization.
- Future authentication enhancements remain possible.

### Trade-offs

- The project must maintain and configure its custom user model.
- Username management and account recovery require deliberate design.
- Email-dependent features will need additional verification and recovery workflows.
- The user model must be established before the initial database migration.

## Alternatives Considered

### Django's Default User Model Without Customization

Rejected because establishing a custom user model from the beginning provides flexibility and avoids a potentially difficult migration later.

### Extending AbstractBaseUser Directly

Rejected for the initial implementation because it would require rebuilding more of Django's standard user-management infrastructure.

### Email as the Primary Login Identity

Rejected because requiring every employee to have an email address could complicate onboarding.

### Username and Email as Alternative Login Identifiers

Deferred because username-only authentication is sufficient for the initial release and avoids additional authentication complexity.

## Implementation Guidance

The initial implementation should:

- Create the custom User model by extending AbstractUser.
- Configure AUTH_USER_MODEL before the first database migration.
- Retain unique usernames as the primary login identity.
- Make email optional.
- Keep organization membership and permissions in separate models.
- Add automated tests for username uniqueness, authentication, inactive accounts, and membership separation.

This ADR establishes the architectural decision. Exact field configuration, validation, and authentication-interface details will be determined during implementation.
