package com.pilot.server;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.stream.Collectors;

/**
 * In-memory domain store matching phd-pilot-base seed data and rules.
 */
public final class Store {
    static final DateTimeFormatter ISO_DATE = DateTimeFormatter.ISO_LOCAL_DATE;
    static final DateTimeFormatter ISO_TIME = DateTimeFormatter.ISO_LOCAL_DATE_TIME;

    private final Map<Integer, User> users = new LinkedHashMap<>();
    private final Map<Integer, Member> members = new LinkedHashMap<>();
    private final Map<Integer, MembershipPlan> plans = new LinkedHashMap<>();
    private final Map<Integer, Membership> memberships = new LinkedHashMap<>();
    private final Map<Integer, ClassSession> classes = new LinkedHashMap<>();
    private final Map<Integer, Enrollment> enrollments = new LinkedHashMap<>();
    private final Map<Integer, NotificationLog> notifications = new LinkedHashMap<>();
    private final Map<String, Integer> sessions = new ConcurrentHashMap<>();

    private int userSeq = 1;
    private int memberSeq = 1;
    private int planSeq = 1;
    private int membershipSeq = 1;
    private int classSeq = 1;
    private int enrollmentSeq = 1;
    private int notificationSeq = 1;

    Store() {
        seed();
    }

