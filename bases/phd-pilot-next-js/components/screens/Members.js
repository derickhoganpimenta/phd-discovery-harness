"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { API, api, formPayload } from "@/lib/client";
import NavButton from "@/components/NavButton";
import { DataTable, PageHeader, StatusBadge } from "@/components/ui";

export function DashboardScreen() {
  const [counts, setCounts] = useState(null);
  useEffect(() => {
    Promise.all([
      api(API.members),
      api(API.memberships),
      api(API.classSessions),
    ]).then(([members, memberships, classes]) => {
      setCounts({
        members: members.count,
        memberships: memberships.count,
        class_sessions: classes.count,
      });
    }).catch(() => setCounts({ members: 0, memberships: 0, class_sessions: 0 }));
  }, []);
  return (
    <>
      <h1>Dashboard</h1>
      <p className="muted">Next.js membership portal. Screens fetch JSON from <code>/api</code>.</p>
      <div className="cards">
        <div className="stat"><strong>{counts?.members ?? "—"}</strong><span>Members</span></div>
        <div className="stat"><strong>{counts?.memberships ?? "—"}</strong><span>Memberships</span></div>
        <div className="stat"><strong>{counts?.class_sessions ?? "—"}</strong><span>Classes</span></div>
      </div>
    </>
  );
}

export function MembersList() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [rows, setRows] = useState([]);

  useEffect(() => {
    const q = searchParams.get("q") || "";
    setQuery(q);
    const path = q ? `${API.members}?q=${encodeURIComponent(q)}` : API.members;
    api(path).then((data) => setRows(data.members || [])).catch(() => setRows([]));
  }, [searchParams]);

  function onSearch(event) {
    event.preventDefault();
    const next = query.trim();
    router.push(next ? `/members?q=${encodeURIComponent(next)}` : "/members");
  }

  return (
    <>
      <PageHeader title="Members">
        <NavButton to="/members/new" className="btn">New Member</NavButton>
      </PageHeader>
      <form className="search" onSubmit={onSearch}>
        <input name="q" value={query} placeholder="Search by name or email..." onChange={(e) => setQuery(e.target.value)} />
        <button type="submit">Search</button>
      </form>
      <DataTable
        columns={["Name", "Email", "Phone", "Status"]}
        rows={rows.map((member) => ({
          id: member.id,
          cells: [member.name, member.email, member.phone || "—", <StatusBadge key="s" status={member.status} />],
        }))}
        onRowClick={(row) => router.push(`/members/${row.id}`)}
      />
    </>
  );
}

export function MemberForm({ member }) {
  const router = useRouter();
  const [alert, setAlert] = useState("");
  const editing = Boolean(member);

  async function onSubmit(event) {
    event.preventDefault();
    setAlert("");
    const body = formPayload(event.target);
    try {
      if (editing) {
        await api(`${API.members}/${member.id}`, { method: "PATCH", body });
        router.push(`/members/${member.id}`);
      } else {
        const created = await api(API.members, { method: "POST", body });
        router.push(`/members/${created.id}`);
      }
    } catch (error) {
      setAlert(error.message);
    }
  }

  return (
    <>
      <PageHeader title={editing ? "Edit Member" : "New Member"} />
      {alert ? <p className="flash alert">{alert}</p> : null}
      <form className="stack" onSubmit={onSubmit}>
        <label>First name <input name="member[first_name]" defaultValue={member?.first_name || ""} required /></label>
        <label>Last name <input name="member[last_name]" defaultValue={member?.last_name || ""} required /></label>
        <label>Email <input type="email" name="member[email]" defaultValue={member?.email || ""} required /></label>
        <label>Phone <input name="member[phone]" defaultValue={member?.phone || ""} /></label>
        <label>
          Status
          <select name="member[status]" defaultValue={member?.status || "active"}>
            <option value="active">active</option>
            <option value="inactive">inactive</option>
          </select>
        </label>
        <button type="submit">{editing ? "Update Member" : "Create Member"}</button>
      </form>
    </>
  );
}

export function MemberNew() {
  return <MemberForm />;
}

export function MemberEdit() {
  const params = useParams();
  const [member, setMember] = useState(null);
  useEffect(() => {
    api(`${API.members}/${params.id}`).then(setMember).catch(() => setMember(null));
  }, [params.id]);
  if (!member) return <p className="placeholder">Loading member…</p>;
  return <MemberForm member={member} />;
}

