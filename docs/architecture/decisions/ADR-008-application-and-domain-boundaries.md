# ADR-008: Application and Domain Boundaries

- **Status:** Accepted
- **Date:** 2026-12-18
- **Decision owners:** Siyana project maintainers

## Context

Siyana is being developed as a modular monolith using Python, Django, PostgreSQL, Django Templates, HTMX, and Django REST Framework.

As the application grows, business rules and workflows must remain maintainable, testable, and independent of individual user interfaces.

For example, approving a quotation or transitioning a repair task must follow the same business rules regardless of whether the operation originates from:

- A Django web interface.
- A REST API request.
- A background job.
- A future equipment integration.

Without explicit architectural boundaries, business logic can become scattered across views, serializers, models, forms, signals, and database-specific code.

This would make the system harder to test, extend, and maintain.

## Decision

Siyana will use four logical architectural layers:

1. Presentation.
2. Application.
3. Domain.
4. Infrastructure.

These are logical boundaries within one deployable Django application, not separate services.

### 1. Presentation Layer

The presentation layer handles communication with users and external clients.

It includes:

- Django views.
- Django Templates.
- HTMX interactions.
- Django REST Framework views and serializers.
- Forms and request validation.
- HTTP responses and presentation-specific error handling.

Responsibilities:

- Receive and validate incoming requests.
- Authenticate users.
- Establish the authorized organization and branch context.
- Invoke appropriate application operations.
- Present results to users or API clients.

The presentation layer must not implement core business rules or directly orchestrate complex business workflows.

### 2. Application Layer

The application layer coordinates business use cases.

Examples include:

- Registering a customer and device.
- Creating a repair order.
- Recording an inspection.
- Preparing a quotation.
- Recording customer approval.
- Starting a repair task.
- Completing quality control.
- Recording device handover.

Responsibilities:

- Coordinate domain operations.
- Enforce application-level authorization requirements.
- Manage use-case execution.
- Coordinate persistence and transactions.
- Invoke infrastructure services through appropriate interfaces.
- Ensure related operations are completed consistently.

Application services should be usable from multiple entry points without duplicating business rules.

### 3. Domain Layer

The domain layer contains Siyana's core business concepts and rules.

Examples include:

- Repair orders and repair tasks.
- Quotations and customer approvals.
- Repair procedures and executions.
- Quality-control requirements.
- Device custody.
- Warranty claims.
- Inventory-related business rules.

Responsibilities:

- Represent relevant business concepts.
- Define valid state transitions.
- Enforce business invariants.
- Express domain-specific validation.
- Protect the consistency of business operations.

Where practical, domain logic should use ordinary Python rather than depending directly on Django views, serializers, HTTP requests, or ORM-specific behavior.

Business rules must remain testable without requiring the entire web application to run.

### 4. Infrastructure Layer

The infrastructure layer provides technical implementations required by the application.

Examples include:

- Django ORM persistence.
- PostgreSQL database access.
- File and evidence storage.
- External integrations.
- Background-job infrastructure.
- Email and notification delivery.
- Equipment communication adapters.

Responsibilities:

- Implement persistence and external-system interactions.
- Provide implementations for application-facing interfaces where appropriate.
- Handle technical concerns without taking ownership of business decisions.

Infrastructure implementations must not independently bypass domain rules.

## Dependency Rules

The architecture will follow these principles:

1. The presentation layer may depend on the application layer.
2. The application layer coordinates domain operations.
3. The domain layer must not depend on presentation concerns.
4. The domain layer should not depend directly on infrastructure implementations.
5. Infrastructure may implement interfaces required by the application or domain where appropriate.
6. Business rules must not be duplicated across presentation interfaces.
7. All entry points must use the same application and domain rules.

Dependencies should be explicit and understandable.

## Django Models and Domain Logic

Django models may contain straightforward data-related behavior and persistence-oriented functionality.

However, complex business workflows and important business invariants must not be scattered across Django model methods, signals, views, or serializers.

The implementation should use dedicated domain and application components when doing so improves clarity, consistency, and testability.

This does not require creating abstractions for every model or operation.

The architecture should remain pragmatic and avoid unnecessary complexity.

## Transactions and Consistency

Operations that modify related business records must preserve database consistency.

The application layer will coordinate transaction boundaries using Django's transaction facilities where appropriate.

For example, an operation that records an approved repair action and its associated audit event should not leave the system in a partially updated state.

Database constraints should complement application-level validation.

Important business invariants must not rely exclusively on frontend validation.

## Module Boundaries

The four architectural layers will operate within the modular-monolith structure established in ADR-001.

Business capabilities will be organized into modules such as:

- Organizations and identity.
- Customers.
- Devices.
- Repair orders.
- Inspection and diagnostics.
- Quotations and authorization.
- Repair procedures and execution.
- Inventory.
- Quality control.
- Device custody and transfers.
- Warranty and incidents.
- Reporting and analytics.

Modules should expose clear interfaces for interactions with other modules.

Direct access to another module's internal implementation should be avoided when a stable interface is appropriate.

Circular dependencies between modules must be prevented.

## Testing Strategy

Testing should reflect the architectural boundaries.

### Domain Tests

Test business rules, invariants, calculations, and state transitions without requiring HTTP requests or a running database wherever practical.

### Application Tests

Test use cases, authorization coordination, transaction behavior, and interactions between domain and infrastructure components.

### Integration Tests

Test persistence, Django ORM behavior, PostgreSQL constraints, and infrastructure integrations.

### Presentation Tests

Test HTTP behavior, forms, serializers, permissions, and response rendering.

Critical business rules must have tests independent of the presentation interface.

## Consequences

### Positive

- Business rules have a clear location.
- Web and API interfaces can share the same application operations.
- Core logic becomes easier to test.
- Future integrations can reuse existing business operations.
- Changes to infrastructure are less likely to affect business rules.
- Module responsibilities become clearer as Siyana grows.

### Trade-offs

- The project requires discipline when deciding where code belongs.
- Some operations require additional application or domain components.
- Developers must understand the intended dependency direction.
- Excessive abstraction could make simple operations unnecessarily complicated.

## Alternatives Considered

### Business Logic Primarily in Django Views and Serializers

Rejected because different interfaces could implement inconsistent versions of the same business rules.

### Business Logic Primarily in Django Models

Rejected as the sole architectural approach because complex workflows, authorization coordination, and interactions between modules would become difficult to organize and test.

Django models may still contain appropriate data-related behavior.

### Strict Domain-Driven Design with Extensive Abstractions

Rejected for the initial implementation because it could introduce unnecessary complexity before the actual domain and development needs are understood.

## Implementation Guidance

The initial implementation should:

- Establish clear presentation, application, domain, and infrastructure responsibilities.
- Keep business rules out of views, serializers, and templates.
- Use shared application operations for web and API workflows.
- Keep important domain rules independently testable.
- Use Django transactions to coordinate multi-record operations.
- Define module interfaces where cross-module interactions require them.
- Avoid unnecessary abstractions and premature architectural complexity.

The exact directory structure and implementation patterns will be determined during technical implementation.

This ADR establishes architectural boundaries and dependency principles without prescribing a rigid implementation framework.
