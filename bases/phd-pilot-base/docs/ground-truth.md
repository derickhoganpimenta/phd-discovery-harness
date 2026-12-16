# Ground Truth — PhD Pilot Base

> **Researcher-only document**
>
> This document describes the intended domain model and behavior of the pilot system.
>
> It must not be provided to the AI agent during discovery experiments.

---

# 1. System Overview

`phd-pilot-base` is a controlled membership and class management system.

The system contains the following core domain entities:

```text
User
Member
MembershipPlan
Membership
ClassSession
Enrollment
NotificationLog
```

The objective of future experiments is to determine whether an authorized AI-driven agent can infer these entities and their operational behavior through interaction with the user interface.

---

# 2. Entity Model

## User

Represents an authenticated system user.

Attributes:

```text
name
email
role
```

Roles:

```text
admin
operator
member
```

---

## Member

Represents a person managed by the organization.

Attributes:

```text
first_name
last_name
email
phone
status
user_id (optional)
```

Status values:

```text
active
inactive
```

Relationships:

```text
Member
 ├── belongs to User (optional — login account)
 ├── has memberships
 └── has enrollments
```

Core operations:

```text
List
Search
View
Create
Update
```

---

## MembershipPlan

Represents a membership offering.

Attributes:

```text
name
description
monthly_price
active
```

Initial plans:

```text
Basic
Premium
Enterprise
```

Relationships:

```text
MembershipPlan
 └── has memberships
```

---

## Membership

Represents a member's membership relationship with a plan.

Attributes:

```text
member
membership_plan
status
starts_on
ends_on
suspension_reason
suspended_at
```

Status values:

```text
active
suspended
cancelled
```

State transitions:

```text
active
  |
  | suspend(reason)
  v
suspended
  |
  | reactivate
  v
active
```

Cancellation:

```text
active
    \
     \ cancel
      \
       v
    cancelled

suspended
    \
     \ cancel
      \
       v
    cancelled
```

Invalid transitions:

```text
cancelled -> active
cancelled -> suspended
cancelled -> reactivate
suspended -> suspend
active -> reactivate
```

Operations:

```text
View Membership
Suspend Membership
Reactivate Membership
Cancel Membership
```

Suspend membership parameters:

```text
reason: string
required: true
```

---

# 3. ClassSession

Represents a scheduled class or event.

Attributes:

```text
title
description
starts_at
ends_at
capacity
status
cancellation_reason
cancelled_at
```

Status values:

```text
scheduled
cancelled
completed
```

State transitions:

```text
scheduled
    |
    | cancel(reason)
    v
cancelled
```

And:

```text
scheduled
    |
    | complete
    v
completed
```

Invalid transitions:

```text
cancelled -> scheduled
completed -> scheduled
cancelled -> cancelled
completed -> cancelled
```

Core operations:

```text
List
View
Create
Update
Cancel
```

Cancel class parameters:

```text
cancellation_reason: string
required: true

notify_members: boolean
required: false
```

---

# 4. Enrollment

Represents a member's participation in a class.

Relationships:

```text
Enrollment
 ├── belongs to Member
 └── belongs to ClassSession
```

Attributes:

```text
status
enrolled_at
cancelled_at
```

Status values:

```text
active
cancelled
```

Core operations:

```text
Create Enrollment
Cancel Enrollment
```

Constraints:

```text
A member may not have more than one active enrollment
for the same class session.

A member may not be enrolled in a cancelled class.

Active enrollments must not exceed class capacity.

Cancelled enrollments do not consume capacity.
```

The same underlying enrollment operation may be discoverable through multiple UI paths.

---

# 5. NotificationLog

Represents an internal record of a notification.

This is an observable side effect.

Attributes:

```text
member
notification_type
subject
body
status
metadata
```

Status values:

```text
pending
sent
failed
```

---

# 6. Side Effect: Class Cancellation

When a scheduled class is cancelled, the user provides:

```text
Cancellation Reason
```

The cancellation flow may also include:

```text
Notify enrolled members?
```

