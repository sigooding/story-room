"use client";
import { useRef, useState } from "react";
import {
  ArrowRight,
  BookOpen,
  BookText,
  Check,
  CheckCheck,
  ChevronRight,
  Clapperboard,
  Clock3,
  Eye,
  GitBranch,
  Lightbulb,
  Link2,
  MessageSquareText,
  Pencil,
  Pin,
  Plus,
  Save,
  ScrollText,
  ShieldCheck,
  Sparkles,
  UsersRound,
} from "lucide-react";
import type { Scene } from "@/lib/model";
import { useRoom } from "./room-context";
import { Badge, Button, Empty, PageHeading, Picture, relativeTime } from "./ui";

export function ScriptView() {
  const { project, selectedSceneId } = useRoom();
  const scene =
    project.scenes.find((s) => s.id === selectedSceneId) || project.scenes[0];
  return (
    <SceneEditor
      key={`${scene?.id || "empty"}:${scene?.updatedAt || ""}`}
      scene={scene}
    />
  );
}
function SceneEditor({ scene }: { scene: Scene | undefined }) {
  const {
    project: p,
    setSelectedSceneId,
    openModal,
    navigate,
    commit,
    busy,
    dirty,
    setDirty,
  } = useRoom();
  const [draft, setDraft] = useState<Scene | null>(scene || null);
  const [preview, setPreview] = useState(false);
  const editor = useRef<HTMLTextAreaElement>(null);
  const update = (values: Partial<Scene>) => {
    setDraft((d) => (d ? { ...d, ...values } : null));
    setDirty(true);
  };
  const save = async () => {
    if (!draft) return false;
    const ok = await commit(
      { type: "scene.save", scene: draft },
      "Scene saved. Linked shots are flagged if continuity changed.",
    );
    if (ok) setDirty(false);
    return ok;
  };
  const selectScene = (id: string) => {
    if (dirty && !window.confirm("Leave this scene without saving your edits?"))
      return;
    setDirty(false);
    setSelectedSceneId(id);
  };
  const insert = (value: string) => {
    if (!draft) return;
    const pos = editor.current?.selectionStart ?? draft.content.length;
    update({
      content: draft.content.slice(0, pos) + value + draft.content.slice(pos),
    });
    requestAnimationFrame(() => {
      editor.current?.focus();
      editor.current?.setSelectionRange(pos + value.length, pos + value.length);
    });
  };
  return (
    <>
      <PageHeading
        eyebrow="STORY & SCRIPT"
        title="The story, in your words."
        subtitle="A place for the first line, the difficult scene, and everything in between."
      >
        <Button onClick={() => openModal({ type: "project" })}>
          <BookOpen size={15} />
          Import writing
        </Button>
        <Button variant="primary" onClick={() => openModal({ type: "scene" })}>
          <Plus size={16} />
          New scene
        </Button>
      </PageHeading>
      {!scene || !draft ? (
        <Empty
          title="A page with possibility."
          description="Start with a scene, paste something you’ve already written, or import a Fountain script. Your writing is accepted by default."
        >
          <Button
            variant="primary"
            onClick={() => openModal({ type: "scene" })}
          >
            <Plus size={15} />
            Write a scene
          </Button>
        </Empty>
      ) : (
        <div className="script-workspace">
          <aside className="scene-rail">
            <div className="scene-rail-heading">
              <span>YOUR SCENES</span>
              <span>{p.scenes.length}</span>
            </div>
            {p.scenes.map((s, i) => (
              <button
                className={`scene-nav ${s.id === scene.id ? "selected" : ""}`}
                key={s.id}
                onClick={() => selectScene(s.id)}
              >
                <span>{String(i + 1).padStart(2, "0")}</span>
                <div>
                  <strong>{s.title}</strong>
                  <small>
                    <i className={s.status} />
                    {s.status === "accepted" ? "Accepted" : "Draft"} ·{" "}
                    {s.content.trim()
                      ? s.content.trim().split(/\s+/).length
                      : 0}{" "}
                    words
                  </small>
                </div>
                <ChevronRight size={13} />
              </button>
            ))}
            <button
              className="scene-add"
              onClick={() => openModal({ type: "scene" })}
            >
              <Plus size={15} />
              Add a scene
            </button>
            <div className="rail-note">
              <FeatherIcon />
              <p>
                Follow the story.
                <br />
                You can find its shape later.
              </p>
            </div>
          </aside>
          <section className="script-panel">
            <div className="script-panel-top">
              <div>
                <span className="eyebrow">
                  SCENE {String(p.scenes.indexOf(scene) + 1).padStart(2, "0")}
                </span>
                <input
                  className="scene-title-input"
                  aria-label="Scene title"
                  disabled={busy}
                  value={draft.title}
                  onChange={(e) => update({ title: e.target.value })}
                />
              </div>
              <div className="editor-actions">
                <select
                  aria-label="Scene acceptance status"
                  disabled={busy}
                  value={draft.status}
                  onChange={(e) =>
                    update({ status: e.target.value as Scene["status"] })
                  }
                >
                  <option value="accepted">Accepted</option>
                  <option value="draft">Draft</option>
                </select>
                <Button
                  variant="primary"
                  disabled={!dirty || busy}
                  loading={busy}
                  onClick={() => void save()}
                >
                  <Save size={14} />
                  {dirty ? "Save scene" : "Saved"}
                </Button>
              </div>
            </div>
            <div className="script-toolbar">
              <div>
                <button
                  disabled={preview || busy}
                  onClick={() => insert("\n\n")}
                >
                  Action
                </button>
                <button
                  disabled={preview || busy}
                  onClick={() => insert("\n\nCHARACTER\n")}
                >
                  Character
                </button>
                <button
                  disabled={preview || busy}
                  onClick={() => insert("\n\nCHARACTER\nYour dialogue here.")}
                >
                  Dialogue
                </button>
              </div>
              <button
                className={preview ? "selected" : ""}
                onClick={() => setPreview(!preview)}
              >
                <Eye size={14} />
                {preview ? "Back to editing" : "Screenplay view"}
              </button>
            </div>
            <div className="screenplay-paper">
              <input
                className="screenplay-heading-input"
                aria-label="Scene heading"
                disabled={busy}
                value={draft.heading}
                onChange={(e) => update({ heading: e.target.value })}
              />
              {preview ? (
                <div className="screenplay-render">
                  {draft.content.split("\n\n").map((block, i) => (
                    <p
                      className={
                        /^[A-Z][A-Z .’'-]+\n/.test(block)
                          ? "dialogue-block"
                          : ""
                      }
                      key={i}
                    >
                      {block}
                    </p>
                  ))}
                </div>
              ) : (
                <textarea
                  ref={editor}
                  className="screenplay-editor"
                  aria-label="Scene script"
                  disabled={busy}
                  value={draft.content}
                  onChange={(e) => update({ content: e.target.value })}
                  spellCheck
                  onKeyDown={(e) => {
                    if ((e.ctrlKey || e.metaKey) && e.key === "s") {
                      e.preventDefault();
                      void save();
                    }
                  }}
                  placeholder="An action. A character. A line that changes everything…"
                />
              )}
            </div>
            <div className="script-bottom">
              <span>
                {draft.content.trim()
                  ? draft.content.trim().split(/\s+/).length
                  : 0}{" "}
                words<span className="dot-separator">·</span>
                {dirty ? "Changes not saved yet" : "Saved to your project"}
              </span>
              <span>FOUNTAIN FRIENDLY</span>
            </div>
            <div className="scene-tools">
              <Button
                onClick={async () => {
                  if (!dirty || (await save())) navigate("directing", scene.id);
                }}
              >
                <Sparkles size={15} />
                Explore this scene
                <ArrowRight size={14} />
              </Button>
              <Button
                onClick={async () => {
                  if (!dirty || (await save())) {
                    setSelectedSceneId(scene.id);
                    openModal({ type: "shot" });
                  }
                }}
              >
                <Clapperboard size={15} />
                Add a linked shot
              </Button>
            </div>
          </section>
        </div>
      )}
      {scene && (
        <div className="scene-connections">
          <span>
            <Link2 size={14} />
            Connected to this scene
          </span>
          <button onClick={() => navigate("canon")}>
            {p.facts.filter((f) => f.sceneId === scene.id).length} canon facts
            <ArrowRight size={12} />
          </button>
          <button onClick={() => navigate("directing", scene.id)}>
            {p.takes.filter((t) => t.sceneId === scene.id).length} takes
            <ArrowRight size={12} />
          </button>
          <button onClick={() => navigate("shots", scene.id)}>
            {p.shots.filter((s) => s.sceneId === scene.id).length} shots
            <ArrowRight size={12} />
          </button>
        </div>
      )}
    </>
  );
}
function FeatherIcon() {
  return <BookText size={22} strokeWidth={1.3} />;
}

export function CharactersView() {
  const { project: p, openModal } = useRoom();
  const [tab, setTab] = useState("profiles");
  const findName = (id: string) =>
    p.characters.find((c) => c.id === id)?.name || "Unknown character";
  return (
    <>
      <PageHeading
        eyebrow="CHARACTERS & RELATIONSHIPS"
        title="People, with a little more to them."
        subtitle="Find their voices. Understand their connections. Keep track of what they know."
      >
        <Button
          variant="primary"
          onClick={() =>
            openModal({
              type: tab === "relationships" ? "relationship" : "character",
            })
          }
        >
          <Plus size={16} />
          {tab === "relationships" ? "Add relationship" : "Add character"}
        </Button>
      </PageHeading>
      <div className="tabs">
        {[
          ["profiles", "Character profiles", p.characters.length],
          ["relationships", "Relationships", p.relationships.length],
          [
            "knowledge",
            "Knowledge ledger",
            p.characters.reduce((n, c) => n + c.knowledge.length, 0),
          ],
        ].map(([id, title, count]) => (
          <button
            key={id}
            className={tab === id ? "active" : ""}
            onClick={() => setTab(String(id))}
          >
            {title}
            <span>{count}</span>
          </button>
        ))}
      </div>
      {tab === "profiles" &&
        (p.characters.length ? (
          <div className="character-grid">
            {p.characters.map((c, i) => (
              <article className="character-card card" key={c.id}>
                <div className={`character-portrait portrait-${i % 3}`}>
                  {c.image ? (
                    <Picture
                      src={c.image}
                      alt={`Reference portrait for ${c.name}`}
                    />
                  ) : (
                    <span className="portrait-initial">{c.name.charAt(0)}</span>
                  )}
                  <span className="portrait-caption">CHARACTER STUDY</span>
                  <button
                    className="portrait-edit"
                    aria-label={`Edit ${c.name}`}
                    onClick={() => openModal({ type: "character", id: c.id })}
                  >
                    <Pencil size={14} />
                  </button>
                </div>
                <div className="character-card-body">
                  <h3>{c.name}</h3>
                  <span className="character-subrole">
                    {c.role || "A role still unfolding"}
                  </span>
                  <p>
                    {c.description ||
                      "Add a few words about the person behind the name."}
                  </p>
                  {c.voice && (
                    <div className="profile-note">
                      <MessageSquareText size={14} />
                      <div>
                        <span>THEIR VOICE</span>
                        <p>{c.voice}</p>
                      </div>
                    </div>
                  )}
                  {c.objective && (
                    <div className="profile-note">
                      <ArrowRight size={14} />
                      <div>
                        <span>WHAT THEY WANT</span>
                        <p>{c.objective}</p>
                      </div>
                    </div>
                  )}
                  <div className="character-card-footer">
                    <button
                      onClick={() => openModal({ type: "character", id: c.id })}
                    >
                      Open profile
                      <ArrowRight size={13} />
                    </button>
                    <button
                      onClick={() => {
                        setTab("knowledge");
                      }}
                    >
                      {c.knowledge.length} things known
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        ) : (
          <Empty
            title="Who’s in your story?"
            description="A name and a little curiosity are enough. Every other field is optional."
          >
            <Button
              variant="primary"
              onClick={() => openModal({ type: "character" })}
            >
              Add your first character
            </Button>
          </Empty>
        ))}
      {tab === "relationships" && (
        <>
          <div className="info-strip">
            <GitBranch size={17} />
            <span>
              A relationship is personal. A narrative role is structural.
              “Sister” and “antagonist” belong in different places.
            </span>
          </div>
          {p.relationships.length ? (
            <div className="relationship-list">
              {p.relationships.map((r) => (
                <article className="relationship-card card" key={r.id}>
                  <div className="relationship-people">
                    <span>{findName(r.fromId)}</span>
                    <div>
                      <i />
                      <Badge tone="gray">{r.label}</Badge>
                      <i />
                    </div>
                    <span>{findName(r.toId)}</span>
                  </div>
                  <p>{r.history || "Their history is still unwritten."}</p>
                  {r.evolves && (
                    <div className="relationship-evolution">
                      <GitBranch size={14} />
                      <span>{r.evolves}</span>
                    </div>
                  )}
                  <button
                    className="text-button"
                    onClick={() =>
                      openModal({ type: "relationship", id: r.id })
                    }
                  >
                    Edit connection
                    <Pencil size={13} />
                  </button>
                </article>
              ))}
            </div>
          ) : (
            <Empty
              title="No one exists in isolation."
              description="Add two characters, then give their connection a name and a history."
            >
              <Button onClick={() => openModal({ type: "relationship" })}>
                Connect two characters
              </Button>
            </Empty>
          )}
        </>
      )}
      {tab === "knowledge" && (
        <>
          <div className="info-strip">
            <ShieldCheck size={17} />
            <span>
              Knowing and believing are different things. Only accepted
              revelations enter this ledger; discarded takes never do.
            </span>
          </div>
          <div className="ledger-list">
            {p.characters.map((c) => (
              <section className="ledger-character card" key={c.id}>
                <div className="ledger-heading">
                  <span className="mini-avatar">{c.name.charAt(0)}</span>
                  <h3>{c.name}</h3>
                  <Button
                    variant="ghost"
                    onClick={() => openModal({ type: "knowledge", id: c.id })}
                  >
                    <Plus size={14} />
                    Add knowledge
                  </Button>
                </div>
                {c.knowledge.length ? (
                  c.knowledge.map((k) => (
                    <div className="knowledge-row" key={k.id}>
                      <Badge tone={k.kind === "knows" ? "green" : "amber"}>
                        {k.kind === "knows" ? "Knows" : "Believes"}
                      </Badge>
                      <div>
                        <strong>{k.text}</strong>
                        <p>
                          {k.source || "Source not recorded"}
                          {k.sceneId &&
                            ` · ${p.scenes.find((s) => s.id === k.sceneId)?.title || "Linked scene"}`}
                          {k.beatId && " · Pinned beat"}
                        </p>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="quiet-copy">
                    Nothing recorded yet. The unknown can be a useful place to
                    start.
                  </p>
                )}
              </section>
            ))}
          </div>
        </>
      )}
    </>
  );
}

export function CanonView() {
  const { project: p, openModal, commit, busy } = useRoom();
  const [tab, setTab] = useState("facts");
  const open = p.threads.filter((t) => t.status === "open").length;
  return (
    <>
      <PageHeading
        eyebrow="CANON & CONTINUITY"
        title="The things you’ve made true."
        subtitle="A shared memory for your story. Possibilities stay possibilities until you decide otherwise."
      >
        {tab !== "decisions" && (
          <Button
            variant="primary"
            onClick={() =>
              openModal({
                type:
                  tab === "facts"
                    ? "fact"
                    : tab === "threads"
                      ? "thread"
                      : "twist",
              })
            }
          >
            <Plus size={16} />
            {tab === "facts"
              ? "Pin a fact"
              : tab === "threads"
                ? "Add a thread"
                : "Add a possibility"}
          </Button>
        )}
      </PageHeading>
      <div className="tabs">
        {[
          ["facts", "Accepted canon", p.facts.length],
          ["threads", "Story threads", open],
          ["twists", "Twist bank", p.twists.length],
          ["decisions", "Decision log", p.decisions.length],
        ].map(([id, title, count]) => (
          <button
            key={id}
            className={tab === id ? "active" : ""}
            onClick={() => setTab(String(id))}
          >
            {title}
            <span>{count}</span>
          </button>
        ))}
      </div>
      {tab === "facts" && (
        <>
          <div className="info-strip green">
            <ShieldCheck size={17} />
            <span>
              This is the accepted version of your world. Revisions are allowed,
              with a recorded reason and a review flag on affected shots.
            </span>
          </div>
          {p.facts.length ? (
            <div className="canon-list card">
              {p.facts.map((f) => (
                <div className="canon-row" key={f.id}>
                  <span className="canon-pin">
                    <Pin size={15} />
                  </span>
                  <div className="canon-row-main">
                    <p>{f.text}</p>
                    <span>
                      {f.kind === "revelation" ? "Revelation" : "Story fact"}
                      {f.sceneId &&
                        ` · ${p.scenes.find((s) => s.id === f.sceneId)?.title || "Linked scene"}`}
                    </span>
                  </div>
                  <Badge>Accepted</Badge>
                  <button
                    className="icon-button"
                    aria-label={`Revise fact: ${f.text}`}
                    onClick={() => openModal({ type: "fact", id: f.id })}
                  >
                    <Pencil size={14} />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <Empty
              title="Nothing presumed. Everything chosen."
              description="Pin a story fact or accept a revelation from a take to build your canon."
            >
              <Button onClick={() => openModal({ type: "fact" })}>
                Pin the first fact
              </Button>
            </Empty>
          )}
        </>
      )}
      {tab === "threads" && (
        <>
          <div className="info-strip">
            <Link2 size={17} />
            <span>
              Questions worth coming back to. Not every thread needs an answer
              yet.
            </span>
          </div>
          {p.threads.length ? (
            <div className="thread-grid">
              {p.threads.map((t) => (
                <article className={`thread-card card ${t.status}`} key={t.id}>
                  <div>
                    <span className="thread-icon">
                      {t.status === "open" ? (
                        <Link2 size={18} />
                      ) : (
                        <CheckCheck size={18} />
                      )}
                    </span>
                    <Badge tone={t.status === "open" ? "amber" : "green"}>
                      {t.status === "open" ? "Unresolved" : "Resolved"}
                    </Badge>
                  </div>
                  <h3>{t.text}</h3>
                  <p>
                    {p.scenes.find((s) => s.id === t.sceneId)?.title ||
                      "Across the story"}
                  </p>
                  <div className="thread-actions">
                    <button
                      className="text-button"
                      onClick={() => openModal({ type: "thread", id: t.id })}
                    >
                      Edit
                      <Pencil size={12} />
                    </button>
                    <Button
                      disabled={busy}
                      onClick={() =>
                        void commit(
                          {
                            type: "thread.save",
                            thread: {
                              ...t,
                              status: t.status === "open" ? "resolved" : "open",
                            },
                          },
                          t.status === "open"
                            ? "Thread resolved."
                            : "Thread reopened.",
                        )
                      }
                    >
                      {t.status === "open" ? (
                        <Check size={13} />
                      ) : (
                        <Link2 size={13} />
                      )}
                      {t.status === "open" ? "Resolve thread" : "Reopen"}
                    </Button>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <Empty
              title="Leave yourself a question."
              description="An unanswered question can be the most interesting thing in the room."
            >
              <Button onClick={() => openModal({ type: "thread" })}>
                Add a story thread
              </Button>
            </Empty>
          )}
        </>
      )}
      {tab === "twists" && (
        <>
          <div className="info-strip amber">
            <Lightbulb size={18} />
            <span>
              An unsprung twist is not canon and is never included in the AI’s
              accepted context. Spring it deliberately when the story is ready.
            </span>
          </div>
          {p.twists.length ? (
            <div className="thread-grid">
              {p.twists.map((t) => (
                <article className="thread-card card" key={t.id}>
                  <div>
                    <Sparkles size={19} />
                    <Badge
                      tone={
                        t.status === "sprung"
                          ? "green"
                          : t.status === "discarded"
                            ? "gray"
                            : "purple"
                      }
                    >
                      {t.status === "possibility"
                        ? "Just a possibility"
                        : t.status === "sprung"
                          ? "Sprung · canon"
                          : "Set aside"}
                    </Badge>
                  </div>
                  <h3>{t.text}</h3>
                  <p>
                    {p.scenes.find((s) => s.id === t.sceneId)?.title ||
                      "Scene not chosen"}
                  </p>
                  <Button
                    onClick={() => openModal({ type: "twist", id: t.id })}
                  >
                    {t.status === "possibility"
                      ? "Consider this twist"
                      : "Review twist"}
                    <ArrowRight size={14} />
                  </Button>
                </article>
              ))}
            </div>
          ) : (
            <Empty
              title="Keep a possibility in your pocket."
              description="A twist is optional. Save an idea here without making it part of the story."
            >
              <Button onClick={() => openModal({ type: "twist" })}>
                Save a possibility
              </Button>
            </Empty>
          )}
        </>
      )}
      {tab === "decisions" && (
        <div className="decision-list card">
          <div className="decision-intro">
            <ScrollText size={20} />
            <div>
              <h3>A record, not a rewrite.</h3>
              <p>
                Actions are recorded as they happen. Reasons appear only when
                you provide one.
              </p>
            </div>
          </div>
          {p.decisions
            .slice()
            .reverse()
            .map((d) => (
              <div className="decision-row" key={d.id}>
                <span className="decision-marker" />
                <div>
                  <strong>{d.action}</strong>
                  <p>{d.detail}</p>
                  {d.reason && <blockquote>Your reason: {d.reason}</blockquote>}
                </div>
                <time title={d.at}>{relativeTime(d.at)}</time>
              </div>
            ))}
        </div>
      )}
    </>
  );
}
