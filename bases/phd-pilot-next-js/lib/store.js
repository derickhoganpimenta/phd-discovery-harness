import crypto from "crypto";

function hash(password) {
  return crypto.createHash("sha256").update(String(password)).digest("hex");
}

function requireValue(condition, message) {
  if (!condition) {
    const error = new Error(message);
    error.status = 422;
    throw error;
  }
}

function requireFound(value, message) {
  requireValue(value, message);
  return value;
}

class Store {
  constructor() {
    this.sessions = new Map();
    this.seed();
  }

  seed() {
    this.users = new Map();
    this.members = new Map();
    this.plans = new Map();
    this.memberships = new Map();
    this.classes = new Map();
    this.enrollments = new Map();
    this.notifications = new Map();
    this.sessions.clear();
    this.userSeq = 1;
    this.memberSeq = 1;
    this.planSeq = 1;
    this.membershipSeq = 1;
    this.classSeq = 1;
    this.enrollmentSeq = 1;
    this.notificationSeq = 1;

    const password = hash("password123");
    const admin = this.addUser("Admin User", "admin@pilot.local", password, "admin");
    this.addUser("Operator User", "operator@pilot.local", password, "operator");
    const memberUser = this.addUser("Alice Johnson", "member1@pilot.local", password, "member");
    void admin;

    const basic = this.addPlan("Basic", "Access to standard classes and basic amenities.", 29.99, true);
    const premium = this.addPlan("Premium", "Priority booking and extended class access.", 59.99, true);
    const enterprise = this.addPlan("Enterprise", "Full access with dedicated support.", 99.99, true);

    const memberRows = [
      ["Alice", "Johnson", "alice.johnson@example.com", "555-0101", "active"],
      ["Bob", "Smith", "bob.smith@example.com", "555-0102", "active"],
      ["Carol", "Williams", "carol.williams@example.com", "555-0103", "active"],
      ["David", "Brown", "david.brown@example.com", "555-0104", "active"],
      ["Emma", "Davis", "emma.davis@example.com", "555-0105", "active"],
      ["Frank", "Miller", "frank.miller@example.com", "555-0106", "active"],
      ["Grace", "Wilson", "grace.wilson@example.com", "555-0107", "active"],
      ["Henry", "Moore", "henry.moore@example.com", "555-0108", "active"],
      ["Isabella", "Taylor", "isabella.taylor@example.com", "555-0109", "active"],
      ["Jack", "Anderson", "jack.anderson@example.com", "555-0110", "inactive"],
    ];
    const seeded = memberRows.map((row) => this.addMember(...row, null));
    const alice = seeded[0];
    alice.userId = memberUser.id;
    memberUser.memberId = alice.id;

    this.addMembership(alice.id, premium.id, "active", "2025-01-01", null, null, null);
    this.addMembership(seeded[1].id, basic.id, "active", "2025-02-01", null, null, null);
    this.addMembership(seeded[2].id, premium.id, "suspended", "2024-06-01", null, "Temporary financial hardship", "2025-03-15T10:00:00");
    this.addMembership(seeded[3].id, enterprise.id, "cancelled", "2024-01-01", "2024-12-31", null, null);
    this.addMembership(seeded[4].id, basic.id, "active", "2025-03-01", null, null, null);
    this.addMembership(seeded[5].id, premium.id, "active", "2025-04-01", null, null, null);
    this.addMembership(seeded[6].id, basic.id, "suspended", "2024-09-01", null, "Medical leave", "2025-02-01T09:00:00");
    this.addMembership(seeded[7].id, enterprise.id, "active", "2025-05-01", null, null, null);

    const yoga = this.addClass("Morning Yoga", "Gentle yoga session for all levels.", "2025-09-01T08:00:00", "2025-09-01T09:00:00", 15, "scheduled", null, null);
    const pilates = this.addClass("Pilates Fundamentals", "Core strength and flexibility training.", "2025-09-02T10:00:00", "2025-09-02T11:00:00", 12, "scheduled", null, null);
    const spin = this.addClass("Spin Class", "High-intensity cycling workout.", "2025-09-03T17:00:00", "2025-09-03T18:00:00", 3, "scheduled", null, null);
    const hiit = this.addClass("HIIT Training", "High-intensity interval training.", "2025-09-04T07:00:00", "2025-09-04T08:00:00", 20, "scheduled", null, null);
    const meditation = this.addClass("Meditation Workshop", "Guided meditation and mindfulness.", "2025-08-15T18:00:00", "2025-08-15T19:00:00", 10, "completed", null, null);
    const cancelled = this.addClass("Evening Stretch", "Relaxing stretch session.", "2025-07-20T19:00:00", "2025-07-20T20:00:00", 10, "cancelled", "Instructor unavailable", "2025-07-18T14:00:00");
    const strength = this.addClass("Strength Training", "Full body strength workout.", "2025-09-05T16:00:00", "2025-09-05T17:00:00", 8, "scheduled", null, null);
    const boxing = this.addClass("Boxing Basics", "Introductory boxing techniques.", "2025-09-06T11:00:00", "2025-09-06T12:00:00", 10, "scheduled", null, null);
    const dance = this.addClass("Dance Fitness", "Fun cardio dance workout.", "2025-08-10T10:00:00", "2025-08-10T11:00:00", 15, "completed", null, null);

    const enrolledAt = "2025-08-01T10:00:00";
    const pairs = [
      [alice, yoga], [seeded[1], yoga], [seeded[2], yoga],
      [seeded[4], pilates], [seeded[5], pilates],
      [alice, spin], [seeded[1], spin], [seeded[3], spin],
      [seeded[6], hiit], [seeded[7], hiit],
      [alice, strength], [seeded[1], boxing], [seeded[4], boxing],
      [seeded[5], dance], [alice, meditation],
    ];
    for (const [member, session] of pairs) {
      this.enroll(member.id, session.id, "active", enrolledAt, null);
    }
    this.enroll(seeded[8].id, yoga.id, "cancelled", "2025-07-25T09:00:00", "2025-07-28T11:00:00");
    this.enroll(seeded[3].id, cancelled.id, "cancelled", "2025-07-10T09:00:00", "2025-07-18T14:00:00");

    for (const member of [alice, seeded[1], seeded[3]]) {
      this.addNotification(member.id, "class_cancellation", "Class Cancelled: Evening Stretch",
        "The class \"Evening Stretch\" scheduled for July 20, 2025 19:00 has been cancelled. Reason: Instructor unavailable",
        "sent", { class_session_id: cancelled.id, cancellation_reason: "Instructor unavailable" });
    }
  }

