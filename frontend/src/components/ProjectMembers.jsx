import { useState } from "react";
import { UserPlus, UsersRound } from "lucide-react";

import { useAuth } from "../context/AuthContext";
import { useSubmit } from "../hooks/useSubmit";
import { Empty, ErrorMessage, Loading } from "./Feedback";

export default function ProjectMembers({ project, members, onRemove }) {
  const { request, user } = useAuth();
  const [notice, setNotice] = useState("");
  const submission = useSubmit();
  const isOwner = user.id === project.owner_id;
  const path = `/projects/${project.id}/members`;

  function addMember(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const id = Number(new FormData(form).get("user_id"));
    setNotice("");
    submission.run(async () => {
      const added = await request(path, { method: "POST", data: { user_id: id } });
      form.reset();
      setNotice(`${added.name} was added.`);
      members.reload();
    });
  }

  function removeMember(member) {
    setNotice("");
    submission.run(async () => {
      await request(`${path}/${member.user_id}`, { method: "DELETE" });
      setNotice(`${member.name} was removed.`);
      members.reload();
      onRemove();
    });
  }

  return (
    <section className="panel grid content-start gap-4 p-4 sm:p-5" aria-labelledby="members-heading">
      <div className="flex items-center gap-2">
        <UsersRound size={19} aria-hidden="true" className="text-accent" />
        <h2 className="section-title" id="members-heading">Members</h2>
      </div>
      {isOwner && (
        <form className="flex flex-wrap items-end gap-2" onSubmit={addMember}>
          <label className="field min-w-32 grow">User ID
            <input className="input" name="user_id" type="number" inputMode="numeric" required min={1} max={2147483647} step={1} />
          </label>
          <button className="button button-secondary min-h-11" disabled={submission.busy}>
            <UserPlus size={17} aria-hidden="true" /> Add
          </button>
        </form>
      )}
      {notice && <p className="text-sm font-semibold text-accent" role="status">{notice}</p>}
      <ErrorMessage message={submission.error} />
      <ErrorMessage message={members.error} retry={members.reload} />
      {members.loading && <Loading label="Loading members…" />}
      {members.data?.length === 0 && <Empty title="No members found" />}
      {Boolean(members.data?.length) && (
        <ul className="divide-y divide-line">
          {members.data.map((member) => (
            <li className="flex items-center gap-2 py-3" key={member.user_id}>
              <div className="grid size-8 shrink-0 place-items-center rounded-full bg-[#e5f1ef] text-sm font-bold text-accent" aria-hidden="true">
                {member.name.trim().slice(0, 1).toUpperCase()}
              </div>
              <div className="min-w-0 grow">
                <p className="break-words text-sm font-semibold">{member.name}</p>
                <p className="text-xs text-muted">
                  {member.user_id === project.owner_id && "Owner · "}ID {member.user_id}
                </p>
              </div>
              {isOwner && member.user_id !== project.owner_id && (
                <button className="button button-secondary px-2.5 text-red-700" type="button"
                  aria-label={`Remove ${member.name}`} disabled={submission.busy} onClick={() => removeMember(member)}>
                  Remove
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
