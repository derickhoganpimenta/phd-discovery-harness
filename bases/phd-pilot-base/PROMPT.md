# PhD Pilot Base — Initial Implementation Prompt

## Context

This repository is the initial experimental system for a PhD research project titled:

**Autonomous API Generation from Authorized Web Systems Using AI-Driven Agents**

The purpose of this application is not to become a production membership management platform.

This application will serve as a **controlled target web system** for experiments involving AI-driven agents that:

1. receive authorized credentials;
2. explore a web application through its user interface;
3. identify entities, relationships, operations and state transitions;
4. build an operational model of the system;
5. eventually generate a programmatic API based on the discovered capabilities.

Therefore, the application must behave like a small but realistic administrative web application.

The application itself must **not expose an API intended for the experimental agent to consume**.

The initial phase is focused exclusively on building the target web system.

---

# Primary Goal

Implement a small membership and class management portal with:

* authentication;
* multiple user roles;
* members;
* membership plans;
* memberships;
* classes;
* enrollments;
* class cancellation;
* membership suspension;
* realistic state transitions;
* confirmation dialogs;
* validation rules;
* seeded data;
* Docker-based local execution.

The UI should allow a human user or future browser agent to discover and execute these capabilities through normal web interaction.

Do not build a REST API or GraphQL API for these domain resources.

---

# Technology Constraints

Use the existing Rails application as the foundation.

Preferred stack:

* Ruby on Rails
* PostgreSQL
* Docker
* Docker Compose
* Rails migrations
* Rails seeds
* standard Rails conventions
* server-rendered HTML preferred
* Hotwire/Turbo may be used if already available
* minimal JavaScript

Do not introduce unnecessary frontend frameworks.

Do not add React, Vue, Angular or a separate frontend application.

The system should remain simple enough to understand and reproduce experimentally.

---

# Domain Model

Implement the following entities.

## User

Attributes:

* name
* email
* password_digest or the authentication mechanism required by the chosen authentication approach
* role

Roles:

* admin
* operator
* member

Behavior:

### admin

Can manage all resources.

### operator

Can:

* view members;
* create members;
* edit members;
* view memberships;
* suspend memberships;
* view classes;
* enroll members;
* cancel classes.

Cannot manage users.

### member

This role should initially have limited access.

A member can:

* view their own profile;
* view their own membership;
* view classes;
* view their own enrollments.

Do not overbuild the member area.

---

# Member

Attributes:

* first_name
* last_name
* email
* phone
* status

Status values:

* active
* inactive

Member requirements:

* email must be unique;
* first name is required;
* last name is required;
* status is required.

The UI should support:

* list members;
* search members by name or email;
* view a member;
* create a member;
* edit a member.

The member details page should expose related information through the UI, including:

* current membership;
* membership history if applicable;
* enrollments.

---

# MembershipPlan

Attributes:

* name
* description
* monthly_price
* active

Seed at least three plans:

* Basic
* Premium
* Enterprise

Do not hardcode business behavior into the view.

---

# Membership

A membership belongs to:

* a member;
* a membership plan.

Attributes:

* status
* starts_on
* ends_on
* suspension_reason
* suspended_at

Possible statuses:

* active
* suspended
* cancelled

Important state transitions:

```text
active
  |
  | suspend
  v
suspended
  |
  | reactivate
  v
active

active
  |
  | cancel
  v
cancelled
```

Business rules:

* only active memberships can be suspended;
* only suspended memberships can be reactivated;
* active or suspended memberships can be cancelled;
* cancelled memberships cannot be reactivated;
* suspending a membership requires a reason;
* state transitions must be validated at the model/service level, not only in the UI.

The UI should not expose all business rules in a single obvious place.

The user should discover the available actions by navigating the application.

For example:

Member details page
→ Membership section
→ Actions menu
→ Suspend Membership
→ Confirmation form/modal/page
→ Suspension reason
→ Confirm