  authenticate(email, password) {
    if (!email || !password) return null;
    const normalized = email.trim().toLowerCase();
    const hashed = hash(password);
    return [...this.users.values()].find((user) => user.email === normalized && user.passwordHash === hashed) || null;
  }

  createSession(user) {
    const token = crypto.randomBytes(16).toString("hex");
    this.sessions.set(token, user.id);
    return token;
  }

  destroySession(token) {
    if (token) this.sessions.delete(token);
  }

  userForSession(token) {
    if (!token) return null;
    const userId = this.sessions.get(token);
    return userId ? this.users.get(userId) : null;
  }

  searchMembers(query) {
    const all = [...this.members.values()].sort((a, b) => a.lastName.localeCompare(b.lastName) || a.firstName.localeCompare(b.firstName));
    if (!query || !query.trim()) return all;
    const term = query.trim().toLowerCase();
    return all.filter((m) => [m.firstName, m.lastName, m.email].some((v) => v.toLowerCase().includes(term)));
  }

  member(id) {
    return this.members.get(Number(id));
  }

  memberForUser(user) {
    if (!user) return null;
    if (user.memberId) return this.members.get(user.memberId);
    return [...this.members.values()].find((m) => m.userId === user.id) || null;
  }

  createMember(firstName, lastName, email, phone, status) {
    requireValue(firstName?.trim(), "First name is required");
    requireValue(lastName?.trim(), "Last name is required");
    requireValue(email?.trim(), "Email is required");
    requireValue(email.includes("@"), "Email is invalid");
    const normalized = email.trim().toLowerCase();
    requireValue([...this.members.values()].every((m) => m.email !== normalized), "Email has already been taken");
    const resolved = status?.trim() || "active";
    requireValue(resolved === "active" || resolved === "inactive", "Status is invalid");
    return this.addMember(firstName.trim(), lastName.trim(), normalized, phone?.trim() || null, resolved, null);
  }

