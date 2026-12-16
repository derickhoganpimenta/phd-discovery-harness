package com.pilot.server;

import java.util.List;
import java.util.Map;

final class Html {
    private Html() {}

    static String layout(Store.User user, String title, String body, String apiPath, String appletScreen, String token) {
        StringBuilder nav = new StringBuilder();
        if (user != null) {
            nav.append("<nav class=\"navbar\"><div class=\"nav-inner\">");
            nav.append("<a class=\"brand\" href=\"/\">PhD Pilot Applet</a><ul>");
            if (user.staff()) {
                nav.append(navLink("Dashboard", "/"));
                nav.append(navLink("Members", "/members"));
                nav.append(navLink("Memberships", "/memberships"));
                nav.append(navLink("Classes", "/class_sessions"));
                if (user.admin()) {
                    nav.append(navLink("Users", "/users"));
                    nav.append(navLink("Notification Logs", "/notification_logs"));
                }
            } else {
                nav.append(navLink("My Profile", "/profile"));
                nav.append(navLink("Classes", "/class_sessions"));
            }
            nav.append("</ul><div class=\"nav-right\"><span>")
                .append(esc(user.name)).append("</span>")
                .append("<form method=\"post\" action=\"/logout\"><button type=\"submit\">Sign out</button></form>")
                .append("</div></div></nav>");
        }
        String applet = appletBlock(appletScreen, token);
        String bootstrap = apiPath == null ? "" : """
            <p id="api-status" class="api-status">Loading backend API…</p>
            <script>
              fetch('%s' + location.search, {credentials:'same-origin'})
                .then(function(r){ return r.json(); })
                .then(function(data){
                  var keys = ['members','memberships','class_sessions','notification_logs','users','enrollments'];
                  var count = 0;
                  for (var i=0;i<keys.length;i++){ if (Array.isArray(data[keys[i]])) { count = data[keys[i]].length; break; } }
                  if (!count && data.id) { count = 1; }
                  document.getElementById('api-status').textContent = 'Backend API reachable (' + count + ' records)';
                })
                .catch(function(){ document.getElementById('api-status').textContent = 'Backend API unavailable'; });
            </script>
            """.formatted(apiPath);
        return """
            <!DOCTYPE html>
            <html lang="en">
            <head>
              <meta charset="utf-8">
              <title>%s — PhD Pilot Applet</title>
              <link rel="stylesheet" href="/styles.css">
            </head>
            <body class="legacy_embedded">
              %s
              <main class="container">
                %s
                %s
                %s
              </main>
            </body>
            </html>
            """.formatted(esc(title), nav, body, applet, bootstrap);
    }

    static String login(String alert, String email) {
        String alertHtml = alert == null ? "" : "<p class=\"flash alert\">" + esc(alert) + "</p>";
        return """
            <!DOCTYPE html>
            <html lang="en">
            <head>
              <meta charset="utf-8">
              <title>Sign In — PhD Pilot Applet</title>
              <link rel="stylesheet" href="/styles.css">
            </head>
            <body class="login-body">
              <div class="card login-card">
                <h1>PhD Pilot Applet</h1>
                <p class="muted">Membership &amp; Class Management Portal</p>
                %s
                <form method="post" action="/session" class="stack">
                  <label>Email
                    <input type="email" name="email" id="email" value="%s" required autofocus>
                  </label>
                  <label>Password
                    <input type="password" name="password" id="password" required>
                  </label>
                  <button type="submit">Sign In</button>
                </form>
              </div>
            </body>
            </html>
            """.formatted(alertHtml, esc(email == null ? "" : email));
    }

    static String dashboard(Store store, Store.User user) {
        Map<String, Integer> counts = store.dashboardCounts();
        return """
            <h1>Dashboard</h1>
            <p class="muted">Java applet membership portal. The embedded applet talks to the JSON backend at <code>/api</code>.</p>
            <div class="cards">
              <div class="stat"><strong>%d</strong><span>Members</span></div>
              <div class="stat"><strong>%d</strong><span>Memberships</span></div>
              <div class="stat"><strong>%d</strong><span>Classes</span></div>
              <div class="stat"><strong>%d</strong><span>Active enrollments</span></div>
            </div>
            """.formatted(counts.get("members"), counts.get("memberships"),
            counts.get("class_sessions"), counts.get("enrollments"));
    }