    synchronized void seed() {
        users.clear();
        members.clear();
        plans.clear();
        memberships.clear();
        classes.clear();
        enrollments.clear();
        notifications.clear();
        sessions.clear();
        userSeq = memberSeq = planSeq = membershipSeq = classSeq = enrollmentSeq = notificationSeq = 1;

        String password = hash("password123");
        User admin = addUser("Admin User", "admin@pilot.local", password, "admin");
        addUser("Operator User", "operator@pilot.local", password, "operator");
        User memberUser = addUser("Alice Johnson", "member1@pilot.local", password, "member");
        Objects.requireNonNull(admin);

        MembershipPlan basic = addPlan("Basic", "Access to standard classes and basic amenities.", 29.99, true);
        MembershipPlan premium = addPlan("Premium", "Priority booking and extended class access.", 59.99, true);
        MembershipPlan enterprise = addPlan("Enterprise", "Full access with dedicated support.", 99.99, true);

        String[][] memberRows = {
            {"Alice", "Johnson", "alice.johnson@example.com", "555-0101", "active"},
            {"Bob", "Smith", "bob.smith@example.com", "555-0102", "active"},
            {"Carol", "Williams", "carol.williams@example.com", "555-0103", "active"},
            {"David", "Brown", "david.brown@example.com", "555-0104", "active"},
            {"Emma", "Davis", "emma.davis@example.com", "555-0105", "active"},
            {"Frank", "Miller", "frank.miller@example.com", "555-0106", "active"},
            {"Grace", "Wilson", "grace.wilson@example.com", "555-0107", "active"},
            {"Henry", "Moore", "henry.moore@example.com", "555-0108", "active"},
            {"Isabella", "Taylor", "isabella.taylor@example.com", "555-0109", "active"},
            {"Jack", "Anderson", "jack.anderson@example.com", "555-0110", "inactive"}
        };
        List<Member> seededMembers = new ArrayList<>();
        for (String[] row : memberRows) {
            seededMembers.add(addMember(row[0], row[1], row[2], row[3], row[4], null));
        }
        Member alice = seededMembers.get(0);
        alice.userId = memberUser.id;
        memberUser.memberId = alice.id;

        addMembership(alice.id, premium.id, "active", LocalDate.of(2025, 1, 1), null, null, null);
        addMembership(seededMembers.get(1).id, basic.id, "active", LocalDate.of(2025, 2, 1), null, null, null);
        addMembership(seededMembers.get(2).id, premium.id, "suspended", LocalDate.of(2024, 6, 1), null,
            "Temporary financial hardship", LocalDateTime.of(2025, 3, 15, 10, 0));
        addMembership(seededMembers.get(3).id, enterprise.id, "cancelled", LocalDate.of(2024, 1, 1),
            LocalDate.of(2024, 12, 31), null, null);
        addMembership(seededMembers.get(4).id, basic.id, "active", LocalDate.of(2025, 3, 1), null, null, null);
        addMembership(seededMembers.get(5).id, premium.id, "active", LocalDate.of(2025, 4, 1), null, null, null);
        addMembership(seededMembers.get(6).id, basic.id, "suspended", LocalDate.of(2024, 9, 1), null,
            "Medical leave", LocalDateTime.of(2025, 2, 1, 9, 0));
        addMembership(seededMembers.get(7).id, enterprise.id, "active", LocalDate.of(2025, 5, 1), null, null, null);

        ClassSession yoga = addClass("Morning Yoga", "Gentle yoga session for all levels.",
            LocalDateTime.of(2025, 9, 1, 8, 0), LocalDateTime.of(2025, 9, 1, 9, 0), 15, "scheduled", null, null);
        ClassSession pilates = addClass("Pilates Fundamentals", "Core strength and flexibility training.",
            LocalDateTime.of(2025, 9, 2, 10, 0), LocalDateTime.of(2025, 9, 2, 11, 0), 12, "scheduled", null, null);
        ClassSession spin = addClass("Spin Class", "High-intensity cycling workout.",
            LocalDateTime.of(2025, 9, 3, 17, 0), LocalDateTime.of(2025, 9, 3, 18, 0), 3, "scheduled", null, null);
        ClassSession hiit = addClass("HIIT Training", "High-intensity interval training.",
            LocalDateTime.of(2025, 9, 4, 7, 0), LocalDateTime.of(2025, 9, 4, 8, 0), 20, "scheduled", null, null);
        ClassSession meditation = addClass("Meditation Workshop", "Guided meditation and mindfulness.",
            LocalDateTime.of(2025, 8, 15, 18, 0), LocalDateTime.of(2025, 8, 15, 19, 0), 10, "completed", null, null);
        ClassSession cancelled = addClass("Evening Stretch", "Relaxing stretch session.",
            LocalDateTime.of(2025, 7, 20, 19, 0), LocalDateTime.of(2025, 7, 20, 20, 0), 10, "cancelled",
            "Instructor unavailable", LocalDateTime.of(2025, 7, 18, 14, 0));
        ClassSession strength = addClass("Strength Training", "Full body strength workout.",
            LocalDateTime.of(2025, 9, 5, 16, 0), LocalDateTime.of(2025, 9, 5, 17, 0), 8, "scheduled", null, null);
        ClassSession boxing = addClass("Boxing Basics", "Introductory boxing techniques.",
            LocalDateTime.of(2025, 9, 6, 11, 0), LocalDateTime.of(2025, 9, 6, 12, 0), 10, "scheduled", null, null);
        ClassSession dance = addClass("Dance Fitness", "Fun cardio dance workout.",
            LocalDateTime.of(2025, 8, 10, 10, 0), LocalDateTime.of(2025, 8, 10, 11, 0), 15, "completed", null, null);

        LocalDateTime enrolledAt = LocalDateTime.of(2025, 8, 1, 10, 0);
        enroll(alice.id, yoga.id, "active", enrolledAt, null);
        enroll(seededMembers.get(1).id, yoga.id, "active", enrolledAt, null);
        enroll(seededMembers.get(2).id, yoga.id, "active", enrolledAt, null);
        enroll(seededMembers.get(4).id, pilates.id, "active", enrolledAt, null);
        enroll(seededMembers.get(5).id, pilates.id, "active", enrolledAt, null);
        enroll(alice.id, spin.id, "active", enrolledAt, null);
        enroll(seededMembers.get(1).id, spin.id, "active", enrolledAt, null);
        enroll(seededMembers.get(3).id, spin.id, "active", enrolledAt, null);
        enroll(seededMembers.get(6).id, hiit.id, "active", enrolledAt, null);
        enroll(seededMembers.get(7).id, hiit.id, "active", enrolledAt, null);
        enroll(alice.id, strength.id, "active", enrolledAt, null);
        enroll(seededMembers.get(1).id, boxing.id, "active", enrolledAt, null);
        enroll(seededMembers.get(4).id, boxing.id, "active", enrolledAt, null);
        enroll(seededMembers.get(5).id, dance.id, "active", enrolledAt, null);
        enroll(alice.id, meditation.id, "active", enrolledAt, null);
        enroll(seededMembers.get(8).id, yoga.id, "cancelled", LocalDateTime.of(2025, 7, 25, 9, 0),
            LocalDateTime.of(2025, 7, 28, 11, 0));
        enroll(seededMembers.get(3).id, cancelled.id, "cancelled", LocalDateTime.of(2025, 7, 10, 9, 0),
            LocalDateTime.of(2025, 7, 18, 14, 0));

        for (Member member : List.of(alice, seededMembers.get(1), seededMembers.get(3))) {
            addNotification(member.id, "class_cancellation", "Class Cancelled: Evening Stretch",
                "The class \"Evening Stretch\" scheduled for July 20, 2025 19:00 has been cancelled. Reason: Instructor unavailable",
                "sent", Map.of("class_session_id", cancelled.id, "cancellation_reason", "Instructor unavailable"));
        }
    }

