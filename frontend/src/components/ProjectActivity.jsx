import { Activity, ClipboardList } from "lucide-react";

import { useResource } from "../hooks/useResource";
import { Empty, ErrorMessage, Loading } from "./Feedback";

const labels = {
  "project.created": "Created project",
  "project.updated": "Updated project",
  "member.added": "Added member",
  "member.removed": "Removed member",
  "task.created": "Created task",
  "task.updated": "Updated task",
  "task.deleted": "Deleted task",
  "task.status_changed": "Changed task status",
  "attachment.added": "Added attachment",
};

export default function ProjectActivity({ projectId, members, audit = false }) {
  const feed = useResource(`/projects/${projectId}/${audit ? "audit" : "activity"}`);
  if (feed.loading) return <Loading label={audit ? "Loading audit log…" : "Loading activity…"} />;
  if (feed.error) return <ErrorMessage message={feed.error} retry={feed.reload} />;
  if (!feed.data?.length) return <Empty title="No activity yet" />;
  const names = new Map(members?.map(({ user_id, name }) => [user_id, name]));
  const Icon = audit ? ClipboardList : Activity;
  return (
    <section className="panel grid gap-4 p-4 sm:p-6">
      <h2 className="section-title">{audit ? "Audit log" : "Recent activity"}</h2>
      <ol className="divide-y divide-line">
        {feed.data.map((event) => (
          <li className="flex flex-wrap items-center justify-between gap-3 py-3" key={event.id}>
            <div className="flex min-w-0 items-center gap-3">
              <span className="icon-tile shrink-0"><Icon size={17} aria-hidden="true" /></span>
              <div className="min-w-0">
                <p className="font-semibold">{labels[event.action] ?? event.action} · #{event.target_id}</p>
                <p className="break-words text-sm text-muted">
                  {names.get(event.actor_id) ?? `User #${event.actor_id}`}
                  {audit && ` · Event #${event.id}`}
                </p>
              </div>
            </div>
            <time className="text-sm text-muted" dateTime={event.created_at}>
              {new Date(event.created_at).toLocaleString()}
            </time>
          </li>
        ))}
      </ol>
    </section>
  );
}