    static String membersIndex(Store store, String query) {
        List<Store.Member> members = store.searchMembers(query);
        StringBuilder rows = new StringBuilder();
        for (Store.Member member : members) {
            rows.append("<tr><td><a href=\"/members/").append(member.id).append("\">")
                .append(esc(member.fullName())).append("</a></td><td>")
                .append(esc(member.email)).append("</td><td>")
                .append(esc(member.phone == null ? "—" : member.phone)).append("</td><td>")
                .append(badge(member.status)).append("</td></tr>");
        }
        return """
            <div class="page-header"><h1>Members</h1><a class="btn" href="/members/new">New Member</a></div>
            <form method="get" action="/members" class="search">
              <input type="search" name="q" value="%s" placeholder="Search by name or email...">
              <button type="submit">Search</button>
            </form>
            <table><thead><tr><th>Name</th><th>Email</th><th>Phone</th><th>Status</th></tr></thead>
            <tbody>%s</tbody></table>
            """.formatted(esc(query == null ? "" : query), rows);
    }

    static String memberNew(String alert, Map<String, String> values) {
        return memberForm("/members", "New Member", alert, values, false);
    }

    static String memberEdit(Store.Member member, String alert) {
        return memberForm("/members/" + member.id, "Edit Member", alert, Map.of(
            "first_name", member.firstName,
            "last_name", member.lastName,
            "email", member.email,
            "phone", member.phone == null ? "" : member.phone,
            "status", member.status
        ), true);
    }

    static String memberShow(Store store, Store.Member member) {
        StringBuilder memberships = new StringBuilder();
        for (Store.Membership membership : store.membershipsFor(member.id)) {
            memberships.append("<li><a href=\"/memberships/").append(membership.id).append("\">")
                .append(esc(store.membershipJson(membership).get("plan_name") + " — " + membership.status))
                .append("</a></li>");
        }
        StringBuilder enrollments = new StringBuilder();
        for (Store.Enrollment enrollment : store.enrollmentsForMember(member.id)) {
            enrollments.append("<li>").append(esc(String.valueOf(store.enrollmentJson(enrollment).get("class_title"))))
                .append(" — ").append(badge(enrollment.status));
            if ("active".equals(enrollment.status)) {
                enrollments.append(" <form class=\"inline\" method=\"post\" action=\"/enrollments/")
                    .append(enrollment.id).append("/cancel\"><button type=\"submit\">Cancel enrollment</button></form>");
            }
            enrollments.append("</li>");
        }
        StringBuilder classOptions = new StringBuilder();
        for (Store.ClassSession session : store.classSessions()) {
            if ("scheduled".equals(session.status)) {
                classOptions.append("<option value=\"").append(session.id).append("\">")
                    .append(esc(session.title)).append("</option>");
            }
        }
        return """
            <div class="page-header"><h1>%s</h1><a class="btn" href="/members/%d/edit">Edit</a></div>
            <p>%s · %s · %s</p>
            <h2>Memberships</h2><ul>%s</ul>
            <h2>Enrollments</h2><ul>%s</ul>
            <h2>Enroll in class</h2>
            <form method="post" action="/members/%d/enrollments">
              <input type="hidden" name="member_id" value="%d">
              <select name="class_session_id">%s</select>
              <button type="submit">Create Enrollment</button>
            </form>
            """.formatted(esc(member.fullName()), member.id, esc(member.email),
            esc(member.phone == null ? "—" : member.phone), badge(member.status),
            memberships, enrollments, member.id, member.id, classOptions);
    }

    static String membershipsIndex(Store store) {
        StringBuilder rows = new StringBuilder();
        for (Store.Membership membership : store.memberships()) {
            Map<String, Object> json = store.membershipJson(membership);
            rows.append("<tr><td><a href=\"/memberships/").append(membership.id).append("\">#")
                .append(membership.id).append("</a></td><td>")
                .append(esc(String.valueOf(json.get("member_name")))).append("</td><td>")
                .append(esc(String.valueOf(json.get("plan_name")))).append("</td><td>")
                .append(badge(membership.status)).append("</td></tr>");
        }
        return """
            <div class="page-header"><h1>Memberships</h1></div>
            <table><thead><tr><th>ID</th><th>Member</th><th>Plan</th><th>Status</th></tr></thead>
            <tbody>%s</tbody></table>
            """.formatted(rows);
    }

