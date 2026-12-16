# Ground Truth — PhD Pilot Java Applet

> **Researcher-only document**
>
> Same domain model as `phd-pilot-base`. Do not provide this document to the discovery agent.

Ground Truth Version: 1.0  
Date: 2026-08-26  
Source: phd-pilot-base ground truth 1.1, Java applet target

The entity model, operations, roles, seed matrix, and class-cancellation side effect are identical to [phd-pilot-base/docs/ground-truth.md](../../phd-pilot-base/docs/ground-truth.md).

## Target-specific notes

- UI surface: legacy Java applet embedded in an HTML host
- Private backend prefix: `/api`
- Login page: `/session/new`
- In-memory store; restart reseeds
- Operator cannot list users or notification logs; admin can

## Normalized operations

```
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
