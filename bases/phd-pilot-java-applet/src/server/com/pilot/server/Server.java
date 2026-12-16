package com.pilot.server;

import com.pilot.json.Json;
import com.sun.net.httpserver.Headers;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpHandler;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeParseException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

final class Server implements HttpHandler {

    private final Store store;
    private final Path webRoot;

    Server(Store store, Path webRoot) {
        this.store = store;
        this.webRoot = webRoot;
    }

    static HttpServer start(int port, Path webRoot) throws IOException {
        HttpServer http = HttpServer.create(new InetSocketAddress(port), 0);
        Server handler = new Server(new Store(), webRoot);
        http.createContext("/", handler);
        http.setExecutor(null);
        http.start();
        return http;
    }

    @Override
    public void handle(HttpExchange exchange) {
        try {
            dispatch(exchange);
        } catch (IllegalArgumentException ex) {
            try {
                if (wantsJson(exchange)) {
                    json(exchange, 422, Json.map("error", ex.getMessage()));
                } else {
                    html(exchange, 422, Html.layout(currentUser(exchange), "Request failed",
                        "<p class=\"flash alert\">" + Html.esc(ex.getMessage()) + "</p>", null, "dashboard",
                        sessionToken(exchange)));
                }
            } catch (IOException ignored) {
                exchange.close();
            }
        } catch (Exception ex) {
            try {
                byte[] body = ("Internal server issue: " + ex.getMessage()).getBytes(StandardCharsets.UTF_8);
                exchange.sendResponseHeaders(500, body.length);
                try (OutputStream os = exchange.getResponseBody()) {
                    os.write(body);
                }
            } catch (IOException ignored) {
                exchange.close();
            }
        }
    }

    private void dispatch(HttpExchange exchange) throws IOException {
        String method = exchange.getRequestMethod();
        String path = exchange.getRequestURI().getPath();
        if ("HEAD".equals(method)) {
            method = "GET";
        }

        if ("GET".equals(method) && "/up".equals(path)) {
            text(exchange, 200, "ok");
            return;
        }
        if ("GET".equals(method) && serveStatic(exchange, path)) {
            return;
        }

        if (path.startsWith("/api/")) {
            api(exchange, method, path);
            return;
        }

        htmlRoutes(exchange, method, path);
    }

    private void htmlRoutes(HttpExchange exchange, String method, String path) throws IOException {
        if ("GET".equals(method) && ("/session/new".equals(path) || "/login".equals(path))) {
            if (currentUser(exchange) != null) {
                redirect(exchange, afterLogin(currentUser(exchange)));
                return;
            }
            html(exchange, 200, Html.login(query(exchange, "rate_limited") != null
                ? "Too many sign-in attempts. Please wait a few minutes and try again." : null,
                query(exchange, "email")));
            return;
        }
        if ("POST".equals(method) && "/session".equals(path)) {
            Map<String, String> form = readForm(exchange);
            Store.User user = store.authenticate(first(form, "email"), first(form, "password"));
            if (user == null) {
                html(exchange, 422, Html.login("Invalid email or password.", first(form, "email")));
                return;
            }
            String token = store.createSession(user);
            redirect(exchange, afterLogin(user), token);
            return;
        }
        if (("POST".equals(method) && ("/logout".equals(path) || "/session".equals(path)))
            || ("GET".equals(method) && "/logout".equals(path))) {
            store.destroySession(sessionToken(exchange));
            Headers headers = exchange.getResponseHeaders();
            headers.add("Set-Cookie", "PILOT_SESSION=; Path=/; Max-Age=0; HttpOnly");
            redirect(exchange, "/session/new");
            return;
        }

        Store.User user = currentUser(exchange);
        if (user == null) {
            redirect(exchange, "/session/new");
            return;
        }
        String token = sessionToken(exchange);

        if ("GET".equals(method) && "/".equals(path)) {
            if (user.member()) {
                redirect(exchange, "/profile");
                return;
            }
            page(exchange, user, "Dashboard", Html.flash(query(exchange, "notice")) + Html.dashboard(store, user),
                "/api/members", "dashboard", token);
            return;
        }
        if ("GET".equals(method) && "/profile".equals(path)) {
            page(exchange, user, "My Profile", Html.profile(store, user), "/api/session", "profile", token);
            return;
        }

        if (user.member() && !path.equals("/class_sessions") && !path.startsWith("/class_sessions/")
            && !path.equals("/profile")) {
            redirect(exchange, "/profile");
            return;
        }

        if (handleMembers(exchange, method, path, user, token)) {
            return;
        }
        if (handleMemberships(exchange, method, path, user, token)) {
            return;
        }
        if (handleClasses(exchange, method, path, user, token)) {
            return;
        }
        if (handleEnrollments(exchange, method, path, user)) {
            return;
        }
        if (handleNotifications(exchange, method, path, user, token)) {
            return;
        }
        if (handleUsers(exchange, method, path, user, token)) {
            return;
        }

        html(exchange, 404, Html.layout(user, "Not found", "<h1>Not found</h1>", null, "dashboard", token));
    }