    static String membershipShow(Store store, Store.Membership membership) {
        Map<String, Object> json = store.membershipJson(membership);
        StringBuilder actions = new StringBuilder();
        if ("active".equals(membership.status)) {
            actions.append("<a class=\"btn\" href=\"/memberships/").append(membership.id).append("/suspend\">Suspend</a> ");
            actions.append("<a class=\"btn danger\" href=\"/memberships/").append(membership.id).append("/cancel\">Cancel</a>");
        } else if ("suspended".equals(membership.status)) {
            actions.append("<form class=\"inline\" method=\"post\" action=\"/memberships/")
                .append(membership.id).append("/reactivate\"><button type=\"submit\">Reactivate</button></form> ");
            actions.append("<a class=\"btn danger\" href=\"/memberships/").append(membership.id).append("/cancel\">Cancel</a>");
        }
        return """
            <div class="page-header"><h1>Membership #%d</h1><div>%s</div></div>
            <p><span class="badge status">%s</span> %s — %s</p>
            <p>Starts %s%s</p>
            """.formatted(membership.id, actions, esc(membership.status),
            esc(String.valueOf(json.get("member_name"))), esc(String.valueOf(json.get("plan_name"))),
            esc(membership.startsOn.toString()),
            membership.suspensionReason == null ? "" : "<p>Reason: " + esc(membership.suspensionReason) + "</p>");
    }

    static String membershipSuspend(Store.Membership membership) {
        return """
            <h1>Suspend Membership</h1>
            <p>A reason is required.</p>
            <form method="post" action="/memberships/%d/suspend" class="stack">
              <label>Reason
                <textarea name="reason" required rows="3"></textarea>
              </label>
              <input type="hidden" name="suspension_reason" value="">
              <button type="submit">Confirm Suspension</button>
              <a class="btn secondary" href="/memberships/%d">Cancel</a>
            </form>
            """.formatted(membership.id, membership.id);
    }

    static String membershipCancel(Store.Membership membership) {
        return """
            <h1>Cancel Membership</h1>
            <form method="post" action="/memberships/%d/cancel">
              <button type="submit">Confirm Cancellation</button>
              <a class="btn secondary" href="/memberships/%d">Go Back</a>
            </form>
            """.formatted(membership.id, membership.id);
    }

    static String classesIndex(Store store) {
        StringBuilder rows = new StringBuilder();
        for (Store.ClassSession session : store.classSessions()) {
            rows.append("<tr><td><a href=\"/class_sessions/").append(session.id).append("\">")
                .append(esc(session.title)).append("</a></td><td>")
                .append(esc(session.startsAt.toString())).append("</td><td>")
                .append(session.capacity).append("</td><td>")
                .append(badge(session.status)).append("</td></tr>");
        }
        return """
            <div class="page-header"><h1>Classes</h1><a class="btn" href="/class_sessions/new">New Class</a></div>
            <table><thead><tr><th>Title</th><th>Starts</th><th>Capacity</th><th>Status</th></tr></thead>
            <tbody>%s</tbody></table>
            """.formatted(rows);
    }

    static String classNew(String alert, Map<String, String> values) {
        return classForm("/class_sessions", "New Class", alert, values, false);
    }

    static String classEdit(Store.ClassSession session, String alert) {
        return classForm("/class_sessions/" + session.id, "Edit Class", alert, Map.of(
            "title", session.title,
            "description", session.description == null ? "" : session.description,
            "starts_at", session.startsAt.toString(),
            "ends_at", session.endsAt.toString(),
            "capacity", String.valueOf(session.capacity)
        ), true);
    }

    static String classShow(Store store, Store.ClassSession session) {
        StringBuilder actions = new StringBuilder();
        if ("scheduled".equals(session.status)) {
            actions.append("<a class=\"btn\" href=\"/class_sessions/").append(session.id).append("/edit\">Edit</a> ");
            actions.append("<a class=\"btn danger\" href=\"/class_sessions/").append(session.id).append("/cancel\">Cancel</a> ");
            actions.append("<form class=\"inline\" method=\"post\" action=\"/class_sessions/")
                .append(session.id).append("/complete\"><button type=\"submit\">Complete</button></form>");
        }
        StringBuilder enrollments = new StringBuilder();
        for (Store.Enrollment enrollment : store.enrollmentsForClass(session.id)) {
            enrollments.append("<li>").append(esc(String.valueOf(store.enrollmentJson(enrollment).get("member_name"))))
                .append(" — ").append(badge(enrollment.status)).append("</li>");
        }
        StringBuilder memberOptions = new StringBuilder();
        for (Store.Member member : store.searchMembers(null)) {
            if ("active".equals(member.status)) {
                memberOptions.append("<option value=\"").append(member.id).append("\">")
                    .append(esc(member.fullName())).append("</option>");
            }
        }
        return """
            <div class="page-header"><h1>%s</h1><div>%s</div></div>
            <p class="badge status">%s</p>
            <p>%s</p>
            <p>%s — %s · capacity %d</p>
            <h2>Enrollments</h2><ul>%s</ul>
            <h2>Enroll member</h2>
            <form method="post" action="/class_sessions/%d/enrollments">
              <input type="hidden" name="class_session_id" value="%d">
              <select name="member_id">%s</select>
              <button type="submit">Create Enrollment</button>
            </form>
            """.formatted(esc(session.title), actions, esc(session.status),
            esc(session.description == null ? "" : session.description),
            esc(session.startsAt.toString()), esc(session.endsAt.toString()), session.capacity,
            enrollments, session.id, session.id, memberOptions);
    }

