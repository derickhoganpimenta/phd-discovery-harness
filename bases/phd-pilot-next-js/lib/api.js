import { store } from "@/lib/store";
import {
  fail,
  json,
  pick,
  readBody,
  requireAdmin,
  requireStaff,
  requireUser,
} from "@/lib/http";

export async function dispatch(request, segments) {
  const method = request.method;
  const [resource, id, action] = segments;

  try {
    if (resource === "session" && !id) {
      if (method === "POST") {
        const body = await readBody(request);
        const user = store.authenticate(pick(body, "email"), pick(body, "password"));
        if (!user) return fail("Invalid email or password.", 401);
        const token = store.createSession(user);
        return json({ token, user: store.userJson(user) }, 200, { cookie: token });
      }
      if (method === "DELETE") {
        store.destroySession(request.cookies.get("PILOT_SESSION")?.value);
        return json({ ok: true }, 200, { clearCookie: true });
      }
      if (method === "GET") {
        const user = requireUser(request);
        return json({ user: store.userJson(user) });
      }
    }

    const user = requireUser(request);

    if (resource === "members" && !id && method === "GET") {
      requireStaff(user);
      const q = new URL(request.url).searchParams.get("q");
      const members = store.searchMembers(q);
      return json({ members: members.map((m) => store.memberJson(m)), count: members.length });
    }
    if (resource === "members" && !id && method === "POST") {
      requireStaff(user);
      const body = await readBody(request);
      const member = store.createMember(pick(body, "first_name"), pick(body, "last_name"), pick(body, "email"), pick(body, "phone"), pick(body, "status"));
      return json(store.memberJson(member), 201);
    }
    if (resource === "members" && id && !action) {
      const member = store.member(id);
      if (!member) return fail("Member not found", 404);
      if (method === "GET") {
        const mine = store.memberForUser(user);
        if (!(user.role === "member" && mine && mine.id === member.id)) {
          requireStaff(user);
        }
        return json(store.memberJson(member));
      }
      if (method === "PUT" || method === "PATCH") {
        requireStaff(user);
        const body = await readBody(request);
        return json(store.memberJson(store.updateMember(id, {
          first_name: pick(body, "first_name"),
          last_name: pick(body, "last_name"),
          email: pick(body, "email"),
          phone: pick(body, "phone"),
          status: pick(body, "status"),
        })));
      }
    }

    if (resource === "membership_plans" && method === "GET") {
      requireStaff(user);
      const plans = store.planList();
      return json({ membership_plans: plans.map((p) => store.planJson(p)), count: plans.length });
    }

    if (resource === "memberships" && !id && method === "GET") {
      requireStaff(user);
      const memberships = store.membershipList();
      return json({ memberships: memberships.map((m) => store.membershipJson(m)), count: memberships.length });
    }
    if (resource === "memberships" && !id && method === "POST") {
      requireAdmin(user);
      const body = await readBody(request);
      return json(store.membershipJson(store.createMembership(pick(body, "member_id"), pick(body, "membership_plan_id"), pick(body, "starts_on"))), 201);
    }
    if (resource === "memberships" && id) {
      requireStaff(user);
      const membership = store.membership(id);
      if (!membership) return fail("Membership not found", 404);
      if (method === "GET" && !action) return json(store.membershipJson(membership));
      if ((method === "POST" || method === "PATCH") && action === "suspend") {
        const body = await readBody(request);
        return json(store.membershipJson(store.suspendMembership(id, pick(body, "reason", "suspension_reason"))));
      }
      if ((method === "POST" || method === "PATCH") && action === "reactivate") {
        return json(store.membershipJson(store.reactivateMembership(id)));
      }
      if ((method === "POST" || method === "PATCH") && action === "cancel") {
        return json(store.membershipJson(store.cancelMembership(id)));
      }
    }

    if (resource === "class_sessions" && !id && method === "GET") {
      const sessions = store.classList();
      return json({ class_sessions: sessions.map((s) => store.classJson(s)), count: sessions.length });
    }
    if (resource === "class_sessions" && !id && method === "POST") {
      requireStaff(user);
      const body = await readBody(request);
      return json(store.classJson(store.createClass(pick(body, "title"), pick(body, "description"), pick(body, "starts_at"), pick(body, "ends_at"), pick(body, "capacity"))), 201);
    }
    if (resource === "class_sessions" && id) {
      const session = store.classSession(id);
      if (!session) return fail("Class session not found", 404);
      if (method === "GET" && !action) return json(store.classJson(session));
      requireStaff(user);
      if ((method === "PUT" || method === "PATCH") && !action) {
        const body = await readBody(request);
        return json(store.classJson(store.updateClass(id, {
          title: pick(body, "title"),
          description: pick(body, "description"),
          starts_at: pick(body, "starts_at"),
          ends_at: pick(body, "ends_at"),
          capacity: pick(body, "capacity"),
        })));
      }
      if ((method === "POST" || method === "PATCH") && action === "cancel") {
        const body = await readBody(request);
        const notify = pick(body, "notify_members") === "1" || pick(body, "notify_members") === true || pick(body, "notify_members") === "true";
        return json(store.classJson(store.cancelClass(id, pick(body, "cancellation_reason"), notify)));
      }
      if ((method === "POST" || method === "PATCH") && action === "complete") {
        return json(store.classJson(store.completeClass(id)));
      }
    }

    if (resource === "enrollments" && !id && method === "POST") {
      requireStaff(user);
      const body = await readBody(request);
      return json(store.enrollmentJson(store.createEnrollment(pick(body, "member_id"), pick(body, "class_session_id"))), 201);
    }
    if (resource === "enrollments" && id && (method === "DELETE" || method === "POST")) {
      requireStaff(user);
      return json(store.enrollmentJson(store.cancelEnrollment(id)));
    }

    if (resource === "notification_logs" && method === "GET") {
      requireAdmin(user);
      if (id) {
        const log = store.notificationLog(id);
        if (!log) return fail("Notification log not found", 404);
        return json(store.notificationJson(log));
      }
      const logs = store.notificationLogs();
      return json({ notification_logs: logs.map((l) => store.notificationJson(l)), count: logs.length });
    }

    if (resource === "users" && method === "GET") {
      requireAdmin(user);
      if (id) {
        const found = store.user(id);
        if (!found) return fail("User not found", 404);
        return json(store.userJson(found));
      }
      const users = store.userList();
      return json({ users: users.map((u) => store.userJson(u)), count: users.length });
    }

    return fail("Not found", 404);
  } catch (error) {
    return fail(error.message || "Request failed", error.status || 422);
  }
}