Do not create hidden or deceptive functionality. The workflows should be discoverable, but not necessarily represented as simple CRUD buttons.

---

# ClassSession

Use `ClassSession` as the Ruby model name to avoid conflicts with Ruby's `Class`.

Attributes:

* title
* description
* starts_at
* ends_at
* capacity
* status
* cancellation_reason
* cancelled_at

Possible statuses:

* scheduled
* cancelled
* completed

Rules:

* capacity must be greater than zero;
* ends_at must be after starts_at;
* only scheduled classes can be cancelled;
* cancelling a class requires a cancellation reason;
* completed or cancelled classes cannot be cancelled again.

---

# Enrollment

An enrollment belongs to:

* a member;
* a class session.

Attributes:

* status
* enrolled_at
* cancelled_at

Possible statuses:

* active
* cancelled

Rules:

* a member cannot have duplicate active enrollments for the same class;
* a member cannot be enrolled in a cancelled class;
* enrollment should fail when class capacity is reached;
* cancelled enrollments should no longer count toward active capacity.

The UI should allow enrollment from more than one navigation path if reasonable.

For example:

Classes
→ Class details
→ Enroll Member

And:

Member
→ Enroll in Class

This is intentional. The future agent should encounter different UI paths that represent the same underlying capability.

---

# Notification Log

Do not implement real email or SMS delivery.

Instead, create a `NotificationLog` model.

Attributes:

* member
* notification_type
* subject
* body
* status
* metadata

Possible statuses:

* pending
* sent
* failed

When a class is cancelled, the user should be presented with an option:

```text
Notify enrolled members?
```

If confirmed, create `NotificationLog` records for active enrollments.

This should create an observable side effect in the system.

The future experimental agent should be able to discover that cancelling a class may result in related notification records.

---

# Authentication

Implement simple authentication.

Avoid unnecessary complexity.

Create seeded users:

```text
Admin:
email: admin@pilot.local
password: password123

Operator:
email: operator@pilot.local
password: password123

Member:
email: member1@pilot.local
password: password123
```

These credentials are intentionally predictable because this is a controlled experimental environment.

Clearly document them in the README.

Do not expose these credentials in a production-oriented way. Add a clear statement that this is an experimental local environment.

---

# User Interface

The interface should look like a small administrative portal.

Main navigation:

```text
Dashboard
Members
Memberships
Classes
```

Admin users may also see:

```text
Users
Notification Logs
```

The application should have:

* a dashboard with summary information;
* list pages;
* detail pages;
* forms;
* validation messages;
* confirmation flows;
* action menus where appropriate.

Avoid making every operation directly visible as a CRUD action.

Examples:

Instead of:

```text
Suspend Membership
Cancel Membership
Reactivate Membership
```

always appearing as buttons simultaneously, use an:

```text
Actions
```

menu whose available actions depend on the current state.

This is important because the future agent should need to inspect the current state and available UI controls.

---

# Seed Data

Create a realistic and deterministic seed dataset.

The dataset should contain at least:

* 1 admin;
* 1 operator;
* 10 members;
* 3 membership plans;
* memberships in different states;
* at least 8 class sessions;
* classes in different states;
* at least 15 enrollments;
* examples close to capacity;
* at least one cancelled enrollment;
* at least one cancelled class;
* notification logs related to a previously cancelled class.

Use predictable names and dates.

Suggested members:

```text
Alice Johnson
Bob Smith
Carol Williams
David Brown
Emma Davis
Frank Miller
Grace Wilson
Henry Moore
Isabella Taylor
Jack Anderson
```

The exact seed structure may vary, but it must intentionally cover:

* active memberships;
* suspended memberships;
* cancelled memberships;
* scheduled classes;
* completed classes;
* cancelled classes;
* active enrollments;
* cancelled enrollments;
* notification side effects.

The seed data must be idempotent.

Running:

```bash
bin/rails db:seed
```

multiple times should not create uncontrolled duplicates.

