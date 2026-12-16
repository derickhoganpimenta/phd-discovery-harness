# PhD Pilot Java Applet

A controlled membership and class management **Java applet** target, with the same domain as [`phd-pilot-base`](../phd-pilot-base), used to test discovery against a legacy embedded UI.

> **This is an experimental local environment.** Do not deploy to production. Seeded credentials are intentionally predictable.

Modern browsers cannot run NPAPI applets. This portal therefore uses the enterprise pattern the discovery harness is designed for:

1. An HTML host (login, navigation, tables/forms) so Playwright can authenticate and follow routes
2. A `<applet>` / `application/x-java-applet` embed (Swing `JApplet` JAR compiled with Java 8)
3. A JSON HTTP backend at `/api/*` that the applet and the host page both call

The harness classifies the UI as **legacy embedded** and infers operations from captured JSON traffic. Playwright cannot click inside the native applet; discovery does not depend on that.

## Quick start

```bash
cd phd-pilot-java-applet
docker compose up --build
```

Open [http://localhost:3002](http://localhost:3002)

## Seeded credentials

| Role     | Email                 | Password     |
|----------|-----------------------|--------------|
| Admin    | admin@pilot.local     | password123  |
| Operator | operator@pilot.local  | password123  |
| Member   | member1@pilot.local   | password123  |

The member account is linked to **Alice Johnson**.

Data lives in memory and is reseeded on every container restart.

## Docker commands

```bash
docker compose up --build
docker compose down
curl -s http://localhost:3002/up
```

## Discovery harness

Register this portal in [`phd-discovery-harness`](../phd-discovery-harness):

| Field | Value |
|-------|--------|
| URL | `http://host.docker.internal:3002` |
| UI surface | **Legacy embedded** |
| Login email | `operator@pilot.local` (or `admin@pilot.local` to include notification logs) |
| Login password | `password123` |
| Login page URL | `http://host.docker.internal:3002/session/new` |
| Context prompt | `Java applet membership and class management portal` |

Use **admin** if the experiment needs `/notification_logs` (operator cannot access that screen, same as `phd-pilot-base`).

## Application overview

Same capabilities as the Rails pilot:

- Authentication with admin, operator, and member roles
- Member management with search
- Membership plans and state transitions (suspend, reactivate, cancel)
- Class sessions with enrollment and cancellation
- Notification logs as observable side effects when a class is cancelled with notify-members

There is **no official public API** for the experimental agent. JSON endpoints exist only as the applet’s private backend — the same pattern used by legacy enterprise applets.

## Routes the harness follows

HTML host (Playwright):

- `/session/new` — login (`email`, `password`)
- `/members`, `/members/new`, `/members/{id}`
- `/memberships`, `/memberships/{id}/suspend`
- `/class_sessions`, `/class_sessions/{id}/cancel`
- `/notification_logs` (admin)
- `/users` (admin)
- `/profile` (member role)

JSON backend (network capture / applet):

- `GET/POST /api/members`
- `GET/POST /api/memberships/{id}/suspend|reactivate|cancel`
- `GET/POST /api/class_sessions/{id}/cancel` (`cancellation_reason`, `notify_members`)
- `POST /api/enrollments`
- `GET /api/notification_logs`

## Technology stack

- Java 8 Swing applet (`JApplet`)
- Java 17 embedded HTTP server (`com.sun.net.httpserver`)
- In-memory seeded store (no PostgreSQL)
- Docker & Docker Compose

## License

Research project — see repository for details.
