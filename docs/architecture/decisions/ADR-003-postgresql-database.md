# ADR-003: PostgreSQL Database

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana requires a reliable relational database capable of supporting the operational complexity of smartphone repair businesses.

The system must preserve relationships between organizations, branches, employees, customers, devices, repair orders, repair tasks, quotations, approvals, inventory records, and audit events.

The database must support:

- Strict organization-level data isolation.
- Transactional integrity across multi-step business operations.
- Reliable relationships and referential integrity.
- Concurrent access by multiple employees and branches.
- Historical records and auditability.
- Future growth without requiring an early database migration.

The database is a foundational architectural decision. It should therefore be selected before implementation of the core application models.

## 2. Decision

Siyana will use **PostgreSQL as its primary relational database**.

PostgreSQL will be the authoritative persistent store for application business data.

The application will use Django's supported database integration and migration system.

## 3. Reasons

### 3.1 Organization isolation

Siyana is designed to support multiple independent organizations.

Every organization-owned record must be associated with the correct organization, either directly or through a clearly defined ownership relationship.

The application must enforce organization boundaries through:

- Authenticated organization membership.
- Organization-scoped data access.
- Server-side authorization and validation.
- Validation of relationships between records.
- Automated security tests covering cross-organization access.

PostgreSQL provides the relational and transactional capabilities needed to support these controls.

Row-Level Security (RLS) may be evaluated as an additional defence-in-depth mechanism in a future decision. It is not required for the initial implementation.

### 3.2 Transactional integrity

Repair operations frequently involve several related changes that must succeed or fail together.

Examples include:

- Creating a repair order and its initial tasks.
- Recording a customer approval and updating authorization state.
- Recording repair execution and associated audit events.
- Recording inventory consumption alongside the relevant repair operation.

Database transactions will protect these operations from partially applied changes.

### 3.3 Relational integrity

The domain contains numerous interconnected records.

PostgreSQL supports:

- Foreign-key constraints.
- Unique constraints.
- Check constraints.
- Indexes.
- Transactions.
- Reliable relational queries.

These capabilities will help enforce data integrity at the database level rather than relying exclusively on application code.

### 3.4 Concurrent operations

Multiple employees may access and update the same repair order or related records.

PostgreSQL provides transaction isolation and locking mechanisms that can support safe concurrent operations.

The application must still identify operations vulnerable to race conditions and use appropriate locking, constraints, or transaction strategies.

### 3.5 Auditability and historical integrity

Siyana must preserve important operational history.

PostgreSQL provides a reliable foundation for storing audit records, historical changes, approvals, custody events, and repair execution records.

Application-level rules will determine which records can be modified and which must remain immutable.

## 4. Implementation principles

The initial implementation will follow these principles:

1. PostgreSQL is the authoritative application database.
2. Django migrations define and manage schema changes.
3. Important business invariants should be enforced through both application logic and appropriate database constraints.
4. Multi-record business operations must use database transactions where necessary.
5. Organization isolation must be enforced by the application and tested independently of frontend restrictions.
6. Database indexes should be introduced based on actual query patterns and anticipated access paths.
7. Database credentials and connection settings must be supplied through environment configuration or secure deployment mechanisms.
8. Development, testing, and production environments should use PostgreSQL-compatible configurations.
9. SQLite may be used for isolated experiments, but it must not be the only database used to validate application behaviour.

## 5. Row-Level Security

PostgreSQL Row-Level Security is a possible additional protection mechanism.

However, introducing it requires careful consideration of:

- How the active organization context is established.
- How database connections are reused or pooled.
- How transaction-local security context is set and cleared.
- How background jobs establish organization context.
- How privileged database roles are controlled.
- How migrations and administrative operations interact with policies.

Accordingly, RLS will be evaluated separately if the application's security requirements justify it.

Application-level authorization and organization-scoped queries remain mandatory regardless of whether RLS is introduced.

## 6. Alternatives considered

### SQLite

Advantages:
- Very simple setup.
- Minimal infrastructure requirements.
- Useful for isolated development experiments.

Disadvantages:
- Different concurrency characteristics.
- Different database behaviour in several important areas.
- Insufficient as the sole testing environment for the intended production architecture.

Decision: Not selected as the primary database.

### MySQL

Advantages:
- Mature relational database.
- Broad hosting and tooling support.
- Suitable for many business applications.

Disadvantages:
- PostgreSQL offers a strong fit for the relational integrity, constraints, and advanced database capabilities anticipated by this project.

Decision: Not selected.

### Other databases

No alternative currently offers a sufficiently compelling reason to introduce additional architectural complexity.

## 7. Consequences

### Positive consequences

- A mature relational database foundation.
- Strong transactional and referential integrity.
- Suitable support for multi-organization business data.
- A clear path toward more advanced database-level security.
- A consistent database platform across development, testing, and deployment.

### Trade-offs

- PostgreSQL must be installed or provided through the development environment.
- Developers must understand database migrations and relational modelling.
- Database backups, recovery, upgrades, and monitoring will require operational procedures before production deployment.

## 8. Scope boundaries

This decision does not establish:

- A complete database backup and disaster-recovery policy.
- A production hosting architecture.
- A mandatory Row-Level Security implementation.
- A database sharding or partitioning strategy.
- A commitment to a particular PostgreSQL major version.

These matters will be addressed when their requirements become sufficiently clear.

## 9. Review conditions

This decision should be reconsidered if:

- PostgreSQL becomes unsuitable for demonstrated application requirements.
- A significant deployment constraint emerges.
- New security requirements justify revisiting database-level isolation.
- Measured performance or operational requirements justify a different database strategy.

## 10. References

- ADR-001: Modular Monolith.
- ADR-002: Python and Django.
- Product Definition, Version 0.1.
- Core Domain Model and State Transition, Version 0.1.
- Technical Foundation Implementation Plan, Version 0.1.