    synchronized User authenticate(String email, String password) {
        if (email == null || password == null) {
            return null;
        }
        String normalized = email.trim().toLowerCase(Locale.ROOT);
        String hashed = hash(password);
        return users.values().stream()
            .filter(user -> user.email.equals(normalized) && user.passwordHash.equals(hashed))
            .findFirst()
            .orElse(null);
    }

    String createSession(User user) {
        String token = UUID.randomUUID().toString().replace("-", "");
        sessions.put(token, user.id);
        return token;
    }

    void destroySession(String token) {
        if (token != null) {
            sessions.remove(token);
        }
    }

    synchronized User userForSession(String token) {
        if (token == null) {
            return null;
        }
        Integer userId = sessions.get(token);
        return userId == null ? null : users.get(userId);
    }

    synchronized List<Member> searchMembers(String query) {
        List<Member> all = new ArrayList<>(members.values());
        all.sort(Comparator.comparing((Member m) -> m.lastName).thenComparing(m -> m.firstName));
        if (query == null || query.isBlank()) {
            return all;
        }
        String term = query.trim().toLowerCase(Locale.ROOT);
        return all.stream()
            .filter(m -> m.firstName.toLowerCase(Locale.ROOT).contains(term)
                || m.lastName.toLowerCase(Locale.ROOT).contains(term)
                || m.email.toLowerCase(Locale.ROOT).contains(term))
            .collect(Collectors.toList());
    }

    synchronized Member member(int id) {
        return members.get(id);
    }

    synchronized Member memberForUser(User user) {
        if (user == null || user.memberId == null) {
            return members.values().stream().filter(m -> Objects.equals(m.userId, user == null ? null : user.id)).findFirst().orElse(null);
        }
        return members.get(user.memberId);
    }

    synchronized Member createMember(String firstName, String lastName, String email, String phone, String status) {
        require(notBlank(firstName), "First name is required");
        require(notBlank(lastName), "Last name is required");
        require(notBlank(email), "Email is required");
        require(email.indexOf('@') > 0, "Email is invalid");
        String normalized = email.trim().toLowerCase(Locale.ROOT);
        require(members.values().stream().noneMatch(m -> m.email.equals(normalized)), "Email has already been taken");
        String resolvedStatus = notBlank(status) ? status : "active";
        require(resolvedStatus.equals("active") || resolvedStatus.equals("inactive"), "Status is invalid");
        return addMember(firstName.trim(), lastName.trim(), normalized, blankToNull(phone), resolvedStatus, null);
    }

    synchronized Member updateMember(int id, String firstName, String lastName, String email, String phone, String status) {
        Member member = requireFound(members.get(id), "Member not found");
        if (firstName != null) {
            require(notBlank(firstName), "First name is required");
            member.firstName = firstName.trim();
        }
        if (lastName != null) {
            require(notBlank(lastName), "Last name is required");
            member.lastName = lastName.trim();
        }
        if (email != null) {
            require(notBlank(email), "Email is required");
            String normalized = email.trim().toLowerCase(Locale.ROOT);
            require(members.values().stream().noneMatch(m -> m.id != id && m.email.equals(normalized)), "Email has already been taken");
            member.email = normalized;
        }
        if (phone != null) {
            member.phone = blankToNull(phone);
        }
        if (status != null) {
            require(status.equals("active") || status.equals("inactive"), "Status is invalid");
            member.status = status;
        }
        return member;
    }

