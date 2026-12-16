"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { API, api, formPayload } from "@/lib/client";
import NavButton from "@/components/NavButton";
import { DataTable, PageHeader, StatusBadge } from "@/components/ui";

export function ClassesList() {
  const router = useRouter();
  const [rows, setRows] = useState([]);
  useEffect(() => {
    api(API.classSessions).then((data) => setRows(data.class_sessions || [])).catch(() => setRows([]));
  }, []);
  return (
    <>
      <PageHeader title="Classes">
        <NavButton to="/class_sessions/new" className="btn">New Class</NavButton>
      </PageHeader>
      <DataTable
        columns={["Title", "Starts", "Capacity", "Status"]}
        rows={rows.map((item) => ({
          id: item.id,
          cells: [item.title, item.starts_at, item.capacity, <StatusBadge key="s" status={item.status} />],
        }))}
        onRowClick={(row) => router.push(`/class_sessions/${row.id}`)}
      />
    </>
  );
}

function ClassForm({ session }) {
  const router = useRouter();
  const [alert, setAlert] = useState("");
  const editing = Boolean(session);

  async function onSubmit(event) {
    event.preventDefault();
    const body = formPayload(event.target);
    try {
      if (editing) {
        await api(`${API.classSessions}/${session.id}`, { method: "PATCH", body });
        router.push(`/class_sessions/${session.id}`);
      } else {
        const created = await api(API.classSessions, { method: "POST", body });
        router.push(`/class_sessions/${created.id}`);
      }
    } catch (error) {
      setAlert(error.message);
    }
  }

  return (
    <>
      <PageHeader title={editing ? "Edit Class" : "New Class"} />
      {alert ? <p className="flash alert">{alert}</p> : null}
      <form className="stack" onSubmit={onSubmit}>
        <label>Title <input name="class_session[title]" defaultValue={session?.title || ""} required /></label>
        <label>Description <textarea name="class_session[description]" defaultValue={session?.description || ""} /></label>
        <label>Starts at <input type="datetime-local" name="class_session[starts_at]" defaultValue={(session?.starts_at || "").replace(" ", "T").slice(0, 16)} required /></label>
        <label>Ends at <input type="datetime-local" name="class_session[ends_at]" defaultValue={(session?.ends_at || "").replace(" ", "T").slice(0, 16)} required /></label>
        <label>Capacity <input type="number" name="class_session[capacity]" defaultValue={session?.capacity || 10} required /></label>
        <button type="submit">{editing ? "Update Class" : "Create Class"}</button>
      </form>
    </>
  );
}

export function ClassNew() {
  return <ClassForm />;
}

export function ClassEdit() {
  const params = useParams();
  const [session, setSession] = useState(null);
  useEffect(() => {
    api(`${API.classSessions}/${params.id}`).then(setSession).catch(() => setSession(null));
  }, [params.id]);
  if (!session) return <p className="placeholder">Loading class…</p>;
  return <ClassForm session={session} />;
}

export function ClassDetail() {
  const params = useParams();
  const router = useRouter();
  const [session, setSession] = useState(null);
  const [members, setMembers] = useState([]);

  useEffect(() => {
    api(`${API.classSessions}/${params.id}`).then(setSession).catch(() => setSession(null));
    api(API.members).then((data) => setMembers((data.members || []).filter((m) => m.status === "active"))).catch(() => setMembers([]));
  }, [params.id]);

  async function enroll(event) {
    event.preventDefault();
    const body = formPayload(event.target);
    await api(API.enrollments, { method: "POST", body: { member_id: Number(body.member_id), class_session_id: Number(params.id) } });
    api(`${API.classSessions}/${params.id}`).then(setSession);
  }

  async function complete() {
    await api(`${API.classSessions}/${params.id}/complete`, { method: "POST", body: {} });
    api(`${API.classSessions}/${params.id}`).then(setSession);
  }

  if (!session) return <p className="placeholder">Loading class…</p>;
  return (
    <>
      <PageHeader title={session.title}>
        {session.status === "scheduled" ? (
          <>
            <NavButton to={`/class_sessions/${session.id}/edit`} className="btn">Edit</NavButton>
            <NavButton to={`/class_sessions/${session.id}/cancel`} className="btn danger">Cancel</NavButton>
            <button type="button" onClick={complete}>Complete</button>
          </>
        ) : null}
      </PageHeader>
      <p><StatusBadge status={session.status} /></p>
      <p>{session.description}</p>
      <p>{session.starts_at} — {session.ends_at} · capacity {session.capacity}</p>
      <h2>Enroll member</h2>
      <form className="search" onSubmit={enroll}>
        <input type="hidden" name="class_session_id" value={session.id} />
        <select name="member_id">
          {members.map((member) => (
            <option key={member.id} value={member.id}>{member.name}</option>
          ))}
        </select>
        <button type="submit">Create Enrollment</button>
      </form>
    </>
  );
}

