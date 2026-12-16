"use client";

import { useState } from "react";
import { API, api, formPayload } from "@/lib/client";

export default function LoginForm() {
  const [alert, setAlert] = useState("");

  async function onSubmit(event) {
    event.preventDefault();
    setAlert("");
    try {
      await api(API.session, { method: "POST", body: formPayload(event.target) });
      window.location.assign("/");
    } catch (error) {
      setAlert(error.message || "Invalid email or password.");
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <h1>PhD Pilot Next.js</h1>
        <p className="muted">Membership &amp; Class Management Portal</p>
        {alert ? <p className="flash alert">{alert}</p> : null}
        <form method="post" className="stack" onSubmit={onSubmit}>
          <label>
            Email
            <input type="email" name="email" id="email" required autoFocus />
          </label>
          <label>
            Password
            <input type="password" name="password" id="password" required />
          </label>
          <button type="submit">Sign In</button>
        </form>
      </div>
    </div>
  );
}