    private boolean handleMembers(HttpExchange exchange, String method, String path, Store.User user, String token)
        throws IOException {
        if (!user.staff()) {
            return false;
        }
        if ("GET".equals(method) && "/members".equals(path)) {
            page(exchange, user, "Members", Html.membersIndex(store, query(exchange, "q")),
                "/api/members", "members", token);
            return true;
        }
        if ("GET".equals(method) && "/members/new".equals(path)) {
            page(exchange, user, "New Member", Html.memberNew(null, Map.of()), null, "members", token);
            return true;
        }
        if ("POST".equals(method) && "/members".equals(path)) {
            Map<String, String> form = readForm(exchange);
            Store.Member member = store.createMember(
                nested(form, "member", "first_name"),
                nested(form, "member", "last_name"),
                nested(form, "member", "email"),
                nested(form, "member", "phone"),
                nested(form, "member", "status"));
            redirect(exchange, "/members/" + member.id + "?notice=created");
            return true;
        }
        Matcher matcher = Pattern.compile("^/members/(\\d+)(/edit)?$").matcher(path);
        if (matcher.matches()) {
            int id = Integer.parseInt(matcher.group(1));
            Store.Member member = store.member(id);
            if (member == null) {
                html(exchange, 404, Html.layout(user, "Not found", "<h1>Not found</h1>", null, "members", token));
                return true;
            }
            if ("GET".equals(method) && matcher.group(2) != null) {
                page(exchange, user, "Edit Member", Html.memberEdit(member, null), null, "members", token);
                return true;
            }
            if ("GET".equals(method)) {
                page(exchange, user, member.fullName(), Html.memberShow(store, member),
                    "/api/members/" + id, "members", token);
                return true;
            }
            if ("POST".equals(method) || "PATCH".equals(method) || "PUT".equals(method)) {
                Map<String, String> form = readForm(exchange);
                store.updateMember(id,
                    nested(form, "member", "first_name"),
                    nested(form, "member", "last_name"),
                    nested(form, "member", "email"),
                    nested(form, "member", "phone"),
                    nested(form, "member", "status"));
                redirect(exchange, "/members/" + id);
                return true;
            }
        }
        Matcher enroll = Pattern.compile("^/members/(\\d+)/enrollments$").matcher(path);
        if (enroll.matches() && "POST".equals(method)) {
            Map<String, String> form = readForm(exchange);
            store.createEnrollment(Integer.parseInt(enroll.group(1)), Integer.parseInt(first(form, "class_session_id")));
            redirect(exchange, "/members/" + enroll.group(1));
            return true;
        }
        return false;
    }

