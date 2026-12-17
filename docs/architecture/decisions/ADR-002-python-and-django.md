# ADR-002: Python and Django Application Framework

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana is an open-source repair operations platform initially targeting smartphone repair businesses.

Its requirements include:

- Complex repair workflows and state transitions.
- Organization and branch isolation.
- Role-based authorization.
- Customer approvals and repair quotations.
- Inventory and device custody tracking.
- Quality control and audit history.
- Future integration with repair equipment and automation systems.

The initial development team is relatively small. The technology foundation should support rapid development without sacrificing maintainability, security, or architectural discipline.

We also want the project to be accessible to external contributors.

## 2. Decision

Siyana will use:

- **Python** as its primary programming language.
- **Django** as its initial application framework.

Django will provide the application infrastructure, including:

- HTTP request and response handling.
- Routing and middleware.
- Authentication foundations.
- ORM and database integration.
- Form handling and validation.
- Session management.
- Security mechanisms.
- Application configuration.

Django will be used as a framework, not as the definition of Siyana's business architecture.

## 3. Domain Independence

Business rules must not be unnecessarily coupled to Django-specific components.

In particular:

1. Critical repair-domain rules must be testable without issuing HTTP requests.
2. State transitions must be enforced by application and domain logic, not merely by frontend validation.
3. Authorization must be enforced server-side.
4. Business operations should be accessible through application-level interfaces.
5. Django views, serializers, templates, and other presentation components must not independently implement business rules.

Where practical, domain logic should use ordinary Python classes and functions.

Django ORM models may be used for persistence, but database persistence details should not dictate the design of every business operation.

We will apply separation pragmatically rather than introducing unnecessary layers or duplicate representations of the same data.

## 4. Django Application Structure

Django applications will represent logical business modules.

However, creating separate Django applications does not automatically establish proper module boundaries.

Each module must have clearly defined responsibilities and interaction points, consistent with ADR-001.

The project should avoid:

- Arbitrary cross-module database manipulation.
- Circular imports and dependencies.
- Business logic embedded in templates.
- Critical business rules implemented only in model signals.
- Views containing complex operational workflows.
- Unnecessary abstractions around Django's established capabilities.

## 5. Python Development Standards

The project will:

- Use a documented Python version compatible with the selected Django release.
- Use type hints where they improve clarity and maintainability.
- Follow consistent formatting and linting rules.
- Use dependency management with reproducible version constraints.
- Prefer well-maintained dependencies.
- Avoid introducing third-party packages when the Python standard library or Django already provides an adequate solution.

The exact supported Python and Django versions will be recorded in the project configuration and updated deliberately.

## 6. Testing Strategy

The technology choice must support several testing levels:

### Unit tests
Test domain rules, calculations, validation, and state transitions independently wherever practical.

### Application tests
Test complete business operations, including authorization and transaction boundaries.

### Integration tests
Test Django, PostgreSQL, persistence, and interactions between modules.

### Security tests
Test authentication, permissions, organization isolation, and attempts to manipulate requests to access unauthorized records.

Critical business rules must not depend exclusively on integration or browser tests.

## 7. Alternatives Considered

### A. FastAPI

Advantages:
- Modern API-oriented framework.
- Strong asynchronous capabilities.
- Flexible architecture.

Disadvantages:
- More application infrastructure and conventions would need to be assembled.
- More decisions would be required around administration, authentication, and other facilities already provided by Django.

Not selected because Siyana needs a complete business application rather than an API framework alone.

### B. Flask

Advantages:
- Lightweight.
- Flexible.
- Minimal framework assumptions.

Disadvantages:
- More infrastructure and architectural conventions would need to be selected and maintained.
- Greater risk of inconsistent implementation across modules.

Not selected because we prefer Django's established application infrastructure.

### C. Node.js and TypeScript

Advantages:
- Strong ecosystem for web development.
- TypeScript provides static typing.
- Good integration with browser-oriented development.

Disadvantages:
- Would require a different technology foundation from the previously selected Python direction.
- Django provides a particularly suitable integrated foundation for Siyana's initial administrative and operational application.

Not selected for the initial implementation.

### D. Java and Spring Boot

Advantages:
- Mature enterprise ecosystem.
- Strong typing.
- Extensive architectural and integration capabilities.

Disadvantages:
- Greater initial development complexity for the current team and prototype stage.
- More infrastructure than currently justified.

Not selected for the initial implementation.

### E. Python and Django

Selected because they provide a mature, integrated foundation with a relatively low initial development burden and a broad contributor ecosystem.

## 8. Consequences

### Positive

- Faster initial development.
- Mature authentication and security facilities.
- Established ORM and database integration.
- Integrated application infrastructure.
- Accessible contributor experience.
- Strong testing ecosystem.
- Suitable foundation for a modular monolith.

### Negative

- Django conventions may encourage framework coupling if boundaries are not enforced.
- Python is dynamically typed, requiring disciplined testing and optional static analysis.
- Some future equipment integrations may require specialized libraries or separate processes.
- Django's synchronous request model may influence certain long-running operations.

These limitations will be addressed through explicit application boundaries and appropriate integration mechanisms when needed.

## 9. Future Considerations

This decision does not require every future component to use Python.

For example, specialized equipment interfaces or performance-sensitive components may eventually use another language or run as separate processes.

Such additions must integrate through documented interfaces and must not unnecessarily complicate the core application.

A change to the primary application language or framework requires a separate architecture decision record.

## 10. Review Conditions

Revisit this decision if:

- Django becomes a significant obstacle to required functionality.
- Framework coupling makes domain logic difficult to maintain or test.
- Performance requirements cannot reasonably be met.
- A substantial change in project scope justifies another application foundation.
- The contributor ecosystem or long-term maintenance requirements change significantly.