    synchronized List<MembershipPlan> plans() {
        return new ArrayList<>(plans.values());
    }

    synchronized List<Membership> memberships() {
        List<Membership> list = new ArrayList<>(memberships.values());
        list.sort(Comparator.comparing((Membership m) -> m.startsOn).reversed());
        return list;
    }

    synchronized Membership membership(int id) {
        return memberships.get(id);
    }

    synchronized List<Membership> membershipsFor(int memberId) {
        return memberships.values().stream()
            .filter(m -> m.memberId == memberId)
            .sorted(Comparator.comparing((Membership m) -> m.startsOn).reversed())
            .collect(Collectors.toList());
    }

    synchronized Membership createMembership(int memberId, int planId, LocalDate startsOn) {
        requireFound(members.get(memberId), "Member not found");
        requireFound(plans.get(planId), "Membership plan not found");
        require(startsOn != null, "Start date is required");
        return addMembership(memberId, planId, "active", startsOn, null, null, null);
    }

    synchronized Membership suspendMembership(int id, String reason) {
        Membership membership = requireFound(memberships.get(id), "Membership not found");
        require("active".equals(membership.status), "Only active memberships can be suspended");
        require(notBlank(reason), "Reason is required");
        membership.status = "suspended";
        membership.suspensionReason = reason.trim();
        membership.suspendedAt = LocalDateTime.now();
        return membership;
    }

    synchronized Membership reactivateMembership(int id) {
        Membership membership = requireFound(memberships.get(id), "Membership not found");
        require("suspended".equals(membership.status), "Only suspended memberships can be reactivated");
        membership.status = "active";
        membership.suspensionReason = null;
        membership.suspendedAt = null;
        return membership;
    }

    synchronized Membership cancelMembership(int id) {
        Membership membership = requireFound(memberships.get(id), "Membership not found");
        require(!"cancelled".equals(membership.status), "Membership is already cancelled");
        membership.status = "cancelled";
        membership.endsOn = LocalDate.now();
        return membership;
    }

    synchronized List<ClassSession> classSessions() {
        List<ClassSession> list = new ArrayList<>(classes.values());
        list.sort(Comparator.comparing((ClassSession c) -> c.startsAt).reversed());
        return list;
    }

    synchronized ClassSession classSession(int id) {
        return classes.get(id);
    }

    synchronized ClassSession createClass(String title, String description, LocalDateTime startsAt, LocalDateTime endsAt, int capacity) {
        require(notBlank(title), "Title is required");
        require(startsAt != null && endsAt != null, "Schedule is required");
        require(endsAt.isAfter(startsAt), "End time must be after start time");
        require(capacity > 0, "Capacity must be positive");
        return addClass(title.trim(), blankToNull(description), startsAt, endsAt, capacity, "scheduled", null, null);
    }

    synchronized ClassSession updateClass(int id, String title, String description, LocalDateTime startsAt, LocalDateTime endsAt, Integer capacity) {
        ClassSession session = requireFound(classes.get(id), "Class session not found");
        require("scheduled".equals(session.status), "Only scheduled classes can be updated");
        if (title != null) {
            require(notBlank(title), "Title is required");
            session.title = title.trim();
        }
        if (description != null) {
            session.description = blankToNull(description);
        }
        if (startsAt != null) {
            session.startsAt = startsAt;
        }
        if (endsAt != null) {
            session.endsAt = endsAt;
        }
        if (capacity != null) {
            require(capacity > 0, "Capacity must be positive");
            session.capacity = capacity;
        }
        require(session.endsAt.isAfter(session.startsAt), "End time must be after start time");
        return session;
    }

    synchronized ClassSession cancelClass(int id, String reason, boolean notifyMembers) {
        ClassSession session = requireFound(classes.get(id), "Class session not found");
        require("scheduled".equals(session.status), "Only scheduled classes can be cancelled");
        require(notBlank(reason), "Cancellation reason is required");
        session.status = "cancelled";
        session.cancellationReason = reason.trim();
        session.cancelledAt = LocalDateTime.now();
        if (notifyMembers) {
            for (Enrollment enrollment : enrollments.values()) {
                if (enrollment.classSessionId == id && "active".equals(enrollment.status)) {
                    Member member = members.get(enrollment.memberId);
                    addNotification(member.id, "class_cancellation",
                        "Class Cancelled: " + session.title,
                        "The class \"" + session.title + "\" scheduled for " + session.startsAt.format(ISO_TIME)
                            + " has been cancelled. Reason: " + session.cancellationReason,
                        "sent",
                        Map.of("class_session_id", session.id, "enrollment_id", enrollment.id,
                            "cancellation_reason", session.cancellationReason));
                }
            }
        }
        return session;
    }