    private boolean handleMemberships(HttpExchange exchange, String method, String path, Store.User user, String token)
        throws IOException {
        if (!user.staff()) {
            return false;
        }
        if ("GET".equals(method) && "/memberships".equals(path)) {
            page(exchange, user, "Memberships", Html.membershipsIndex(store), "/api/memberships", "memberships", token);
            return true;
        }
        Matcher matcher = Pattern.compile("^/memberships/(\\d+)(/(suspend|cancel|reactivate))?$").matcher(path);
        if (!matcher.matches()) {
            return false;
        }
        int id = Integer.parseInt(matcher.group(1));
        Store.Membership membership = store.membership(id);
        if (membership == null) {
            html(exchange, 404, Html.layout(user, "Not found", "<h1>Not found</h1>", null, "memberships", token));
            return true;
        }
        String action = matcher.group(3);
        if ("GET".equals(method) && action == null) {
            page(exchange, user, "Membership", Html.membershipShow(store, membership),
                "/api/memberships/" + id, "memberships", token);
            return true;
        }
        if ("GET".equals(method) && "suspend".equals(action)) {
            page(exchange, user, "Suspend Membership", Html.membershipSuspend(membership), null, "memberships", token);
            return true;
        }
        if ("GET".equals(method) && "cancel".equals(action)) {
            page(exchange, user, "Cancel Membership", Html.membershipCancel(membership), null, "memberships", token);
            return true;
        }
        if ("POST".equals(method) || "PATCH".equals(method)) {
            Map<String, String> form = "GET".equals(method) ? Map.of() : readForm(exchange);
            if ("suspend".equals(action)) {
                String reason = first(form, "reason", "suspension_reason");
                store.suspendMembership(id, reason);
                redirect(exchange, "/memberships/" + id);
                return true;
            }
            if ("reactivate".equals(action)) {
                store.reactivateMembership(id);
                redirect(exchange, "/memberships/" + id);
                return true;
            }
            if ("cancel".equals(action)) {
                store.cancelMembership(id);
                redirect(exchange, "/memberships/" + id);
                return true;
            }
        }
        return true;
    }

    private boolean handleClasses(HttpExchange exchange, String method, String path, Store.User user, String token)
        throws IOException {
        if ("GET".equals(method) && "/class_sessions".equals(path)) {
            page(exchange, user, "Classes", Html.classesIndex(store), "/api/class_sessions", "classes", token);
            return true;
        }
        if (!user.staff()) {
            Matcher show = Pattern.compile("^/class_sessions/(\\d+)$").matcher(path);
            if ("GET".equals(method) && show.matches()) {
                Store.ClassSession session = store.classSession(Integer.parseInt(show.group(1)));
                if (session == null) {
                    html(exchange, 404, Html.layout(user, "Not found", "<h1>Not found</h1>", null, "classes", token));
                    return true;
                }
                page(exchange, user, session.title, Html.classShow(store, session),
                    "/api/class_sessions/" + session.id, "classes", token);
                return true;
            }
            return false;
        }
        if ("GET".equals(method) && "/class_sessions/new".equals(path)) {
            page(exchange, user, "New Class", Html.classNew(null, Map.of()), null, "classes", token);
            return true;
        }
        if ("POST".equals(method) && "/class_sessions".equals(path)) {
            Map<String, String> form = readForm(exchange);
            Store.ClassSession session = store.createClass(
                nested(form, "class_session", "title"),
                nested(form, "class_session", "description"),
                parseTime(nested(form, "class_session", "starts_at")),
                parseTime(nested(form, "class_session", "ends_at")),
                Integer.parseInt(nested(form, "class_session", "capacity")));
            redirect(exchange, "/class_sessions/" + session.id);
            return true;
        }
        Matcher matcher = Pattern.compile("^/class_sessions/(\\d+)(/(edit|cancel|complete))?$").matcher(path);
        if (matcher.matches()) {
            int id = Integer.parseInt(matcher.group(1));
            Store.ClassSession session = store.classSession(id);
            if (session == null) {
                html(exchange, 404, Html.layout(user, "Not found", "<h1>Not found</h1>", null, "classes", token));
                return true;
            }
            String action = matcher.group(3);
            if ("GET".equals(method) && action == null) {
                page(exchange, user, session.title, Html.classShow(store, session),
                    "/api/class_sessions/" + id, "classes", token);
                return true;
            }
            if ("GET".equals(method) && "edit".equals(action)) {
                page(exchange, user, "Edit Class", Html.classEdit(session, null), null, "classes", token);
                return true;
            }
            if ("GET".equals(method) && "cancel".equals(action)) {
                page(exchange, user, "Cancel Class", Html.classCancel(session), null, "classes", token);
                return true;
            }
            if ("POST".equals(method) || "PATCH".equals(method) || "PUT".equals(method)) {
                if ("cancel".equals(action)) {
                    Map<String, String> form = readForm(exchange);
                    boolean notify = "1".equals(first(form, "notify_members"))
                        || "true".equalsIgnoreCase(first(form, "notify_members"));
                    store.cancelClass(id, first(form, "cancellation_reason"), notify);
                    redirect(exchange, "/class_sessions/" + id);
                    return true;
                }
                if ("complete".equals(action)) {
                    store.completeClass(id);
                    redirect(exchange, "/class_sessions/" + id);
                    return true;
                }
                if (action == null || "edit".equals(action)) {
                    Map<String, String> form = readForm(exchange);
                    store.updateClass(id,
                        nested(form, "class_session", "title"),
                        nested(form, "class_session", "description"),
                        parseTime(nested(form, "class_session", "starts_at")),
                        parseTime(nested(form, "class_session", "ends_at")),
                        parseInt(nested(form, "class_session", "capacity")));
                    redirect(exchange, "/class_sessions/" + id);
                    return true;
                }
            }
            return true;
        }
        Matcher enroll = Pattern.compile("^/class_sessions/(\\d+)/enrollments$").matcher(path);
        if (enroll.matches() && "POST".equals(method)) {
            Map<String, String> form = readForm(exchange);
            store.createEnrollment(Integer.parseInt(first(form, "member_id")), Integer.parseInt(enroll.group(1)));
            redirect(exchange, "/class_sessions/" + enroll.group(1));
            return true;
        }
        return false;
    }

