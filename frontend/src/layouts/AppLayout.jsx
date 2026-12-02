import { FolderKanban, LayoutDashboard, Layers3, LogOut } from "lucide-react";
import { Link, NavLink, Outlet } from "react-router-dom";

import { ErrorMessage } from "../components/Feedback";
import { useAuth } from "../context/AuthContext";
import { useSubmit } from "../hooks/useSubmit";

export function Brand() {
  return (
    <Link to="/" className="inline-flex items-center gap-3 font-bold tracking-wide" aria-label="ARTH home">
      <span className="grid size-9 place-items-center rounded-xl bg-[#83e4d3] text-[#122d36]">
        <Layers3 size={20} aria-hidden="true" />
      </span>
      <span className="text-xl">ARTH</span>
    </Link>
  );
}

export default function AppLayout() {
  const { user, signOut } = useAuth();
  const logout = useSubmit();

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
      <aside className="flex flex-wrap items-center justify-between gap-3 bg-[#152238] px-4 py-4 text-white sm:px-6 lg:sticky lg:top-0 lg:h-dvh lg:flex-col lg:flex-nowrap lg:items-stretch lg:justify-start lg:px-4 lg:py-7">
        <div className="lg:px-3"><Brand /></div>
        <nav aria-label="Main navigation" className="order-3 flex w-full gap-1 lg:order-none lg:mt-8 lg:flex-col">
          <NavLink to="/" end className="nav-link"><LayoutDashboard size={18} aria-hidden="true" /> Dashboard</NavLink>
          <NavLink to="/projects" className="nav-link"><FolderKanban size={18} aria-hidden="true" /> Projects</NavLink>
        </nav>
        <div className="flex min-w-0 items-center gap-2 lg:mt-auto lg:border-t lg:border-white/15 lg:pt-4">
          <div className="grid size-9 shrink-0 place-items-center rounded-full bg-[#2b405b] text-sm font-bold text-[#a8e7db]" aria-hidden="true">
            {user.name.trim().slice(0, 1).toUpperCase()}
          </div>
          <div className="min-w-0 max-w-28 grow sm:max-w-44">
            <p className="truncate text-sm font-semibold" title={user.name}>{user.name}</p>
            <p className="text-xs text-[#b8c5d8]">User ID {user.id}</p>
          </div>
          <button className="icon-button text-[#cdd8e8] hover:bg-white/10" type="button"
            disabled={logout.busy} aria-label="Sign out" title="Sign out" onClick={() => logout.run(signOut)}>
            <LogOut size={18} aria-hidden="true" />
          </button>
        </div>
      </aside>
      <main id="main" className="min-w-0 px-4 py-7 sm:px-8 sm:py-10 xl:px-12">
        <div className="mx-auto grid max-w-[90rem] content-start gap-6">
          <ErrorMessage message={logout.error} />
          <Outlet />
        </div>
      </main>
    </div>
  );
}