  updateMember(id, fields) {
    const member = requireFound(this.member(id), "Member not found");
    if (fields.first_name != null) {
      requireValue(fields.first_name.trim(), "First name is required");
      member.firstName = fields.first_name.trim();
    }
    if (fields.last_name != null) {
      requireValue(fields.last_name.trim(), "Last name is required");
      member.lastName = fields.last_name.trim();
    }
    if (fields.email != null) {
      const normalized = fields.email.trim().toLowerCase();
      requireValue(normalized.includes("@"), "Email is invalid");
      requireValue([...this.members.values()].every((m) => m.id === member.id || m.email !== normalized), "Email has already been taken");
      member.email = normalized;
    }
    if (fields.phone != null) member.phone = fields.phone.trim() || null;
    if (fields.status != null) {
      requireValue(fields.status === "active" || fields.status === "inactive", "Status is invalid");
      member.status = fields.status;
    }
    return member;
  }

  membership(id) {
    return this.memberships.get(Number(id));
  }

  membershipList() {
    return [...this.memberships.values()].sort((a, b) => b.startsOn.localeCompare(a.startsOn));
  }

  membershipsFor(memberId) {
    return this.membershipList().filter((m) => m.memberId === Number(memberId));
  }

  createMembership(memberId, planId, startsOn) {
    requireFound(this.member(memberId), "Member not found");
    requireFound(this.plans.get(Number(planId)), "Membership plan not found");
    requireValue(startsOn, "Start date is required");
    return this.addMembership(Number(memberId), Number(planId), "active", startsOn, null, null, null);
  }

  suspendMembership(id, reason) {
    const membership = requireFound(this.membership(id), "Membership not found");
    requireValue(membership.status === "active", "Only active memberships can be suspended");
    requireValue(reason?.trim(), "Reason is required");
    membership.status = "suspended";
    membership.suspensionReason = reason.trim();
    membership.suspendedAt = new Date().toISOString().slice(0, 19);
    return membership;
  }

  reactivateMembership(id) {
    const membership = requireFound(this.membership(id), "Membership not found");
    requireValue(membership.status === "suspended", "Only suspended memberships can be reactivated");
    membership.status = "active";
    membership.suspensionReason = null;
    membership.suspendedAt = null;
    return membership;
  }

  cancelMembership(id) {
    const membership = requireFound(this.membership(id), "Membership not found");
    requireValue(membership.status !== "cancelled", "Membership is already cancelled");
    membership.status = "cancelled";
    membership.endsOn = new Date().toISOString().slice(0, 10);
    return membership;
  }

  classSession(id) {
    return this.classes.get(Number(id));
  }

  classList() {
    return [...this.classes.values()].sort((a, b) => b.startsAt.localeCompare(a.startsAt));
  }

  createClass(title, description, startsAt, endsAt, capacity) {
    requireValue(title?.trim(), "Title is required");
    requireValue(startsAt && endsAt, "Schedule is required");
    requireValue(endsAt > startsAt, "End time must be after start time");
    const cap = Number(capacity);
    requireValue(cap > 0, "Capacity must be positive");
    return this.addClass(title.trim(), description?.trim() || null, startsAt, endsAt, cap, "scheduled", null, null);
  }