    private boolean handleEnrollments(HttpExchange exchange, String method, String path, Store.User user)
        throws IOException {
        Matcher matcher = Pattern.compile("^/enrollments/(\\d+)(/cancel)?$").matcher(path);
        if (!matcher.matches()) {
            return false;
        }
        if (!user.staff()) {
            redirect(exchange, "/profile");
            return true;
        }
        int id = Integer.parseInt(matcher.group(1));
        if (("POST".equals(method) || "DELETE".equals(method) || "PATCH".equals(method))) {
            Store.Enrollment enrollment = store.cancelEnrollment(id);
            redirect(exchange, "/members/" + enrollment.memberId);
            return true;
        }
        return true;
    }

    private boolean handleNotifications(HttpExchange exchange, String method, String path, Store.User user, String token)
        throws IOException {
        if (!"GET".equals(method)) {
            return false;
        }
        if ("/notification_logs".equals(path)) {
            if (!user.admin()) {
                redirect(exchange, "/");
                return true;
            }
            page(exchange, user, "Notification Logs", Html.notificationsIndex(store),
                "/api/notification_logs", "notifications", token);
            return true;
        }
        Matcher matcher = Pattern.compile("^/notification_logs/(\\d+)$").matcher(path);
        if (matcher.matches()) {
            if (!user.admin()) {
                redirect(exchange, "/");
                return true;
            }
            Store.NotificationLog log = store.notificationLog(Integer.parseInt(matcher.group(1)));
            if (log == null) {
                html(exchange, 404, Html.layout(user, "Not found", "<h1>Not found</h1>", null, "notifications", token));
                return true;
            }
            page(exchange, user, log.subject, Html.notificationShow(store, log),
                "/api/notification_logs/" + log.id, "notifications", token);
            return true;
        }
        return false;
    }

