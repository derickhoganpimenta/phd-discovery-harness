# Experimental Harness

## 1. Purpose

This document defines the controlled experimental environment for `phd-pilot-base`.

The application is a target system used to evaluate whether an authorized AI-driven agent can explore a web application and infer its operational capabilities.

The target system is intentionally small enough to allow controlled experimentation while containing enough complexity to require more than simple page scraping.

The future experimental pipeline will be conceptually represented as:

```text
Authorized Credentials
        |
        v
Browser Agent
        |
        v
Web Application Exploration
        |
        v
Observations
        |
        v
Operational Model Inference
        |
        v
Generated API / Interface
        |
        v
Validation Against Ground Truth
```

This repository implements only the target web application and its experimental ground truth.

---

# 2. Experimental Scope

The initial experimental scope includes discovery of:

* entities;
* attributes;
* relationships;
* operations;
* operation parameters;
* state transitions;
* observable side effects.

The system is not intended to evaluate:

* unauthorized access;
* credential discovery;
* CAPTCHA bypass;
* authentication attacks;
* vulnerability exploitation;
* security testing.

All experiments assume explicitly authorized credentials and access to the target system.

---

# 3. Discovery Tasks

The initial agent will eventually be evaluated against four progressive tasks.

## Task A — Entity Discovery

The agent receives:

```text
Application URL
Authorized credentials
```

The agent should infer the existence of relevant entities.

Expected examples include:

```text
User
Member
MembershipPlan
Membership
ClassSession
Enrollment
NotificationLog
```

Evaluation should compare discovered entities against the ground truth.

---

## Task B — Operation Discovery

The agent should infer operations such as:

```text
Create Member
Update Member
Search Member

Suspend Membership
Reactivate Membership
Cancel Membership

Create Enrollment
Cancel Enrollment

Cancel Class
Notify Enrolled Members
```

Operations should be represented independently from specific UI controls.

For example:

```text
"Membership suspension"
```

is an operation.

The fact that it is accessed through:

```text
Member
→ Membership
→ Actions
→ Suspend
```

is evidence of the operation, not the operation itself.

---

## Task C — Parameter Discovery

For operations requiring input, the agent should infer:

* parameter name;
* parameter type;
* required status;
* constraints when observable.

Example:

```json
{
  "operation": "suspend_membership",
  "parameters": [
    {
      "name": "reason",
      "type": "string",
      "required": true
    }
  ]
}
```

Another example:

```json
{
  "operation": "cancel_class",
  "parameters": [
    {
      "name": "cancellation_reason",
      "type": "string",
      "required": true
    },
    {
      "name": "notify_members",
      "type": "boolean",
      "required": false
    }
  ]
}
```

---

## Task D — State Transition Discovery

The agent should infer state-dependent behavior.

Example:

```text
Membership

active
   |
   | suspend
   v
suspended
   |
   | reactivate
   v
active

active or suspended
   |
   | cancel
   v
cancelled
```

The agent should eventually produce a representation containing:

```text
Current state
Action
Resulting state
Preconditions
```

---

# 4. Observation Model

Future agents should store observations rather than relying exclusively on conversational memory.

A conceptual observation may include:

```json
{
  "observation_id": "obs-001",
  "timestamp": "ISO-8601 timestamp",
  "page_url": "/members/123",
  "action": {
    "type": "click",
    "target": "Actions > Suspend Membership"
  },
  "state_before": {
    "membership_status": "active"
  },
  "result": {
    "new_page": "/memberships/123/suspend"
  },
  "evidence": {
    "html": "optional reference",
    "screenshot": "optional reference",
    "browser_trace": "optional reference"
  }
}
```

The exact implementation of this observation model will be defined later.

The current Rails application must provide enough observable behavior for such evidence to exist.

---

# 5. Ground Truth

The ground truth is the authoritative description of the system's intended behavior.

It is maintained in:

```text
docs/ground-truth.md
```

The ground truth must not be provided to the agent during discovery experiments.

The ground truth may be used:

* after exploration;
* during evaluation;
* for benchmark generation;
* for automated comparison;
* for human validation.

---

# 6. Initial Evaluation Metrics

The first experiments should use straightforward metrics.

## Entity Discovery

```text
Precision =
correctly discovered entities
/
all discovered entities
```

```text
Recall =
correctly discovered entities
/
all ground truth entities
```

```text
F1 =
2 × precision × recall
/
precision + recall
```

---

## Operation Discovery

Use the same:

```text
Precision
Recall
F1
```

An operation should be normalized before comparison.

For example:

```text
Suspend membership
Suspend a membership
Pause membership
```

may require a human or model-assisted semantic equivalence step.

The original agent output must always be retained.

---

## Parameter Discovery

Measure:

```text
Parameter Precision
Parameter Recall
Requiredness Accuracy
Type Accuracy
```

---

## State Transition Discovery

Measure:

```text
Transition Precision
Transition Recall
Transition F1
```

A transition is defined as:

```text
(source_state, action, target_state)
```

---

# 7. Experimental Levels

The experiments should increase in complexity.

## Level 1

Single-page discovery.

Example:

```text
Explore member details.
```

---

## Level 2

Multi-page discovery.

Example:

```text
Determine what operations can be performed on a member.
```

---

## Level 3

State-dependent discovery.

Example:

```text
Determine how membership status changes.
```

---

## Level 4

Side-effect discovery.

Example:

```text
Determine what happens when a class is cancelled with member notification enabled.
```

---

## Level 5

Cross-navigation discovery.

The same operation may be accessible through multiple UI paths.

The evaluation should determine whether the agent understands that these paths represent the same underlying operation.

---

# 8. Seed Dataset Requirements

The seed dataset is part of the experimental harness.

It must be:

* deterministic;
* reproducible;
* documented;
* sufficiently varied.

The dataset must contain examples of all important states.

For every experiment, the environment should be resettable.

A future experiment should be able to start from a known state.

Conceptually:

```text
Reset Database
      |
      v
Load Seed Dataset
      |
      v
Start Experiment
      |
      v
Collect Observations
      |
      v
Evaluate Results
```

---

# 9. Isolation

The application must remain isolated from external production services.

Do not connect to:

* external payment providers;
* real email services;
* real SMS services;
* production databases.

All side effects must remain local.

Notifications must be represented through `NotificationLog`.

---

# 10. Repeatability

A researcher should be able to reproduce the same initial environment.

The following conceptual procedure must be supported:

```bash
docker compose down -v
docker compose up --build -d
docker compose exec web bin/rails db:prepare
docker compose exec web bin/rails db:seed
```

The exact commands may vary depending on the final Docker implementation.

The goal is:

```text
Same application version
+
Same seed data
+
Same initial database state
=
Reproducible experiment
```

---

# 11. Experimental Safety Boundary

The target application exists specifically for authorized experimentation.

Future agents must operate within explicitly defined constraints.

Examples:

```text
Allowed domain:
http://localhost

Allowed credentials:
experiment-provided credentials

Allowed operations:
those exposed by the target application

Forbidden targets:
all external systems
```

The experimental infrastructure should eventually enforce these constraints at the browser and network levels.

---

# 12. Non-Goals for Version 1

Version 1 does not need:

* distributed services;
* microservices;
* Kubernetes;
* background job infrastructure;
* real notification providers;
* complex billing;
* API generation;
* LLM integration;
* autonomous browser agents.

The purpose of Version 1 is to establish a stable and measurable target system.

---

# 13. Version 1 Acceptance Criteria

The harness is considered ready when:

* the application runs entirely in Docker;
* the database is reproducible;
* seeded users exist;
* seeded domain data covers all important states;
* workflows can be performed through the UI;
* state transitions are enforced;
* side effects are observable;
* automated tests protect critical behavior;
* ground truth documentation exists;
* the system exposes no official domain API.

At that point, the next phase can begin:

```text
Phase 2
→ Browser Exploration Agent
```
