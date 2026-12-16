"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import ClientOnly from "@/components/ClientOnly";
import NavButton from "@/components/NavButton";
import { API, api } from "@/lib/client";

export default function AppShell({ children }) {
  return (
    <ClientOnly>
      <Shell>{children}</Shell>
    </ClientOnly>
  );
}

function Shell({ children }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState(null);

  useEffect(() => {
    api(API.session)
      .then((data) => {
        setUser(data.user);
        if (data.user?.role === "member" && pathname !== "/profile" && !pathname.startsWith("/class_sessions")) {
          router.replace("/profile");
        }
      })
      .catch(() => {
        window.location.assign("/login");
      });
  }, [pathname, router]);

  async function signOut() {
    await api(API.session, { method: "DELETE" }).catch(() => {});
    window.location.assign("/login");
  }

  const staff = user && user.role !== "member";
  const admin = user?.role === "admin";

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">Pilot Next.js</div>
        {staff ? (
          <>
            <NavButton to="/">Dashboard</NavButton>
            <NavButton to="/members">Members</NavButton>
            <NavButton to="/memberships">Memberships</NavButton>
            <NavButton to="/class_sessions">Classes</NavButton>
            {admin ? (
              <>
                <NavButton to="/users">Users</NavButton>
                <NavButton to="/notification_logs">Notification Logs</NavButton>
              </>
            ) : null}
          </>
        ) : (
          <>
            <NavButton to="/profile">My Profile</NavButton>
            <NavButton to="/class_sessions">Classes</NavButton>
          </>
        )}
        <div className="userbar">
          <div>{user?.name}</div>
          <button type="button" className="ghost" onClick={signOut}>Sign out</button>
        </div>
      </aside>
      <main className="main">{children}</main>
    </div>
  );
}