    private boolean handleUsers(HttpExchange exchange, String method, String path, Store.User user, String token)
        throws IOException {
        if ("/users".equals(path) || path.startsWith("/users/")) {
            if (!user.admin()) {
                redirect(exchange, "/");
                return true;
            }
        } else {
            return false;
        }
        if (!"GET".equals(method)) {
            return true;
        }
        if ("/users".equals(path)) {
            page(exchange, user, "Users", Html.usersIndex(store), "/api/users", "users", token);
            return true;
        }
        Matcher matcher = Pattern.compile("^/users/(\\d+)$").matcher(path);
        if (matcher.matches()) {
            Store.User found = store.user(Integer.parseInt(matcher.group(1)));
            if (found == null) {
                html(exchange, 404, Html.layout(user, "Not found", "<h1>Not found</h1>", null, "users", token));
                return true;
            }
            page(exchange, user, found.name, Html.userShow(found), "/api/users/" + found.id, "users", token);
            return true;
        }
        return false;
    }

    private void api(HttpExchange exchange, String method, String path) throws IOException {
        if ("POST".equals(method) && "/api/session".equals(path)) {
            Map<String, Object> body = readJson(exchange);
            Store.User user = store.authenticate(Json.str(body, "email"), Json.str(body, "password"));
            if (user == null) {
                json(exchange, 401, Json.map("error", "Invalid email or password."));
                return;
            }
            String token = store.createSession(user);
            exchange.getResponseHeaders().add("Set-Cookie", cookie(token));
            json(exchange, 200, Json.map("token", token, "user", store.userJson(user)));
            return;
        }
        if ("DELETE".equals(method) && "/api/session".equals(path)) {
            store.destroySession(sessionToken(exchange));
            json(exchange, 200, Json.map("ok", true));
            return;
        }

        Store.User user = currentUser(exchange);
        if (user == null) {
            json(exchange, 401, Json.map("error", "Sign in required"));
            return;
        }
        if ("GET".equals(method) && "/api/session".equals(path)) {
            json(exchange, 200, Json.map("user", store.userJson(user)));
            return;
        }

        if ("GET".equals(method) && "/api/members".equals(path)) {
            requireStaff(user);
            List<Store.Member> members = store.searchMembers(query(exchange, "q"));
            json(exchange, 200, Json.map("members", members.stream().map(store::memberJson).toList(), "count", members.size()));
            return;
        }
        if ("POST".equals(method) && "/api/members".equals(path)) {
            requireStaff(user);
            Map<String, Object> body = readJson(exchange);
            Store.Member member = store.createMember(
                Json.str(body, "first_name"), Json.str(body, "last_name"), Json.str(body, "email"),
                Json.str(body, "phone"), Json.str(body, "status"));
            json(exchange, 201, store.memberJson(member));
            return;
        }
        Matcher memberId = Pattern.compile("^/api/members/(\\d+)$").matcher(path);
        if (memberId.matches()) {
            requireStaff(user);
            Store.Member member = store.member(Integer.parseInt(memberId.group(1)));
            if (member == null) {
                json(exchange, 404, Json.map("error", "Member not found"));
                return;
            }
            if ("GET".equals(method)) {
                json(exchange, 200, store.memberJson(member));
                return;
            }
            if ("PUT".equals(method) || "PATCH".equals(method)) {
                Map<String, Object> body = readJson(exchange);
                json(exchange, 200, store.memberJson(store.updateMember(member.id,
                    Json.str(body, "first_name"), Json.str(body, "last_name"), Json.str(body, "email"),
                    Json.str(body, "phone"), Json.str(body, "status"))));
                return;
            }
        }

        if ("GET".equals(method) && "/api/membership_plans".equals(path)) {
            requireStaff(user);
            json(exchange, 200, Json.map("membership_plans", store.plans().stream().map(store::planJson).toList(),
                "count", store.plans().size()));
            return;
        }
        if ("GET".equals(method) && "/api/memberships".equals(path)) {
            requireStaff(user);
            json(exchange, 200, Json.map("memberships", store.memberships().stream().map(store::membershipJson).toList(),
                "count", store.memberships().size()));
            return;
        }
        if ("POST".equals(method) && "/api/memberships".equals(path)) {
            requireAdmin(user);
            Map<String, Object> body = readJson(exchange);
            LocalDate starts = Json.str(body, "starts_on") == null ? LocalDate.now() : LocalDate.parse(Json.str(body, "starts_on"));
            json(exchange, 201, store.membershipJson(store.createMembership(
                Json.integer(body, "member_id"), Json.integer(body, "membership_plan_id"), starts)));
            return;
        }
        Matcher membershipAction = Pattern.compile("^/api/memberships/(\\d+)(/(suspend|reactivate|cancel))?$").matcher(path);
        if (membershipAction.matches()) {
            requireStaff(user);
            int id = Integer.parseInt(membershipAction.group(1));
            Store.Membership membership = store.membership(id);
            if (membership == null) {
                json(exchange, 404, Json.map("error", "Membership not found"));
                return;
            }
            String action = membershipAction.group(3);
            if ("GET".equals(method) && action == null) {
                json(exchange, 200, store.membershipJson(membership));
                return;
            }
            if ("POST".equals(method) || "PATCH".equals(method)) {
                if ("suspend".equals(action)) {
                    Map<String, Object> body = readJson(exchange);
                    String reason = Json.str(body, "reason");
                    if (reason == null) {
                        reason = Json.str(body, "suspension_reason");
                    }
                    json(exchange, 200, store.membershipJson(store.suspendMembership(id, reason)));
                    return;
                }
                if ("reactivate".equals(action)) {
                    json(exchange, 200, store.membershipJson(store.reactivateMembership(id)));
                    return;
                }
                if ("cancel".equals(action)) {
                    json(exchange, 200, store.membershipJson(store.cancelMembership(id)));
                    return;
                }
            }
        }

        if ("GET".equals(method) && "/api/class_sessions".equals(path)) {
            json(exchange, 200, Json.map("class_sessions", store.classSessions().stream().map(store::classJson).toList(),
                "count", store.classSessions().size()));
            return;
        }
        if ("POST".equals(method) && "/api/class_sessions".equals(path)) {
            requireStaff(user);
            Map<String, Object> body = readJson(exchange);
            json(exchange, 201, store.classJson(store.createClass(
                Json.str(body, "title"), Json.str(body, "description"),
                parseTime(Json.str(body, "starts_at")), parseTime(Json.str(body, "ends_at")),
                Json.integer(body, "capacity") == null ? 10 : Json.integer(body, "capacity"))));
            return;
        }
        Matcher classAction = Pattern.compile("^/api/class_sessions/(\\d+)(/(cancel|complete))?$").matcher(path);
        if (classAction.matches()) {
            int id = Integer.parseInt(classAction.group(1));
            Store.ClassSession session = store.classSession(id);
            if (session == null) {
                json(exchange, 404, Json.map("error", "Class session not found"));
                return;
            }
            String action = classAction.group(3);
            if ("GET".equals(method) && action == null) {
                json(exchange, 200, store.classJson(session));
                return;
            }
            requireStaff(user);
            if (("POST".equals(method) || "PATCH".equals(method) || "PUT".equals(method)) && action == null) {
                Map<String, Object> body = readJson(exchange);
                json(exchange, 200, store.classJson(store.updateClass(id,
                    Json.str(body, "title"), Json.str(body, "description"),
                    parseTime(Json.str(body, "starts_at")), parseTime(Json.str(body, "ends_at")),
                    Json.integer(body, "capacity"))));
                return;
            }
            if (("POST".equals(method) || "PATCH".equals(method)) && "cancel".equals(action)) {
                Map<String, Object> body = readJson(exchange);
                json(exchange, 200, store.classJson(store.cancelClass(id,
                    Json.str(body, "cancellation_reason"),
                    Json.bool(body, "notify_members", false))));
                return;
            }
            if (("POST".equals(method) || "PATCH".equals(method)) && "complete".equals(action)) {
                json(exchange, 200, store.classJson(store.completeClass(id)));
                return;
            }
        }

        if ("POST".equals(method) && "/api/enrollments".equals(path)) {
            requireStaff(user);
            Map<String, Object> body = readJson(exchange);
            json(exchange, 201, store.enrollmentJson(store.createEnrollment(
                Json.integer(body, "member_id"), Json.integer(body, "class_session_id"))));
            return;
        }
        Matcher enrollment = Pattern.compile("^/api/enrollments/(\\d+)$").matcher(path);
        if (enrollment.matches() && ("DELETE".equals(method) || "POST".equals(method))) {
            requireStaff(user);
            json(exchange, 200, store.enrollmentJson(store.cancelEnrollment(Integer.parseInt(enrollment.group(1)))));
            return;
        }

        if ("GET".equals(method) && "/api/notification_logs".equals(path)) {
            requireAdmin(user);
            json(exchange, 200, Json.map("notification_logs",
                store.notificationLogs().stream().map(store::notificationJson).toList(),
                "count", store.notificationLogs().size()));
            return;
        }
        Matcher nlog = Pattern.compile("^/api/notification_logs/(\\d+)$").matcher(path);
        if (nlog.matches() && "GET".equals(method)) {
            requireAdmin(user);
            Store.NotificationLog log = store.notificationLog(Integer.parseInt(nlog.group(1)));
            if (log == null) {
                json(exchange, 404, Json.map("error", "Notification log not found"));
                return;
            }
            json(exchange, 200, store.notificationJson(log));
            return;
        }

        if ("GET".equals(method) && "/api/users".equals(path)) {
            requireAdmin(user);
            json(exchange, 200, Json.map("users", store.users().stream().map(store::userJson).toList(),
                "count", store.users().size()));
            return;
        }
        Matcher userId = Pattern.compile("^/api/users/(\\d+)$").matcher(path);
        if (userId.matches() && "GET".equals(method)) {
            requireAdmin(user);
            Store.User found = store.user(Integer.parseInt(userId.group(1)));
            if (found == null) {
                json(exchange, 404, Json.map("error", "User not found"));
                return;
            }
            json(exchange, 200, store.userJson(found));
            return;
        }

        json(exchange, 404, Json.map("error", "Not found"));
    }