export function ClassCancel() {
  const params = useParams();
  const router = useRouter();
  const [alert, setAlert] = useState("");

  async function onSubmit(event) {
    event.preventDefault();
    const body = formPayload(event.target);
    try {
      await api(`${API.classSessions}/${params.id}/cancel`, {
        method: "POST",
        body: {
          cancellation_reason: body.cancellation_reason,
          notify_members: body.notify_members === "1" || body.notify_members === "on",
        },
      });
      router.push(`/class_sessions/${params.id}`);
    } catch (error) {
      setAlert(error.message);
    }
  }

  return (
    <>
      <h1>Cancel Class</h1>
      <p>A cancellation reason is required.</p>
      {alert ? <p className="flash alert">{alert}</p> : null}
      <form className="stack" onSubmit={onSubmit}>
        <label>Cancellation Reason <textarea name="cancellation_reason" required rows={3} /></label>
        <label className="check"><input type="checkbox" name="notify_members" value="1" /> Notify enrolled members?</label>
        <button type="submit">Confirm Cancellation</button>
        <NavButton to={`/class_sessions/${params.id}`} className="btn secondary">Go Back</NavButton>
      </form>
    </>
  );
}

export function NotificationsList() {
  const router = useRouter();
  const [rows, setRows] = useState([]);
  useEffect(() => {
    api(API.notificationLogs).then((data) => setRows(data.notification_logs || [])).catch(() => setRows([]));
  }, []);
  return (
    <>
      <PageHeader title="Notification Logs" />
      <DataTable
        columns={["Subject", "Member", "Status"]}
        rows={rows.map((item) => ({
          id: item.id,
          cells: [item.subject, item.member_name, <StatusBadge key="s" status={item.status} />],
        }))}
        onRowClick={(row) => router.push(`/notification_logs/${row.id}`)}
      />
    </>
  );
}

export function NotificationDetail() {
  const params = useParams();
  const [item, setItem] = useState(null);
  useEffect(() => {
    api(`${API.notificationLogs}/${params.id}`).then(setItem).catch(() => setItem(null));
  }, [params.id]);
  if (!item) return <p className="placeholder">Loading…</p>;
  return (
    <>
      <h1>{item.subject}</h1>
      <p>{item.member_name} · <StatusBadge status={item.status} /></p>
      <p>{item.body}</p>
    </>
  );
}

export function UsersList() {
  const router = useRouter();
  const [rows, setRows] = useState([]);
  useEffect(() => {
    api(API.users).then((data) => setRows(data.users || [])).catch(() => setRows([]));
  }, []);
  return (
    <>
      <PageHeader title="Users" />
      <DataTable
        columns={["Name", "Email", "Role"]}
        rows={rows.map((item) => ({
          id: item.id,
          cells: [item.name, item.email, item.role],
        }))}
        onRowClick={(row) => router.push(`/users/${row.id}`)}
      />
    </>
  );
}

export function UserDetail() {
  const params = useParams();
  const [item, setItem] = useState(null);
  useEffect(() => {
    api(`${API.users}/${params.id}`).then(setItem).catch(() => setItem(null));
  }, [params.id]);
  if (!item) return <p className="placeholder">Loading…</p>;
  return (
    <>
      <h1>{item.name}</h1>
      <p>{item.email} · role {item.role}</p>
    </>
  );
}

export function ProfileScreen() {
  const [user, setUser] = useState(null);
  const [member, setMember] = useState(null);
  const [classes, setClasses] = useState([]);
  useEffect(() => {
    api(API.session).then(async (data) => {
      setUser(data.user);
      if (data.user?.member_id) {
        const detail = await api(`${API.members}/${data.user.member_id}`).catch(() => null);
        setMember(detail);
      }
      const list = await api(API.classSessions);
      setClasses(list.class_sessions || []);
    });
  }, []);
  return (
    <>
      <h1>My Profile</h1>
      <p>{user?.name} · {user?.email}</p>
      {member ? <p>{member.name} · <StatusBadge status={member.status} /></p> : <p className="muted">No member record is linked to this account.</p>}
      <h2>Classes</h2>
      <ul>
        {classes.slice(0, 8).map((session) => (
          <li key={session.id}>{session.title} — {session.status}</li>
        ))}
      </ul>
    </>
  );
}
