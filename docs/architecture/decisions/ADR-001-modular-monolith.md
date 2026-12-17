# ADR-001: Modular Monolith Architecture

- **Status:** Accepted
- **Date:** 2026-12-16
- **Decision owners:** Siyana project maintainers

## 1. Context

Siyana is an open-source repair operations platform initially focused on smartphone repair businesses.

The system must support multiple organizations and branches, enforce strict data isolation, and manage interconnected business workflows such as customer intake, device inspection, quotations, repair execution, inventory, quality control, and warranty claims.

The architecture must also remain maintainable for a relatively small initial development team while allowing the project to grow.

We need an architecture that provides clear internal boundaries without introducing unnecessary deployment and operational complexity.

## 2. Decision

Siyana will initially use a **modular monolith architecture**.

The application will:

1. Run as one deployable application.
2. Use one primary PostgreSQL database.
3. Organize business capabilities into logically independent modules.
4. Enforce business rules within application and domain layers.
5. Define explicit interfaces for communication between modules.
6. Avoid unnecessary dependencies and circular relationships between modules.

Modules will initially be implemented within one Django project.

## 3. Initial Module Boundaries

The initial logical boundaries are:

- Organizations and Branches
- Identity and Access Control
- Customers
- Devices
- Repair Orders
- Inspection and Diagnostics
- Quotations and Customer Authorization
- Repair Procedures and Execution
- Inventory
- Quality Control
- Device Custody and Transfers
- Warranty and Incidents
- Audit
- Reporting and Analytics

These boundaries describe business responsibilities, not a requirement to create every module immediately.

Modules will be introduced as their functionality becomes necessary.

## 4. Architectural Layers

Each module should follow the project's architectural separation:

- **Presentation:** Django views, templates, HTMX interactions, and API endpoints.
- **Application:** Use cases, orchestration, authorization checks, and transactions.
- **Domain:** Business entities, rules, state transitions, and invariants.
- **Infrastructure:** Database access, file storage, external integrations, and background processing.

The degree of separation should remain practical. We will avoid introducing abstractions that do not solve a demonstrated problem.

## 5. Module Interaction

Modules must not bypass another module's business rules by directly manipulating its internal implementation.

Where one module needs another module's capabilities, interaction should occur through explicit application-level interfaces or services.

Cross-module operations involving multiple records must preserve database transactional integrity.

Circular dependencies should be avoided.

## 6. Alternatives Considered

### A. Monolithic application without explicit module boundaries

Rejected because business responsibilities could become increasingly intertwined, making future maintenance and extension difficult.

### B. Microservices

Rejected for the initial product because they introduce additional deployment, communication, monitoring, security, and data-consistency complexity.

The current scale and development stage do not justify those costs.

### C. Modular monolith

Selected because it combines straightforward deployment with clear internal business boundaries and leaves room for future architectural evolution.

## 7. Consequences

### Positive

- One application to develop, test, deploy, and maintain.
- Simpler initial infrastructure.
- Easier transactional consistency across repair workflows.
- Clearer ownership of business responsibilities.
- Easier onboarding for contributors.
- Potential to extract independently deployable services later if justified.

### Negative

- Modules still share a runtime and database.
- Poorly enforced boundaries could gradually produce a tightly coupled application.
- Independent module deployment and scaling are not initially available.

## 8. Future Evolution

A module may be extracted into a separate service only when there is a demonstrated technical or organizational need.

Potential reasons include:

- Independent scaling requirements.
- Independent deployment requirements.
- Distinct availability or performance requirements.
- A sufficiently independent development team.
- Integration constraints that justify service separation.

Such a change requires a separate architecture decision record.

## 9. Review Conditions

Revisit this decision if:

- Module boundaries become difficult to enforce.
- Cross-module dependencies become increasingly complex.
- Independent deployment becomes a genuine requirement.
- Operational scaling requirements justify service separation.