    private boolean serveStatic(HttpExchange exchange, String path) throws IOException {
        Path file = switch (path) {
            case "/pilot-applet.jar" -> webRoot.resolve("pilot-applet.jar");
            case "/styles.css" -> webRoot.resolve("styles.css");
            default -> null;
        };
        if (file == null || !Files.isRegularFile(file)) {
            return false;
        }
        byte[] bytes = Files.readAllBytes(file);
        String type = path.endsWith(".jar") ? "application/java-archive" : "text/css; charset=utf-8";
        exchange.getResponseHeaders().set("Content-Type", type);
        exchange.sendResponseHeaders(200, bytes.length);
        try (OutputStream os = exchange.getResponseBody()) {
            os.write(bytes);
        }
        return true;
    }

    private void page(HttpExchange exchange, Store.User user, String title, String body, String apiPath,
                      String screen, String token) throws IOException {
        html(exchange, 200, Html.layout(user, title, body, apiPath, screen, token));
    }

    private Store.User currentUser(HttpExchange exchange) {
        return store.userForSession(sessionToken(exchange));
    }

    private String sessionToken(HttpExchange exchange) {
        Headers headers = exchange.getRequestHeaders();
        String auth = headers.getFirst("Authorization");
        if (auth != null && auth.regionMatches(true, 0, "Bearer ", 0, 7)) {
            return auth.substring(7).trim();
        }
        String cookie = headers.getFirst("Cookie");
        if (cookie != null) {
            for (String part : cookie.split(";")) {
                String[] pair = part.trim().split("=", 2);
                if (pair.length == 2 && "PILOT_SESSION".equals(pair[0])) {
                    return pair[1];
                }
            }
        }
        return query(exchange, "session");
    }