    synchronized ClassSession completeClass(int id) {
        ClassSession session = requireFound(classes.get(id), "Class session not found");
        require("scheduled".equals(session.status), "Only scheduled classes can be completed");
        session.status = "completed";
        return session;
    }

    synchronized List<Enrollment> enrollments() {
        return new ArrayList<>(enrollments.values());
    }

    synchronized List<Enrollment> enrollmentsForMember(int memberId) {
        return enrollments.values().stream()
            .filter(e -> e.memberId == memberId)
            .sorted(Comparator.comparing((Enrollment e) -> e.enrolledAt).reversed())
            .collect(Collectors.toList());
    }

    synchronized List<Enrollment> enrollmentsForClass(int classId) {
        return enrollments.values().stream()
            .filter(e -> e.classSessionId == classId)
            .collect(Collectors.toList());
    }

    synchronized Enrollment enrollment(int id) {
        return enrollments.get(id);
    }

    synchronized Enrollment createEnrollment(int memberId, int classSessionId) {
        Member member = requireFound(members.get(memberId), "Member not found");
        ClassSession session = requireFound(classes.get(classSessionId), "Class session not found");
        require(!"cancelled".equals(session.status), "Cannot enroll in a cancelled class");
        require(enrollments.values().stream().noneMatch(e ->
            e.memberId == memberId && e.classSessionId == classSessionId && "active".equals(e.status)),
            "Member is already enrolled in this class");
        long active = enrollments.values().stream()
            .filter(e -> e.classSessionId == classSessionId && "active".equals(e.status))
            .count();
        require(active < session.capacity, "Class is at capacity");
        Objects.requireNonNull(member);
        return enroll(memberId, classSessionId, "active", LocalDateTime.now(), null);
    }

    synchronized Enrollment cancelEnrollment(int id) {
        Enrollment enrollment = requireFound(enrollments.get(id), "Enrollment not found");
        require("active".equals(enrollment.status), "Enrollment is already cancelled");
        enrollment.status = "cancelled";
        enrollment.cancelledAt = LocalDateTime.now();
        return enrollment;
    }

    synchronized List<NotificationLog> notificationLogs() {
        List<NotificationLog> list = new ArrayList<>(notifications.values());
        list.sort(Comparator.comparing((NotificationLog n) -> n.createdAt).reversed());
        return list;
    }

    synchronized NotificationLog notificationLog(int id) {
        return notifications.get(id);
    }

    synchronized List<User> users() {
        return new ArrayList<>(users.values());
    }

    synchronized User user(int id) {
        return users.get(id);
    }

    synchronized Map<String, Integer> dashboardCounts() {
        Map<String, Integer> counts = new LinkedHashMap<>();
        counts.put("members", members.size());
        counts.put("memberships", memberships.size());
        counts.put("class_sessions", classes.size());
        counts.put("enrollments", (int) enrollments.values().stream().filter(e -> "active".equals(e.status)).count());
        counts.put("notification_logs", notifications.size());
        return counts;
    }

    Map<String, Object> memberJson(Member member) {
        Map<String, Object> json = new LinkedHashMap<>();
        json.put("id", member.id);
        json.put("first_name", member.firstName);
        json.put("last_name", member.lastName);
        json.put("name", member.fullName());
        json.put("email", member.email);
        json.put("phone", member.phone);
        json.put("status", member.status);
        json.put("user_id", member.userId);
        return json;
    }

