# ADR-004: Django Templates and HTMX

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana requires an interface for employees and managers to perform daily repair-centre operations.

The initial interface must support:

- Customer and device registration.
- Repair order creation and management.
- Device inspection and diagnosis.
- Quotations and customer approvals.
- Repair task assignment and execution.
- Quality-control records.
- Inventory-related operations as the platform develops.
- Branch and organization management.
- Operational reporting.

The interface must be responsive, maintainable, accessible, and practical for employees who may use desktop computers, tablets, or mobile devices.

The project is initially developed by a small team. Avoiding unnecessary frontend infrastructure and duplicated business logic is therefore important.

## 2. Decision

Siyana will use the following initial frontend architecture:

- **Django Templates** for server-rendered HTML.
- **HTMX** for dynamic interactions and partial page updates.
- **Bootstrap** as the initial CSS and responsive UI framework.
- Minimal JavaScript for interactions that cannot reasonably be implemented through HTML, Django, and HTMX.

The frontend will be part of the Django application rather than a separately deployed frontend application.

## 3. Reasons

### 3.1 Simplicity

Django Templates allow the application to generate HTML directly from backend views.

This avoids introducing a separate frontend build system, application runtime, and deployment pipeline at the beginning of development.

### 3.2 Dynamic interactions

HTMX allows individual portions of a page to be updated through HTTP requests without requiring a complete page reload.

This is useful for workflows such as:

- Updating repair task status.
- Loading inspection details.
- Displaying quotation information.
- Updating inventory availability.
- Refreshing operational dashboards.
- Submitting forms and displaying validation errors.

It provides useful interactivity without requiring a large JavaScript framework.

### 3.3 Maintainability

Keeping the initial frontend within Django reduces the number of independently maintained components.

Templates, views, forms, and backend application services can evolve together.

### 3.4 Security

The frontend must not be responsible for enforcing business permissions.

All sensitive operations must be validated on the server.

This includes:

- Organization isolation.
- Branch access.
- Role and permission checks.
- Customer authorization.
- Repair task state transitions.
- Repair execution permissions.
- Data validation.

HTMX requests must receive the same authorization and validation protections as ordinary HTTP requests.

### 3.5 Responsive design

Bootstrap provides a mature foundation for responsive layouts and common interface components.

The interface should be usable across desktop, tablet, and mobile screen sizes.

## 4. Implementation principles

The initial implementation will follow these principles:

1. Django Templates are the primary HTML rendering mechanism.
2. HTMX is used for targeted dynamic interactions.
3. Bootstrap provides the initial responsive styling system.
4. JavaScript should remain limited and purposeful.
5. Business rules must remain in backend application or domain layers.
6. Templates must not contain business decision logic.
7. Frontend visibility restrictions must never substitute for server-side authorization.
8. Forms must provide clear validation feedback.
9. Shared template components should be introduced where they improve consistency and maintainability.
10. Accessibility and responsive behaviour must be considered during implementation.
11. HTMX endpoints must follow predictable request and response conventions.
12. Security protections, including CSRF protection, must remain effective for both ordinary and HTMX requests.

## 5. API relationship

Siyana will also expose an API through Django REST Framework, as established in the broader technical architecture.

The initial web interface does not need to consume its own REST API for every interaction.

Django views and API endpoints may invoke the same application services and domain rules.

This avoids unnecessary internal HTTP requests while preserving a reusable API for:

- External integrations.
- Future mobile applications.
- Equipment integrations.
- Third-party extensions.
- Other authorized clients.

The API and web interface must not implement separate versions of the same business rules.

## 6. Alternatives considered

### React

Advantages:
- Rich interactive interface capabilities.
- Large ecosystem.
- Suitable for complex client-side applications.

Disadvantages:
- Additional frontend application architecture.
- More complex state management.
- Additional build and deployment considerations.
- Greater initial development overhead.

Decision: Not selected for the initial implementation.

### Vue.js

Advantages:
- Flexible progressive adoption.
- Good component-based architecture.
- Suitable for interactive applications.

Disadvantages:
- Introduces a separate frontend development model.
- Adds complexity that is not currently justified.

Decision: Not selected for the initial implementation.

### Angular

Advantages:
- Comprehensive frontend framework.
- Strong conventions for large frontend applications.

Disadvantages:
- Considerable initial framework and tooling overhead.
- Not justified by the initial product requirements.

Decision: Not selected for the initial implementation.

### Traditional Django Templates without HTMX

Advantages:
- Very simple architecture.
- Minimal client-side dependencies.

Disadvantages:
- Less convenient for dynamic workflows.
- More frequent full-page reloads.

Decision: Django Templates remain the foundation, with HTMX added for selected dynamic interactions.

## 7. Consequences

### Positive consequences

- One primary application architecture.
- Reduced initial development and deployment complexity.
- Direct integration with Django authentication and forms.
- Server-side control over business rules and permissions.
- Progressive enhancement through HTMX.
- A responsive UI foundation through Bootstrap.
- Reusable backend services for both web and API clients.

### Trade-offs

- Some complex interactions may require additional JavaScript.
- Highly interactive interfaces may eventually benefit from a dedicated frontend architecture.
- Developers must maintain clear boundaries between templates, views, application services, and domain logic.

## 8. Scope boundaries

This decision does not establish:

- A permanent prohibition on JavaScript frameworks.
- A native mobile application architecture.
- A complete visual design system.
- A final Bootstrap version.
- A frontend component library beyond the initial framework.
- A requirement that every page use HTMX.

Future changes should be driven by demonstrated product requirements rather than framework preference alone.

## 9. Review conditions

This decision should be reconsidered if:

- The interface requires substantially more complex client-side state management.
- User experience requirements cannot reasonably be met with the selected approach.
- Mobile or equipment interfaces require a different interaction model.
- Maintaining the current frontend architecture becomes demonstrably inefficient.

## 10. References

- ADR-001: Modular Monolith.
- ADR-002: Python and Django.
- ADR-003: PostgreSQL Database.
- Product Definition, Version 0.1.
- Technical Foundation Implementation Plan, Version 0.1.