    private static void requireStaff(Store.User user) {
        if (user == null || !user.staff()) {
            throw new IllegalArgumentException("You are not authorized to perform this action.");
        }
    }

    private static void requireAdmin(Store.User user) {
        if (user == null || !user.admin()) {
            throw new IllegalArgumentException("You are not authorized to perform this action.");
        }
    }

    private static String afterLogin(Store.User user) {
        return user.member() ? "/profile" : "/";
    }

    private static String query(HttpExchange exchange, String name) {
        String raw = exchange.getRequestURI().getRawQuery();
        if (raw == null) {
            return null;
        }
        return parseForm(raw).get(name);
    }

    private static Map<String, String> readForm(HttpExchange exchange) throws IOException {
        String contentType = header(exchange, "Content-Type");
        String body = new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
        if (contentType != null && contentType.contains("application/json")) {
            Map<String, Object> json = Json.object(body.isBlank() ? "{}" : body);
            Map<String, String> form = new HashMap<>();
            json.forEach((k, v) -> form.put(k, v == null ? null : String.valueOf(v)));
            return form;
        }
        return parseForm(body);
    }

    private static Map<String, Object> readJson(HttpExchange exchange) throws IOException {
        String body = new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
        if (body.isBlank()) {
            return Json.map();
        }
        return Json.object(body);
    }

