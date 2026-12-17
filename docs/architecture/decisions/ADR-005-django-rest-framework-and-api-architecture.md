# ADR-005: Django REST Framework and API Architecture

- **Status:** Accepted
- **Date:** 2026-12-17
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana requires a well-defined API to expose its business capabilities to authorized clients.

Although the initial web interface will use Django Templates and HTMX, the platform is expected to support future integrations, including:

- Mobile applications.
- External business systems.
- Equipment integrations.
- Authorized third-party applications.
- Potentially other Siyana interfaces.

The API must provide consistent access to application capabilities without duplicating business rules or weakening authorization.

## 2. Decision

Siyana will use **Django REST Framework (DRF)** as its initial API framework.

The API will:

- Expose versioned HTTP endpoints.
- Use JSON for its primary request and response representation.
- Follow consistent resource and endpoint conventions.
- Reuse application services and domain rules.
- Enforce authorization and organization isolation on the server.
- Provide an OpenAPI specification.

The initial API namespace will be:

`/api/v1/`

## 3. Architectural principles

### 3.1 Shared business logic

The API must not contain an independent implementation of business rules.

API views, serializers, and permission classes will coordinate requests and responses while delegating business operations to the appropriate application services.

The Django web interface must use the same application services.

This ensures that an operation has consistent business behaviour regardless of the client initiating it.

### 3.2 Separation of responsibilities

The initial API architecture will distinguish:

- **API views:** HTTP request handling and response coordination.
- **Serializers:** Input validation, deserialization, and response representation.
- **Permission classes:** Authentication and access-control enforcement.
- **Application services:** Execution of business operations and use-case coordination.
- **Domain layer:** Business rules, invariants, and state transitions.
- **Infrastructure:** Database access and external integrations.

DRF components must not become the primary location for domain logic.

### 3.3 Resource conventions

API endpoints should use consistent resource-oriented naming.

Examples include:

- `/api/v1/organizations/`
- `/api/v1/branches/`
- `/api/v1/customers/`
- `/api/v1/devices/`
- `/api/v1/repair-orders/`
- `/api/v1/repair-tasks/`

The actual endpoint structure will be established as modules are implemented.

Operations that represent business actions may use explicitly designed action endpoints where ordinary resource operations are insufficient.

### 3.4 Versioning

The API will use explicit URL-based versioning, initially `/api/v1/`.

Breaking changes should be introduced through an appropriately managed version transition rather than silently changing established contracts.

Backward-compatible additions should be preferred where practical.

### 3.5 Authentication

The initial browser-based interface will use Django's session authentication.

API authentication for non-browser clients will be selected according to actual integration requirements.

Potential mechanisms include token-based authentication and other appropriately secured authentication protocols.

No authentication mechanism should be introduced merely for speculative future requirements.

Credentials and authentication tokens must be protected, and authentication failures must not disclose sensitive information.

### 3.6 Authorization and organization isolation

Every API endpoint that accesses organization-owned information must enforce the relevant organization and branch access rules.

Controls must include:

- Authentication.
- Organization membership validation.
- Branch-level authorization where applicable.
- Object-level permission checks.
- Validation of related records.
- Protection against manipulated identifiers and cross-organization references.

Frontend restrictions and client-provided organization identifiers must never be trusted as authorization controls.

### 3.7 Validation and errors

The API must validate incoming data on the server.

Serializers will handle API input and output validation, while application services and domain rules remain responsible for business validity.

Responses should follow consistent conventions for:

- Successful operations.
- Validation errors.
- Authentication failures.
- Permission failures.
- Missing resources.
- Invalid state transitions.
- Unexpected server errors.

Error responses must not expose stack traces, credentials, internal secrets, or unnecessary sensitive information.

### 3.8 Pagination and filtering

Collection endpoints should support consistent pagination.

Filtering, searching, and ordering should be introduced where justified by the resource and its operational use cases.

These capabilities must respect organization and branch access restrictions.

### 3.9 API documentation

Siyana will maintain an OpenAPI specification describing its API contracts.

Documentation should cover:

- Endpoints and HTTP methods.
- Request and response schemas.
- Authentication requirements.
- Permission expectations.
- Validation errors.
- Versioning.
- Relevant examples.

The specification should be generated from or kept consistent with the implemented API.

## 4. Relationship with the web interface

The initial Django Templates and HTMX interface does not need to consume the REST API for its own backend operations.

Both interfaces may invoke the same application services.

This avoids unnecessary internal HTTP requests and prevents business rules from being duplicated.

The REST API remains an independently usable interface for authorized external clients.

## 5. Testing principles

API tests must cover:

- Successful requests.
- Invalid input.
- Authentication requirements.
- Organization isolation.
- Branch-level permissions.
- Object-level authorization.
- Cross-organization identifier manipulation.
- Invalid business state transitions.
- Consistency between API and web application behaviour where applicable.
- API response contracts.

Security-related tests must not be limited to checking whether endpoints require login.

## 6. Alternatives considered

### Django built-in views without DRF

Advantages:
- Fewer dependencies.
- Direct integration with Django.
- Suitable for ordinary server-rendered pages.

Disadvantages:
- Requires additional work to establish consistent API conventions.
- Less comprehensive API-specific infrastructure.
- Less convenient for maintaining a structured API as integrations grow.

Decision: Django views remain appropriate for the web interface, but DRF is selected for the API.

### FastAPI

Advantages:
- Modern API-focused framework.
- Strong typing and API schema capabilities.
- Suitable for independent API services.

Disadvantages:
- Introduces another framework alongside Django.
- Creates additional integration and architectural complexity.
- Does not provide sufficient advantages to justify a separate API framework for the initial modular monolith.

Decision: Not selected.

### Custom API implementation

Advantages:
- Complete control over request handling and response formats.

Disadvantages:
- Duplicates capabilities already provided by mature frameworks.
- Increases maintenance and security responsibilities.

Decision: Not selected.

## 7. Consequences

### Positive consequences

- A consistent API architecture.
- Reusable application services.
- Clear separation between HTTP handling and business logic.
- A foundation for future integrations.
- Structured validation and permission mechanisms.
- Versioned API contracts.
- Maintainable API documentation.

### Trade-offs

- An additional framework and dependency.
- Developers must understand DRF's request, serializer, permission, and view abstractions.
- API contracts require deliberate maintenance.
- Authentication for external clients will require a separate security decision.

## 8. Scope boundaries

This decision does not establish:

- A specific token or OAuth authentication implementation.
- A public, unrestricted API.
- API rate limits and quotas.
- A complete third-party developer platform.
- Webhook infrastructure.
- A permanent API versioning policy beyond the initial version.
- A requirement that every internal operation have a public API endpoint.

These matters will be evaluated as their requirements become clear.

## 9. Review conditions

This decision should be reconsidered if:

- DRF becomes unsuitable for demonstrated API requirements.
- A separate API service becomes justified by operational or architectural needs.
- Integration requirements demand a different authentication architecture.
- API performance or scalability requirements justify a different approach.

## 10. References

- ADR-001: Modular Monolith.
- ADR-002: Python and Django.
- ADR-003: PostgreSQL Database.
- ADR-004: Django Templates and HTMX.
- Product Definition, Version 0.1.
- Technical Foundation Implementation Plan, Version 0.1.
