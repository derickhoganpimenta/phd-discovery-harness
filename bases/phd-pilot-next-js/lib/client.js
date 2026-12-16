export const API = {
  session: "/api/session",
  members: "/api/members",
  memberships: "/api/memberships",
  classSessions: "/api/class_sessions",
  notificationLogs: "/api/notification_logs",
  users: "/api/users",
  enrollments: "/api/enrollments",
  membershipPlans: "/api/membership_plans",
};

export async function api(path, options = {}) {
  const init = { credentials: "same-origin", ...options };
  if (init.body && typeof init.body === "object" && !(init.body instanceof FormData)) {
    init.headers = { "Content-Type": "application/json", ...(init.headers || {}) };
    init.body = JSON.stringify(init.body);
  }
  const response = await fetch(path, init);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || "Request failed");
    error.status = response.status;
    error.data = data;
    throw error;
  }
  return data;
}

export function formPayload(form) {
  const data = new FormData(form);
  const body = {};
  for (const [key, value] of data.entries()) {
    body[key] = value;
    const nested = key.match(/^(\w+)\[(\w+)\]$/);
    if (nested) body[nested[2]] = value;
  }
  return body;
}
