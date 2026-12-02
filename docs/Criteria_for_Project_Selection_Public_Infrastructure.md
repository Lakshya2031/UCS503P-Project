# Criteria for Project Selection

## Public Infrastructure Issue Resolution System

This document defines how the **Public Infrastructure Issue Resolution
System** satisfies the project-selection criteria for the software
engineering course. The project focuses on a practical municipal
problem: infrastructure complaints are often received through
disconnected channels, tracked manually, and passed between departments
without a consistent record of progress. The proposed system provides a
centralized, role-based workflow through which citizens can submit and
track complaints, municipal staff can review and assign work,
technicians can record repair progress, and inspectors can verify
completed work before closure.

The project is scoped as a feasible software-engineering application.
**AI-based classification, prediction, duplicate detection, and
automated repair verification are not part of the implementation.**
Complaint categorization, prioritization, assignment, inspection, and
closure are handled through defined user actions and workflow rules.

## Time-to-value

We **shall** deliver the system in small, usable increments so that the
core complaint-management workflow can be demonstrated and evaluated
early. The priority is to make the essential process work reliably
before adding optional enhancements.

Initially, the project can be approached as follows:

-   Deliver a working authentication and role-based dashboard increment.
-   Add complaint registration, description, category, location, and
    evidence submission.
-   Implement supervisor review, department/technician assignment, and
    complaint tracking.
-   Add technician progress updates, repair evidence, inspector review,
    rework, closure, and citizen feedback.
-   Validate each increment with focused tests and demonstrations.

A useful early milestone is a complete basic workflow: a citizen submits
a complaint, a supervisor assigns it, a technician records the repair,
and an inspector approves or requests rework. This gives stakeholders a
meaningful end-to-end result before optional reporting and interface
refinements are completed.

### CI/CD

The project benefits from frequent build, test, and delivery cycles.
Changes to authentication, permissions, complaint status transitions,
evidence handling, and role-specific dashboards can affect the complete
workflow; therefore, each increment should be checked before it is
integrated.

> To support short development iterations, the team should automate
> repeatable checks wherever practical. A lightweight CI pipeline can
> install dependencies, run automated tests, and verify that the
> application builds. Deployment automation can be added when the
> hosting environment and release process are stable.

The initial emphasis should be on:

-   Version control with a shared repository and controlled merges.
-   Repeatable dependency installation and application configuration.
-   Automated tests for core workflow rules and role permissions.
-   A build/test check on each proposed integration.
-   A documented deployment procedure and a smoke test after deployment.

The pipeline should remain proportionate to the semester project.
Automation is valuable when it reduces repeated manual work and gives
the team faster feedback; it should not become a separate research or
infrastructure project.

## Heuristics

### 1. Relevance

> **Contextual relevance:** The problem affects citizens and municipal
> personnel who need a dependable way to report, assign, repair, and
> track public infrastructure issues.

Infrastructure problems such as damaged roads, non-functional
streetlights, water-supply faults, drainage problems, and sanitation
issues are directly visible in everyday public spaces. A centralized
complaint workflow is relevant because it addresses the communication
and accountability gap between the person reporting an issue and the
staff responsible for resolving it.

The project has:

-   **Local relevance:** It addresses a recognizable
    civic-administration problem that can be understood in the local
    municipal context.
-   **Immediate applicability:** The workflow can be demonstrated using
    realistic complaint scenarios without requiring integration with an
    existing municipal ERP.
-   **Near-term impact:** Users can observe whether a complaint has been
    received, reviewed, assigned, worked on, inspected, and closed.
-   **Clear stakeholders:** Citizens, supervisors, technicians,
    inspectors, and system administrators each have defined
    responsibilities.

The first version concentrates on the complaint lifecycle rather than
attempting to replace every municipal service or administrative system.

### 2. Engine availability

This is a software-engineering project, not an AI research project. Its
core requirements can be implemented using mature, documented
web-development technologies and established software components.

The solution uses conventional application capabilities:

-   A web interface with dashboards appropriate to each user role.
-   A backend application exposing endpoints for authentication and
    complaint workflow operations.
-   A relational database for users, complaints, departments, work
    orders, evidence metadata, notifications, feedback, and status
    history.
-   Role-based access control to restrict actions according to the
    signed-in user's role.
-   File storage for complaint and repair evidence.
-   Mapping or geolocation support where available and appropriate for
    complaint location capture and display.

The project does not depend on developing a new classification
algorithm, training a machine-learning model, or conducting experimental
AI research. Complaint categories and priority are selected or reviewed
by authorized users. Supervisors make assignment decisions, and
inspectors make verification decisions.