  updateClass(id, fields) {
    const session = requireFound(this.classSession(id), "Class session not found");
    requireValue(session.status === "scheduled", "Only scheduled classes can be updated");
    if (fields.title != null) {
      requireValue(fields.title.trim(), "Title is required");
      session.title = fields.title.trim();
    }
    if (fields.description != null) session.description = fields.description.trim() || null;
    if (fields.starts_at != null) session.startsAt = fields.starts_at;
    if (fields.ends_at != null) session.endsAt = fields.ends_at;
    if (fields.capacity != null) {
      requireValue(Number(fields.capacity) > 0, "Capacity must be positive");
      session.capacity = Number(fields.capacity);
    }
    requireValue(session.endsAt > session.startsAt, "End time must be after start time");
    return session;
  }

  cancelClass(id, reason, notifyMembers) {
    const session = requireFound(this.classSession(id), "Class session not found");
    requireValue(session.status === "scheduled", "Only scheduled classes can be cancelled");
    requireValue(reason?.trim(), "Cancellation reason is required");
    session.status = "cancelled";
    session.cancellationReason = reason.trim();
    session.cancelledAt = new Date().toISOString().slice(0, 19);
    if (notifyMembers) {
      for (const enrollment of this.enrollments.values()) {
        if (enrollment.classSessionId === session.id && enrollment.status === "active") {
          const member = this.members.get(enrollment.memberId);
          this.addNotification(member.id, "class_cancellation", `Class Cancelled: ${session.title}`,
            `The class "${session.title}" scheduled for ${session.startsAt} has been cancelled. Reason: ${session.cancellationReason}`,
            "sent", { class_session_id: session.id, enrollment_id: enrollment.id, cancellation_reason: session.cancellationReason });
        }
      }
    }
    return session;
  }

  completeClass(id) {
    const session = requireFound(this.classSession(id), "Class session not found");
    requireValue(session.status === "scheduled", "Only scheduled classes can be completed");
    session.status = "completed";
    return session;
  }

  enrollment(id) {
    return this.enrollments.get(Number(id));
  }

  enrollmentsForMember(memberId) {
    return [...this.enrollments.values()].filter((e) => e.memberId === Number(memberId));
  }

  enrollmentsForClass(classId) {
    return [...this.enrollments.values()].filter((e) => e.classSessionId === Number(classId));
  }

  createEnrollment(memberId, classSessionId) {
    requireFound(this.member(memberId), "Member not found");
    const session = requireFound(this.classSession(classSessionId), "Class session not found");
    requireValue(session.status !== "cancelled", "Cannot enroll in a cancelled class");
    requireValue(!this.enrollmentsForClass(classSessionId).some((e) => e.memberId === Number(memberId) && e.status === "active"),
      "Member is already enrolled in this class");
    const active = this.enrollmentsForClass(classSessionId).filter((e) => e.status === "active").length;
    requireValue(active < session.capacity, "Class is at capacity");
    return this.enroll(Number(memberId), Number(classSessionId), "active", new Date().toISOString().slice(0, 19), null);
  }

  cancelEnrollment(id) {
    const enrollment = requireFound(this.enrollment(id), "Enrollment not found");
    requireValue(enrollment.status === "active", "Enrollment is already cancelled");
    enrollment.status = "cancelled";
    enrollment.cancelledAt = new Date().toISOString().slice(0, 19);
    return enrollment;
  }

  notificationLogs() {
    return [...this.notifications.values()].sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  }

  notificationLog(id) {
    return this.notifications.get(Number(id));
  }

  user(id) {
    return this.users.get(Number(id));
  }

  userList() {
    return [...this.users.values()];
  }

  planList() {
    return [...this.plans.values()];
  }

  dashboardCounts() {
    return {
      members: this.members.size,
      memberships: this.memberships.size,
      class_sessions: this.classes.size,
      enrollments: [...this.enrollments.values()].filter((e) => e.status === "active").length,
      notification_logs: this.notifications.size,
    };
  }

  memberJson(member) {
    return {
      id: member.id,
      first_name: member.firstName,
      last_name: member.lastName,
      name: `${member.firstName} ${member.lastName}`,
      email: member.email,
      phone: member.phone,
      status: member.status,
      user_id: member.userId,
    };
  }