    static String classCancel(Store.ClassSession session) {
        return """
            <h1>Cancel Class</h1>
            <p>A cancellation reason is required.</p>
            <form method="post" action="/class_sessions/%d/cancel" class="stack">
              <label>Cancellation Reason
                <textarea name="cancellation_reason" required rows="3"></textarea>
              </label>
              <label class="check"><input type="checkbox" name="notify_members" value="1"> Notify enrolled members?</label>
              <button type="submit">Confirm Cancellation</button>
              <a class="btn secondary" href="/class_sessions/%d">Go Back</a>
            </form>
            """.formatted(session.id, session.id);
    }

    static String notificationsIndex(Store store) {
        StringBuilder rows = new StringBuilder();
        for (Store.NotificationLog log : store.notificationLogs()) {
            Map<String, Object> json = store.notificationJson(log);
            rows.append("<tr><td><a href=\"/notification_logs/").append(log.id).append("\">")
                .append(esc(log.subject)).append("</a></td><td>")
                .append(esc(String.valueOf(json.get("member_name")))).append("</td><td>")
                .append(badge(log.status)).append("</td></tr>");
        }
        return """
            <h1>Notification Logs</h1>
            <table><thead><tr><th>Subject</th><th>Member</th><th>Status</th></tr></thead>
            <tbody>%s</tbody></table>
            """.formatted(rows);
    }

    static String notificationShow(Store store, Store.NotificationLog log) {
        Map<String, Object> json = store.notificationJson(log);
        return """
            <h1>%s</h1>
            <p>%s · %s</p>
            <p>%s</p>
            """.formatted(esc(log.subject), esc(String.valueOf(json.get("member_name"))),
            badge(log.status), esc(log.body));
    }

    static String usersIndex(Store store) {
        StringBuilder rows = new StringBuilder();
        for (Store.User user : store.users()) {
            rows.append("<tr><td><a href=\"/users/").append(user.id).append("\">")
                .append(esc(user.name)).append("</a></td><td>")
                .append(esc(user.email)).append("</td><td>")
                .append(esc(user.role)).append("</td></tr>");
        }
        return """
            <h1>Users</h1>
            <table><thead><tr><th>Name</th><th>Email</th><th>Role</th></tr></thead>
            <tbody>%s</tbody></table>
            """.formatted(rows);
    }

    static String userShow(Store.User user) {
        return """
            <h1>%s</h1>
            <p>%s · role %s</p>
            """.formatted(esc(user.name), esc(user.email), esc(user.role));
    }

    static String profile(Store store, Store.User user) {
        Store.Member member = store.memberForUser(user);
        if (member == null) {
            return "<h1>My Profile</h1><p>No member record is linked to this account.</p>";
        }
        return """
            <h1>My Profile</h1>
            <p>%s · %s · %s</p>
            <h2>Memberships</h2>
            <ul>%s</ul>
            <h2>Enrollments</h2>
            <ul>%s</ul>
            """.formatted(esc(member.fullName()), esc(member.email), badge(member.status),
            memberItems(store, member.id), enrollmentItems(store, member.id));
    }

    private static String memberItems(Store store, int memberId) {
        StringBuilder out = new StringBuilder();
        for (Store.Membership membership : store.membershipsFor(memberId)) {
            out.append("<li>").append(esc(String.valueOf(store.membershipJson(membership).get("plan_name"))))
                .append(" — ").append(badge(membership.status)).append("</li>");
        }
        return out.toString();
    }