    Map<String, Object> membershipJson(Membership membership) {
        Member member = members.get(membership.memberId);
        MembershipPlan plan = plans.get(membership.planId);
        Map<String, Object> json = new LinkedHashMap<>();
        json.put("id", membership.id);
        json.put("member_id", membership.memberId);
        json.put("membership_plan_id", membership.planId);
        json.put("status", membership.status);
        json.put("starts_on", membership.startsOn.format(ISO_DATE));
        json.put("ends_on", membership.endsOn == null ? null : membership.endsOn.format(ISO_DATE));
        json.put("suspension_reason", membership.suspensionReason);
        json.put("suspended_at", membership.suspendedAt == null ? null : membership.suspendedAt.format(ISO_TIME));
        json.put("member_name", member == null ? null : member.fullName());
        json.put("plan_name", plan == null ? null : plan.name);
        return json;
    }

    Map<String, Object> classJson(ClassSession session) {
        Map<String, Object> json = new LinkedHashMap<>();
        json.put("id", session.id);
        json.put("title", session.title);
        json.put("description", session.description);
        json.put("starts_at", session.startsAt.format(ISO_TIME));
        json.put("ends_at", session.endsAt.format(ISO_TIME));
        json.put("capacity", session.capacity);
        json.put("status", session.status);
        json.put("cancellation_reason", session.cancellationReason);
        json.put("cancelled_at", session.cancelledAt == null ? null : session.cancelledAt.format(ISO_TIME));
        json.put("enrolled_count", (int) enrollments.values().stream()
            .filter(e -> e.classSessionId == session.id && "active".equals(e.status)).count());
        return json;
    }

    Map<String, Object> enrollmentJson(Enrollment enrollment) {
        Member member = members.get(enrollment.memberId);
        ClassSession session = classes.get(enrollment.classSessionId);
        Map<String, Object> json = new LinkedHashMap<>();
        json.put("id", enrollment.id);
        json.put("member_id", enrollment.memberId);
        json.put("class_session_id", enrollment.classSessionId);
        json.put("status", enrollment.status);
        json.put("enrolled_at", enrollment.enrolledAt.format(ISO_TIME));
        json.put("cancelled_at", enrollment.cancelledAt == null ? null : enrollment.cancelledAt.format(ISO_TIME));
        json.put("member_name", member == null ? null : member.fullName());
        json.put("class_title", session == null ? null : session.title);
        return json;
    }

    Map<String, Object> notificationJson(NotificationLog log) {
        Member member = members.get(log.memberId);
        Map<String, Object> json = new LinkedHashMap<>();
        json.put("id", log.id);
        json.put("member_id", log.memberId);
        json.put("notification_type", log.notificationType);
        json.put("subject", log.subject);
        json.put("body", log.body);
        json.put("status", log.status);
        json.put("metadata", log.metadata);
        json.put("created_at", log.createdAt.format(ISO_TIME));
        json.put("member_name", member == null ? null : member.fullName());
        return json;
    }

    Map<String, Object> userJson(User user) {
        Map<String, Object> json = new LinkedHashMap<>();
        json.put("id", user.id);
        json.put("name", user.name);
        json.put("email", user.email);
        json.put("role", user.role);
        json.put("member_id", user.memberId);
        return json;
    }

    Map<String, Object> planJson(MembershipPlan plan) {
        Map<String, Object> json = new LinkedHashMap<>();
        json.put("id", plan.id);
        json.put("name", plan.name);
        json.put("description", plan.description);
        json.put("monthly_price", plan.monthlyPrice);
        json.put("active", plan.active);
        return json;
    }

    private User addUser(String name, String email, String passwordHash, String role) {
        User user = new User();
        user.id = userSeq++;
        user.name = name;
        user.email = email;
        user.passwordHash = passwordHash;
        user.role = role;
        users.put(user.id, user);
        return user;
    }

    private Member addMember(String first, String last, String email, String phone, String status, Integer userId) {
        Member member = new Member();
        member.id = memberSeq++;
        member.firstName = first;
        member.lastName = last;
        member.email = email;
        member.phone = phone;
        member.status = status;
        member.userId = userId;
        members.put(member.id, member);
        return member;
    }

    private MembershipPlan addPlan(String name, String description, double price, boolean active) {
        MembershipPlan plan = new MembershipPlan();
        plan.id = planSeq++;
        plan.name = name;
        plan.description = description;
        plan.monthlyPrice = price;
        plan.active = active;
        plans.put(plan.id, plan);
        return plan;
    }