If notification is enabled:

```text
ClassSession cancellation
        |
        v
Find active enrollments
        |
        v
For each enrolled member
        |
        v
Create NotificationLog
```

This creates a causal relationship:

```text
Cancel Class
+
notify_members = true
        |
        v
NotificationLog records created
```

This relationship is part of the ground truth.

---

# 7. Roles and Permissions

## Admin

Can access:

```text
Dashboard
Members
Memberships
Classes
Users
Notification Logs
```

Can execute all supported operations.

---

## Operator

Can access:

```text
Dashboard
Members
Memberships
Classes
```

Can execute:

```text
Create Member
Update Member

View Membership
Suspend Membership
Reactivate Membership
Cancel Membership

View Class
Create Enrollment
Cancel Enrollment
Cancel Class
Notify Enrolled Members
```

Cannot manage users.

---

## Member

Can access only information related to themselves.

Initial intended capabilities:

```text
View own profile
View own membership
View classes
View own enrollments
```

---

# 8. Ground Truth Operation Set

The initial normalized operation set is:

```text
member.list
member.search
member.view
member.create
member.update

membership.view
membership.suspend
membership.reactivate
membership.cancel

class_session.list
class_session.view
class_session.create
class_session.update
class_session.cancel

enrollment.create
enrollment.cancel

notification_log.list
```

Not every operation needs to be available to every role.

---

# 9. Expected Relationships

The expected relationship graph is:

```text
User
 |
 | authentication / role
 v

Member ------------------ Membership
   |                          |
   |                          |
   |                          v
   |                    MembershipPlan
   |
   |
   +---------------- Enrollment
                           |
                           |
                           v
                       ClassSession
                           |
                           |
                           v
                    NotificationLog
                         ^
                         |
                       Member
```

More explicitly:

```text
Member 1 --- N Membership

Membership N --- 1 MembershipPlan

Member 1 --- N Enrollment

ClassSession 1 --- N Enrollment

Member 1 --- N NotificationLog
```

---

# 10. Seed State Matrix

The seed data must ensure the agent can encounter the following states.

## Members

```text
active
inactive
```

## Memberships

```text
active
suspended
cancelled
```

## Class Sessions

```text
scheduled
completed
cancelled
```

## Enrollments

```text
active
cancelled
```

## Notification Logs

```text
sent or pending records related to a historical class cancellation
```

---

# 11. Evaluation Boundary

The following artifacts are considered valid evidence during future experiments:

```text
Rendered pages
Visible text
Form fields
Buttons
Menus
Dialog content
URLs
Navigation behavior
Observable state changes
Observable records created as side effects
```

The following must not be provided directly to the discovery agent:

```text
This document
Rails models
Database schema
Source code
Seed definitions
Internal tests
Official domain documentation
```

The agent's understanding must originate from authorized interaction with the running application.

---

# 12. Initial Research Question Supported by This Pilot

The first experimental question supported by this pilot is:

> Given authorized access to a web application, to what extent can an AI-driven agent infer the application's entities, operations, parameters, state transitions and observable side effects through interaction with its user interface?

Subsequent experiments may investigate:

```text
Operational model construction

Cross-navigation semantic equivalence

API specification synthesis

Executable API generation

Validation of generated interfaces

Generalization across applications and technology stacks
```

---

# 13. Ground Truth Versioning

This document should be versioned.

Initial version:

```text
Ground Truth Version: 1.1
Date: 2025-08-22
Changed entities: Member (optional user_id link to User)
```

Whenever the pilot system changes materially, update:

```text
Version
Date
Changed entities
Changed operations
Changed constraints
```

Future experiments must record which ground truth version was used.

---

# 14. Version 1 Benchmark Summary

The pilot benchmark should contain approximately:

```text
7 core entity types
15+ normalized operations
multiple user roles
4+ state machines or state-dependent entities
cross-navigation operations
observable side effects
deterministic seed data
```

This is intentionally small enough for detailed analysis while being sufficiently complex to prevent the experiment from being reduced to simple CRUD extraction.