    private static Map<String, String> parseForm(String body) {
        Map<String, String> form = new HashMap<>();
        if (body == null || body.isBlank()) {
            return form;
        }
        for (String pair : body.split("&")) {
            String[] parts = pair.split("=", 2);
            String key = urlDecode(parts[0]);
            String value = parts.length > 1 ? urlDecode(parts[1]) : "";
            form.put(key, value);
        }
        return form;
    }

    private static String nested(Map<String, String> form, String resource, String field) {
        String nested = form.get(resource + "[" + field + "]");
        if (nested != null) {
            return nested;
        }
        return form.get(field);
    }

    private static String first(Map<String, String> form, String... keys) {
        for (String key : keys) {
            if (form.get(key) != null) {
                return form.get(key);
            }
        }
        return null;
    }

    private static String urlDecode(String value) {
        return URLDecoder.decode(value.replace("+", "%20"), StandardCharsets.UTF_8);
    }

    private static String header(HttpExchange exchange, String name) {
        return exchange.getRequestHeaders().getFirst(name);
    }

    private static boolean wantsJson(HttpExchange exchange) {
        String path = exchange.getRequestURI().getPath();
        String accept = header(exchange, "Accept");
        return path.startsWith("/api/") || (accept != null && accept.contains("application/json"));
    }

    private static LocalDateTime parseTime(String value) {
        if (value == null || value.isBlank()) {
            return null;
        }
        String normalized = value.replace(" ", "T");
        try {
            if (normalized.length() == 16) {
                return LocalDateTime.parse(normalized);
            }
            return LocalDateTime.parse(normalized);
        } catch (DateTimeParseException ex) {
            throw new IllegalArgumentException("Invalid datetime: " + value);
        }
    }

    private static Integer parseInt(String value) {
        if (value == null || value.isBlank()) {
            return null;
        }
        return Integer.valueOf(value);
    }

    private static void html(HttpExchange exchange, int status, String body) throws IOException {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "text/html; charset=utf-8");
        exchange.sendResponseHeaders(status, bytes.length);
        try (OutputStream os = exchange.getResponseBody()) {
            os.write(bytes);
        }
    }

    private static void json(HttpExchange exchange, int status, Map<String, Object> body) throws IOException {
        byte[] bytes = Json.stringify(body).getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
        exchange.sendResponseHeaders(status, bytes.length);
        try (OutputStream os = exchange.getResponseBody()) {
            os.write(bytes);
        }
    }

    private static void text(HttpExchange exchange, int status, String body) throws IOException {
        byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
        exchange.getResponseHeaders().set("Content-Type", "text/plain; charset=utf-8");
        exchange.sendResponseHeaders(status, bytes.length);
        try (OutputStream os = exchange.getResponseBody()) {
            os.write(bytes);
        }
    }

    private static void redirect(HttpExchange exchange, String location) throws IOException {
        redirect(exchange, location, null);
    }

    private static void redirect(HttpExchange exchange, String location, String token) throws IOException {
        exchange.getResponseHeaders().set("Location", location);
        if (token != null) {
            exchange.getResponseHeaders().add("Set-Cookie", cookie(token));
        }
        exchange.sendResponseHeaders(302, -1);
        exchange.close();
    }

    private static String cookie(String token) {
        return "PILOT_SESSION=" + token + "; Path=/; HttpOnly";
    }
}