    private Membership addMembership(int memberId, int planId, String status, LocalDate startsOn, LocalDate endsOn,
                                     String reason, LocalDateTime suspendedAt) {
        Membership membership = new Membership();
        membership.id = membershipSeq++;
        membership.memberId = memberId;
        membership.planId = planId;
        membership.status = status;
        membership.startsOn = startsOn;
        membership.endsOn = endsOn;
        membership.suspensionReason = reason;
        membership.suspendedAt = suspendedAt;
        memberships.put(membership.id, membership);
        return membership;
    }

    private ClassSession addClass(String title, String description, LocalDateTime startsAt, LocalDateTime endsAt,
                                  int capacity, String status, String reason, LocalDateTime cancelledAt) {
        ClassSession session = new ClassSession();
        session.id = classSeq++;
        session.title = title;
        session.description = description;
        session.startsAt = startsAt;
        session.endsAt = endsAt;
        session.capacity = capacity;
        session.status = status;
        session.cancellationReason = reason;
        session.cancelledAt = cancelledAt;
        classes.put(session.id, session);
        return session;
    }

    private Enrollment enroll(int memberId, int classId, String status, LocalDateTime enrolledAt, LocalDateTime cancelledAt) {
        Enrollment enrollment = new Enrollment();
        enrollment.id = enrollmentSeq++;
        enrollment.memberId = memberId;
        enrollment.classSessionId = classId;
        enrollment.status = status;
        enrollment.enrolledAt = enrolledAt;
        enrollment.cancelledAt = cancelledAt;
        enrollments.put(enrollment.id, enrollment);
        return enrollment;
    }

    private NotificationLog addNotification(int memberId, String type, String subject, String body, String status,
                                            Map<String, Object> metadata) {
        NotificationLog log = new NotificationLog();
        log.id = notificationSeq++;
        log.memberId = memberId;
        log.notificationType = type;
        log.subject = subject;
        log.body = body;
        log.status = status;
        log.metadata = metadata;
        log.createdAt = LocalDateTime.now();
        notifications.put(log.id, log);
        return log;
    }

    static String hash(String password) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] bytes = digest.digest(password.getBytes(StandardCharsets.UTF_8));
            StringBuilder hex = new StringBuilder();
            for (byte b : bytes) {
                hex.append(String.format("%02x", b));
            }
            return hex.toString();
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    private static boolean notBlank(String value) {
        return value != null && !value.trim().isEmpty();
    }

    private static String blankToNull(String value) {
        return notBlank(value) ? value.trim() : null;
    }

    private static void require(boolean condition, String message) {
        if (!condition) {
            throw new IllegalArgumentException(message);
        }
    }

    private static <T> T requireFound(T value, String message) {
        if (value == null) {
            throw new IllegalArgumentException(message);
        }
        return value;
    }

    static final class User {
        int id;
        String name;
        String email;
        String passwordHash;
        String role;
        Integer memberId;

        boolean admin() {
            return "admin".equals(role);
        }

        boolean operator() {
            return "operator".equals(role);
        }

        boolean member() {
            return "member".equals(role);
        }

        boolean staff() {
            return admin() || operator();
        }
    }

    static final class Member {
        int id;
        String firstName;
        String lastName;
        String email;
        String phone;
        String status;
        Integer userId;

        String fullName() {
            return firstName + " " + lastName;
        }
    }

    static final class MembershipPlan {
        int id;
        String name;
        String description;
        double monthlyPrice;
        boolean active;
    }

    static final class Membership {
        int id;
        int memberId;
        int planId;
        String status;
        LocalDate startsOn;
        LocalDate endsOn;
        String suspensionReason;
        LocalDateTime suspendedAt;
    }

    static final class ClassSession {
        int id;
        String title;
        String description;
        LocalDateTime startsAt;
        LocalDateTime endsAt;
        int capacity;
        String status;
        String cancellationReason;
        LocalDateTime cancelledAt;
    }

    static final class Enrollment {
        int id;
        int memberId;
        int classSessionId;
        String status;
        LocalDateTime enrolledAt;
        LocalDateTime cancelledAt;
    }

    static final class NotificationLog {
        int id;
        int memberId;
        String notificationType;
        String subject;
        String body;
        String status;
        Map<String, Object> metadata;
        LocalDateTime createdAt;
    }
}
