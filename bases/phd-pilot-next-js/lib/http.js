import { NextResponse } from "next/server";
import { store } from "@/lib/store";

export function json(data, status = 200, extra = {}) {
  const response = NextResponse.json(data, { status });
  if (extra.cookie) {
    response.cookies.set("PILOT_SESSION", extra.cookie, { httpOnly: true, path: "/" });
  }
  if (extra.clearCookie) {
    response.cookies.set("PILOT_SESSION", "", { httpOnly: true, path: "/", maxAge: 0 });
  }
  return response;
}

export function fail(message, status = 422) {
  return json({ error: message }, status);
}

export function currentUser(request) {
  const bearer = request.headers.get("authorization");
  const headerToken = bearer?.toLowerCase().startsWith("bearer ") ? bearer.slice(7).trim() : null;
  const token = headerToken || request.cookies.get("PILOT_SESSION")?.value;
  return store.userForSession(token);
}

export function requireUser(request) {
  const user = currentUser(request);
  if (!user) {
    const error = new Error("Sign in required");
    error.status = 401;
    throw error;
  }
  return user;
}

export function requireStaff(user) {
  if (!user || (user.role !== "admin" && user.role !== "operator")) {
    const error = new Error("You are not authorized to perform this action.");
    error.status = 403;
    throw error;
  }
}

export function requireAdmin(user) {
  if (!user || user.role !== "admin") {
    const error = new Error("You are not authorized to perform this action.");
    error.status = 403;
    throw error;
  }
}

export async function readBody(request) {
  const contentType = request.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    const text = await request.text();
    return text ? JSON.parse(text) : {};
  }
  const form = await request.formData().catch(() => null);
  if (!form) return {};
  const body = {};
  for (const [key, value] of form.entries()) {
    body[key] = String(value);
    const nested = key.match(/^(\w+)\[(\w+)\]$/);
    if (nested) {
      body[nested[2]] = String(value);
    }
  }
  return body;
}

export function pick(body, ...keys) {
  for (const key of keys) {
    if (body[key] != null && body[key] !== "") return body[key];
  }
  return undefined;
}
