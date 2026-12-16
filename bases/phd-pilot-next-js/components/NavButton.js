"use client";

import { useRouter } from "next/navigation";

export default function NavButton({ to, children, className = "nav-btn" }) {
  const router = useRouter();
  return (
    <button type="button" className={className} onClick={() => router.push(to)}>
      {children}
    </button>
  );
}
