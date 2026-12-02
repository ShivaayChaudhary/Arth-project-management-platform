import { AlertCircle, Inbox, LoaderCircle } from "lucide-react";

export function Loading({ label = "Loading…" }) {
  return (
    <div className="panel flex min-h-36 items-center justify-center gap-2 text-muted" role="status">
      <LoaderCircle className="animate-spin" size={18} aria-hidden="true" />
      {label}
    </div>
  );
}

export function ErrorMessage({ message, retry }) {
  if (!message) return null;
  return (
    <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-900" role="alert">
      <AlertCircle size={18} className="mt-px shrink-0" aria-hidden="true" />
      <div className="grow">
        {message}
        {retry && <button className="ml-2 font-semibold underline" onClick={retry}>Try again</button>}
      </div>
    </div>
  );
}

export function Empty({ title, children, action }) {
  return (
    <div className="panel grid justify-items-center gap-3 px-6 py-12 text-center">
      <span className="icon-tile"><Inbox size={22} aria-hidden="true" /></span>
      <h2 className="font-semibold">{title}</h2>
      {children && <p className="max-w-md text-sm text-muted">{children}</p>}
      {action}
    </div>
  );
}