Prefer a reset-and-create strategy appropriate for a local experimental environment.

---

# Docker Requirements

Create a development Docker environment.

The application must run using:

```bash
docker compose up --build
```

Required services:

* web
* db

PostgreSQL must persist data using a Docker volume.

The web service should:

* install dependencies;
* wait for PostgreSQL;
* prepare the database;
* start Rails;
* be accessible from the host.

Use a setup that works reliably for local development.

Also provide commands for:

```bash
docker compose up --build

docker compose down

docker compose exec web bin/rails db:prepare

docker compose exec web bin/rails db:seed

docker compose exec web bundle exec rspec
```

If the Rails version requires adjustments, adapt the commands accordingly.

Do not assume the host has Ruby installed.

---

# Development Experience

Provide:

* `.env.example`
* `.gitignore` updates if necessary
* Dockerfile
* docker-compose.yml
* database configuration compatible with Docker
* clear README instructions

The project should be reproducible from:

```bash
git clone
cp .env.example .env
docker compose up --build
```

After setup, a researcher should be able to access the application locally.

---

# Testing

Add automated tests for the most important domain behavior.

At minimum, test:

1. membership suspension;
2. membership reactivation;
3. membership cancellation;
4. invalid state transitions;
5. class cancellation;
6. enrollment capacity;
7. duplicate active enrollment prevention;
8. notification log creation when a class is cancelled with notifications enabled.

Do not spend excessive time achieving complete coverage.

The purpose is to ensure that the ground truth behavior is stable.

---

# Experimental Constraints

This application will later be explored by an AI-driven browser agent.

Therefore:

1. Do not expose an official domain API.
2. Do not provide machine-readable descriptions of the domain model to the application.
3. Do not add OpenAPI specifications.
4. Do not add GraphQL.
5. Do not add developer documentation inside the application.
6. Do not add special hidden endpoints for the agent.
7. Do not add metadata specifically describing the domain relationships.

The agent should learn about the system through authorized interaction with the web application.

However, normal HTML semantics, labels, buttons, forms and accessibility attributes are allowed and encouraged.

Do not intentionally make the system hostile to automation.

This is an experiment in system understanding, not anti-bot research.

---

# Documentation

Create the following documentation:

```text
README.md
harness.md
docs/ground-truth.md
```

Important distinction:

* `README.md` explains how to run the system.
* `harness.md` explains the experimental environment and expected implementation behavior.
* `docs/ground-truth.md` documents the complete known domain model for researchers and evaluation.

The future AI agent must not receive `docs/ground-truth.md` as part of its context during discovery experiments.

---

# Implementation Strategy

Work incrementally.

Recommended order:

1. inspect the existing Rails project;
2. configure PostgreSQL;
3. configure Docker;
4. implement authentication;
5. implement domain models and migrations;
6. implement validations and state transitions;
7. implement seed data;
8. implement core UI;
9. implement notification side effects;
10. add tests;
11. complete documentation.

After each major step, run the relevant tests.

Do not rewrite unrelated existing project configuration unless necessary.

Before making major architectural decisions, prefer the existing conventions of this Rails project.

---

# Definition of Done

The implementation is complete when:

```bash
docker compose up --build
```

starts a functional system with PostgreSQL.

A researcher can log in using seeded credentials.

The following workflows work through the UI:

```text
Create member
Edit member
Search member

View membership
Suspend membership
Reactivate membership
Cancel membership

View class
Enroll member
Prevent enrollment when capacity is reached

Cancel class
Optionally notify enrolled members
Create notification logs
```

The seed dataset represents multiple entity states.

The important business rules have automated tests.

The application has no official API for the domain resources.

The project documentation explains how to run the experiment locally.

---

# Important Final Instruction

Do not attempt to implement the future AI exploration agent yet.

This repository currently represents the **target system under exploration**.

The agent, knowledge extraction pipeline, operational model and API synthesis system will be implemented separately after this pilot system is stable.