export function MemberDetail() {
  const params = useParams();
  const router = useRouter();
  const [member, setMember] = useState(null);
  const [memberships, setMemberships] = useState([]);
  const [classes, setClasses] = useState([]);

  useEffect(() => {
    api(`${API.members}/${params.id}`).then(setMember).catch(() => setMember(null));
    api(API.memberships).then((data) => setMemberships((data.memberships || []).filter((m) => String(m.member_id) === String(params.id))));
    api(API.classSessions).then((data) => setClasses((data.class_sessions || []).filter((s) => s.status === "scheduled")));
  }, [params.id]);

  async function enroll(event) {
    event.preventDefault();
    const body = formPayload(event.target);
    await api(API.enrollments, { method: "POST", body: { member_id: Number(params.id), class_session_id: Number(body.class_session_id) } });
    router.refresh();
    api(`${API.members}/${params.id}`).then(setMember);
  }

  if (!member) return <p className="placeholder">Loading member…</p>;
  return (
    <>
      <PageHeader title={member.name}>
        <NavButton to={`/members/${member.id}/edit`} className="btn">Edit</NavButton>
      </PageHeader>
      <p>{member.email} · {member.phone || "—"} · <StatusBadge status={member.status} /></p>
      <h2>Memberships</h2>
      <ul>
        {memberships.map((item) => (
          <li key={item.id}>
            <button type="button" className="ghost" onClick={() => router.push(`/memberships/${item.id}`)}>
              {item.plan_name} — {item.status}
            </button>
          </li>
        ))}
      </ul>
      <h2>Enroll in class</h2>
      <form className="search" onSubmit={enroll}>
        <input type="hidden" name="member_id" value={member.id} />
        <select name="class_session_id">
          {classes.map((session) => (
            <option key={session.id} value={session.id}>{session.title}</option>
          ))}
        </select>
        <button type="submit">Create Enrollment</button>
      </form>
    </>
  );
}

export function MembershipsList() {
  const router = useRouter();
  const [rows, setRows] = useState([]);
  useEffect(() => {
    api(API.memberships).then((data) => setRows(data.memberships || [])).catch(() => setRows([]));
  }, []);
  return (
    <>
      <PageHeader title="Memberships" />
      <DataTable
        columns={["ID", "Member", "Plan", "Status"]}
        rows={rows.map((item) => ({
          id: item.id,
          cells: [`#${item.id}`, item.member_name, item.plan_name, <StatusBadge key="s" status={item.status} />],
        }))}
        onRowClick={(row) => router.push(`/memberships/${row.id}`)}
      />
    </>
  );
}

export function MembershipDetail() {
  const params = useParams();
  const router = useRouter();
  const [item, setItem] = useState(null);
  useEffect(() => {
    api(`${API.memberships}/${params.id}`).then(setItem).catch(() => setItem(null));
  }, [params.id]);
  if (!item) return <p className="placeholder">Loading membership…</p>;
  return (
    <>
      <PageHeader title={`Membership #${item.id}`}>
        {item.status === "active" ? (
          <>
            <NavButton to={`/memberships/${item.id}/suspend`} className="btn">Suspend</NavButton>
            <NavButton to={`/memberships/${item.id}/cancel`} className="btn danger">Cancel</NavButton>
          </>
        ) : null}
        {item.status === "suspended" ? (
          <>
            <button type="button" onClick={async () => {
              await api(`${API.memberships}/${item.id}/reactivate`, { method: "POST", body: {} });
              router.push(`/memberships/${item.id}`);
            }}>Reactivate</button>
            <NavButton to={`/memberships/${item.id}/cancel`} className="btn danger">Cancel</NavButton>
          </>
        ) : null}
      </PageHeader>
      <p><StatusBadge status={item.status} /> {item.member_name} — {item.plan_name}</p>
      <p>Starts {item.starts_on}{item.suspension_reason ? ` · ${item.suspension_reason}` : ""}</p>
    </>
  );
}

export function MembershipSuspend() {
  const params = useParams();
  const router = useRouter();
  const [alert, setAlert] = useState("");

  async function onSubmit(event) {
    event.preventDefault();
    const body = formPayload(event.target);
    try {
      await api(`${API.memberships}/${params.id}/suspend`, { method: "POST", body: { reason: body.reason || body.suspension_reason } });
      router.push(`/memberships/${params.id}`);
    } catch (error) {
      setAlert(error.message);
    }
  }

  return (
    <>
      <h1>Suspend Membership</h1>
      <p>A reason is required.</p>
      {alert ? <p className="flash alert">{alert}</p> : null}
      <form className="stack" onSubmit={onSubmit}>
        <label>Reason <textarea name="reason" required rows={3} /></label>
        <input type="hidden" name="suspension_reason" />
        <button type="submit">Confirm Suspension</button>
        <NavButton to={`/memberships/${params.id}`} className="btn secondary">Cancel</NavButton>
      </form>
    </>
  );
}

export function MembershipCancel() {
  const params = useParams();
  const router = useRouter();

  async function onSubmit(event) {
    event.preventDefault();
    await api(`${API.memberships}/${params.id}/cancel`, { method: "POST", body: {} });
    router.push(`/memberships/${params.id}`);
  }

  return (
    <>
      <h1>Cancel Membership</h1>
      <form onSubmit={onSubmit}>
        <button type="submit">Confirm Cancellation</button>
        <NavButton to={`/memberships/${params.id}`} className="btn secondary">Go Back</NavButton>
      </form>
    </>
  );
}