    private static String enrollmentItems(Store store, int memberId) {
        StringBuilder out = new StringBuilder();
        for (Store.Enrollment enrollment : store.enrollmentsForMember(memberId)) {
            out.append("<li>").append(esc(String.valueOf(store.enrollmentJson(enrollment).get("class_title"))))
                .append(" — ").append(badge(enrollment.status)).append("</li>");
        }
        return out.toString();
    }

    private static String memberForm(String action, String title, String alert, Map<String, String> values, boolean edit) {
        String alertHtml = alert == null ? "" : "<p class=\"flash alert\">" + esc(alert) + "</p>";
        String status = values.getOrDefault("status", "active");
        return """
            <h1>%s</h1>
            %s
            <form method="post" action="%s" class="stack">
              <label>First name <input name="member[first_name]" value="%s" required></label>
              <label>Last name <input name="member[last_name]" value="%s" required></label>
              <label>Email <input type="email" name="member[email]" value="%s" required></label>
              <label>Phone <input name="member[phone]" value="%s"></label>
              <label>Status
                <select name="member[status]">
                  <option value="active"%s>active</option>
                  <option value="inactive"%s>inactive</option>
                </select>
              </label>
              <button type="submit">%s</button>
            </form>
            """.formatted(esc(title), alertHtml, action,
            esc(values.getOrDefault("first_name", "")),
            esc(values.getOrDefault("last_name", "")),
            esc(values.getOrDefault("email", "")),
            esc(values.getOrDefault("phone", "")),
            "active".equals(status) ? " selected" : "",
            "inactive".equals(status) ? " selected" : "",
            edit ? "Update Member" : "Create Member");
    }

    private static String classForm(String action, String title, String alert, Map<String, String> values, boolean edit) {
        String alertHtml = alert == null ? "" : "<p class=\"flash alert\">" + esc(alert) + "</p>";
        return """
            <h1>%s</h1>
            %s
            <form method="post" action="%s" class="stack">
              <label>Title <input name="class_session[title]" value="%s" required></label>
              <label>Description <textarea name="class_session[description]">%s</textarea></label>
              <label>Starts at <input type="datetime-local" name="class_session[starts_at]" value="%s" required></label>
              <label>Ends at <input type="datetime-local" name="class_session[ends_at]" value="%s" required></label>
              <label>Capacity <input type="number" name="class_session[capacity]" value="%s" required></label>
              <button type="submit">%s</button>
            </form>
            """.formatted(esc(title), alertHtml, action,
            esc(values.getOrDefault("title", "")),
            esc(values.getOrDefault("description", "")),
            esc(values.getOrDefault("starts_at", "").replace(" ", "T")),
            esc(values.getOrDefault("ends_at", "").replace(" ", "T")),
            esc(values.getOrDefault("capacity", "10")),
            edit ? "Update Class" : "Create Class");
    }

    private static String appletBlock(String screen, String token) {
        String safeScreen = screen == null ? "dashboard" : screen;
        String safeToken = token == null ? "" : token;
        return """
            <section class="applet-shell">
              <h2>Java Applet</h2>
              <p class="muted">Native applet UI (Playwright cannot click inside it). Discovery uses captured <code>/api</code> traffic.</p>
              <applet code="com.pilot.applet.PilotApplet" archive="/pilot-applet.jar" width="960" height="480">
                <param name="backendUrl" value="/api">
                <param name="screen" value="%s">
                <param name="sessionToken" value="%s">
              </applet>
              <object type="application/x-java-applet" width="960" height="480">
                <param name="code" value="com.pilot.applet.PilotApplet">
                <param name="archive" value="/pilot-applet.jar">
                <param name="backendUrl" value="/api">
                <param name="screen" value="%s">
                <param name="sessionToken" value="%s">
              </object>
            </section>
            """.formatted(esc(safeScreen), esc(safeToken), esc(safeScreen), esc(safeToken));
    }

    private static String navLink(String label, String href) {
        return "<li><a href=\"" + href + "\">" + esc(label) + "</a></li>";
    }

    static String badge(String status) {
        return "<span class=\"badge status\">" + esc(status) + "</span>";
    }

    static String flash(String notice) {
        if (notice == null || notice.isBlank()) {
            return "";
        }
        return "<p class=\"flash notice\">" + esc(notice) + "</p>";
    }

    static String esc(String value) {
        if (value == null) {
            return "";
        }
        return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\"", "&quot;");
    }
}