**PS:** Research delays **shall not** be entertained. The team should
use established frameworks and libraries and focus its effort on
requirements, integration, workflow correctness, security, usability,
and testing.

### 3. Scalability

The system should be designed so that it can support more users,
complaints, departments, and service areas without requiring a complete
redesign.

Scalability is considered in the following contexts:

1.  **Scalable data and workflow:** Complaints, work orders, evidence,
    notifications, and status history should be stored as related
    records. New complaint categories and departments should be
    manageable without changing the fundamental complaint lifecycle.
2.  **Role and department expansion:** The role-based design should
    allow additional staff accounts and departments to be configured
    while preserving permission boundaries.
3.  **Operational deployability:** The application should be deployable
    on a conventional web-server and relational-database setup. The
    system should not depend on specialized hardware or a dedicated
    AI-computing environment.
4.  **Maintainability:** The application should keep authentication,
    complaint handling, assignment, repair tracking, inspection,
    notifications, and administration logically separated so that
    changes can be made without destabilizing unrelated modules.
5.  **Evidence and record growth:** Evidence files should be stored
    using an appropriate file-storage mechanism, while the database
    maintains the associated metadata and relationships.

The first release is intended for a bounded project demonstration.
Large-scale municipal deployment would require further load testing,
operational planning, security review, backups, and validation with the
relevant municipal organization.

### 4. Evaluation Criterion

> **Evaluation criterion:** How will we know the system works?

The project can be evaluated through observable workflow outcomes and
repeatable software tests. Evaluation should focus on whether users can
complete their assigned tasks and whether the application enforces the
required process correctly.

The principal evaluation criteria are:

-   **Complaint submission:** A citizen can submit a complaint with the
    required description and category, and the system stores it with a
    trackable identifier.
-   **Access control:** Each role can access only the pages and actions
    permitted to that role. Unauthorized workflow actions are rejected.
-   **Review and assignment:** A supervisor can review a complaint and
    assign it to an appropriate department or technician.
-   **Repair tracking:** A technician can view assigned work, update
    progress, and attach repair evidence.
-   **Inspection and rework:** An inspector can approve completed work
    or request rework. A complaint must not be closed before the
    required inspection approval.
-   **Status traceability:** Complaint status changes are recorded so
    that the sequence of workflow events can be reviewed.
-   **Citizen tracking and feedback:** A citizen can view the status of
    their own complaint and submit feedback when the workflow permits
    it.

Suggested measurable checks include:

-   All defined role-permission test cases pass.
-   All valid complaint lifecycle transitions pass their corresponding
    tests.
-   Invalid or unauthorized status transitions are rejected.
-   A complete end-to-end demonstration reaches closure only after
    inspector approval.
-   The application records the expected complaint, work-order,
    evidence, and status-history information for the test scenario.
-   Usability feedback is collected from representative users performing
    the main tasks.

Targets such as response time, maximum concurrent users, and maximum
evidence-file size should be finalized only after the hosting
environment and test conditions are defined. They should not be reported
as achieved without measurements.

### 5. Higher-order goal

Treat this as a secondary heuristic: a useful motivation for the
project, but not a substitute for a clear and testable engineering plan.

The higher-order goal is to support more transparent and accountable
handling of public infrastructure complaints. Better tracking can help
citizens understand the progress of their reports and help municipal
teams maintain a clearer record of responsibility and action.

This goal can be translated into practical outcomes:

1.  Improve visibility of complaint status for citizens.
2.  Make responsibility for review, assignment, repair, and inspection
    explicit.
3.  Maintain an auditable history of complaint status changes.
4.  Reduce dependence on disconnected registers, calls, and
    spreadsheets.
5.  Help administrators review complaint volumes and workflow progress
    through reports.

The system does not claim to guarantee faster municipal repairs or
improved infrastructure conditions by itself. Those outcomes also depend
on staffing, budgets, equipment, and municipal operating procedures. The
project contributes by organizing the information and workflow needed to
manage complaints more consistently.

## Conclusion

The Public Infrastructure Issue Resolution System meets the
project-selection criteria by addressing a recognizable civic problem
with a feasible, demonstrable software solution. Its time-to-value comes
from delivering the complaint lifecycle in small increments, supported
by repeatable build and test checks. Its relevance is grounded in the
needs of citizens and municipal staff; its core functionality can be
built using mature web, database, authentication, and file-storage
technologies; and its role-based, modular structure provides a path for
future growth.

The project will be evaluated through functional tests and end-to-end
workflow demonstrations, including access control, complaint assignment,
repair tracking, inspection, rework, closure, and status traceability.
The higher-order goal of improving transparency and accountability
supports the project rationale, while the implementation remains focused
on a manageable, non-AI software-engineering system.