  membershipJson(membership) {
    const member = this.members.get(membership.memberId);
    const plan = this.plans.get(membership.planId);
    return {
      id: membership.id,
      member_id: membership.memberId,
      membership_plan_id: membership.planId,
      status: membership.status,
      starts_on: membership.startsOn,
      ends_on: membership.endsOn,
      suspension_reason: membership.suspensionReason,
      suspended_at: membership.suspendedAt,
      member_name: member ? `${member.firstName} ${member.lastName}` : null,
      plan_name: plan ? plan.name : null,
    };
  }

  classJson(session) {
    return {
      id: session.id,
      title: session.title,
      description: session.description,
      starts_at: session.startsAt,
      ends_at: session.endsAt,
      capacity: session.capacity,
      status: session.status,
      cancellation_reason: session.cancellationReason,
      cancelled_at: session.cancelledAt,
      enrolled_count: this.enrollmentsForClass(session.id).filter((e) => e.status === "active").length,
    };
  }

  enrollmentJson(enrollment) {
    const member = this.members.get(enrollment.memberId);
    const session = this.classes.get(enrollment.classSessionId);
    return {
      id: enrollment.id,
      member_id: enrollment.memberId,
      class_session_id: enrollment.classSessionId,
      status: enrollment.status,
      enrolled_at: enrollment.enrolledAt,
      cancelled_at: enrollment.cancelledAt,
      member_name: member ? `${member.firstName} ${member.lastName}` : null,
      class_title: session ? session.title : null,
    };
  }

  notificationJson(log) {
    const member = this.members.get(log.memberId);
    return {
      id: log.id,
      member_id: log.memberId,
      notification_type: log.notificationType,
      subject: log.subject,
      body: log.body,
      status: log.status,
      metadata: log.metadata,
      created_at: log.createdAt,
      member_name: member ? `${member.firstName} ${member.lastName}` : null,
    };
  }

  userJson(user) {
    return { id: user.id, name: user.name, email: user.email, role: user.role, member_id: user.memberId };
  }

  planJson(plan) {
    return { id: plan.id, name: plan.name, description: plan.description, monthly_price: plan.monthlyPrice, active: plan.active };
  }

  addUser(name, email, passwordHash, role) {
    const user = { id: this.userSeq++, name, email, passwordHash, role, memberId: null };
    this.users.set(user.id, user);
    return user;
  }

  addMember(firstName, lastName, email, phone, status, userId) {
    const member = { id: this.memberSeq++, firstName, lastName, email, phone, status, userId };
    this.members.set(member.id, member);
    return member;
  }

  addPlan(name, description, monthlyPrice, active) {
    const plan = { id: this.planSeq++, name, description, monthlyPrice, active };
    this.plans.set(plan.id, plan);
    return plan;
  }

  addMembership(memberId, planId, status, startsOn, endsOn, suspensionReason, suspendedAt) {
    const membership = { id: this.membershipSeq++, memberId, planId, status, startsOn, endsOn, suspensionReason, suspendedAt };
    this.memberships.set(membership.id, membership);
    return membership;
  }

  addClass(title, description, startsAt, endsAt, capacity, status, cancellationReason, cancelledAt) {
    const session = { id: this.classSeq++, title, description, startsAt, endsAt, capacity, status, cancellationReason, cancelledAt };
    this.classes.set(session.id, session);
    return session;
  }

  enroll(memberId, classSessionId, status, enrolledAt, cancelledAt) {
    const enrollment = { id: this.enrollmentSeq++, memberId, classSessionId, status, enrolledAt, cancelledAt };
    this.enrollments.set(enrollment.id, enrollment);
    return enrollment;
  }

  addNotification(memberId, notificationType, subject, body, status, metadata) {
    const log = { id: this.notificationSeq++, memberId, notificationType, subject, body, status, metadata, createdAt: new Date().toISOString().slice(0, 19) };
    this.notifications.set(log.id, log);
    return log;
  }
}

const globalForStore = globalThis;
if (!globalForStore.__pilotStore) {
  globalForStore.__pilotStore = new Store();
}

export const store = globalForStore.__pilotStore;
export { hash };
