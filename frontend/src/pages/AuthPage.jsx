import { KeyRound, LayoutGrid, UsersRound } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { ErrorMessage } from "../components/Feedback";
import { useAuth } from "../context/AuthContext";
import { useSubmit } from "../hooks/useSubmit";
import { Brand } from "../layouts/AppLayout";
import { apiRequest } from "../services/api";

export default function AuthPage({ register = false }) {
  const { signIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const submission = useSubmit();

  function submit(event) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    const email = fields.email.trim();
    const password = fields.password;
    submission.run(async () => {
      if (register) {
        await apiRequest("/auth/register", {
          method: "POST", data: { name: fields.name.trim(), email, password },
        });
        navigate("/login", { replace: true, state: { registered: true, email, from: location.state?.from } });
      } else {
        await signIn({ email, password });
      }
    });
  }

  return (
    <main className="grid min-h-dvh lg:grid-cols-[minmax(23rem,2fr)_3fr]">
      <div className="auth-side flex flex-col justify-between gap-12 px-6 py-6 text-white sm:px-10 lg:min-h-dvh lg:px-12 lg:py-10">
        <div><Brand /></div>
        <div className="hidden max-w-sm lg:block">
          <div className="mb-6 flex items-center gap-2 text-[#9ae7d7]">
            <LayoutGrid size={20} aria-hidden="true" />
            <span className="text-sm font-semibold">Project management</span>
          </div>
          <p className="text-5xl font-semibold leading-[1.08] tracking-tight">Projects, tasks, and teams in one place.</p>
        </div>
        <div className="hidden items-center gap-2 text-sm text-[#c3d2e9] lg:flex"><UsersRound size={18} aria-hidden="true" /> ARTH Workspace</div>
      </div>
      <div className="grid place-items-center px-5 py-10 sm:px-10">
        <div className="w-full max-w-md">
          <span className="icon-tile mb-5"><KeyRound size={21} aria-hidden="true" /></span>
          <h1 className="page-title">{register ? "Create your account" : "Sign in to ARTH"}</h1>
          <p className="mt-2 text-muted">
            {register ? <>Already have an account? <Link className="text-link" to="/login" state={location.state}>Sign in</Link></> :
              <>New to ARTH? <Link className="text-link" to="/register" state={location.state}>Create an account</Link></>}
          </p>
          <form className="mt-7 grid gap-4" onSubmit={submit}>
            {location.state?.registered && !register && (
              <p role="status" className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">
                Account created. Sign in to open your workspace.
              </p>
            )}
            <ErrorMessage message={submission.error} />
            {register && (
              <label className="field">Name
                <input className="input" name="name" required maxLength={255} pattern=".*\S.*" autoComplete="name" />
              </label>
            )}
            <label className="field">Email
              <input className="input" name="email" type="email" required maxLength={320} autoComplete="email"
                defaultValue={register ? "" : location.state?.email} />
            </label>
            <label className="field">Password
              <input className="input" name="password" type="password" required minLength={register ? 12 : undefined}
                maxLength={128} autoComplete={register ? "new-password" : "current-password"}
                aria-describedby={register ? "password-hint" : undefined} />
              {register && <span id="password-hint" className="font-normal text-muted">Use at least 12 characters.</span>}
            </label>
            <button className="button button-primary mt-2 w-full" disabled={submission.busy}>
              {submission.busy ? "Please wait…" : register ? "Create account" : "Sign in"}
            </button>
          </form>
        </div>
      </div>
    </main>
  );
}
