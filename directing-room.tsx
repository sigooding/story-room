"use client";
import { useRef, useState } from "react";
import {
  ArrowRight,
  Check,
  ChevronDown,
  Clapperboard,
  Columns2,
  CornerDownRight,
  Lightbulb,
  MessageSquareText,
  Pause,
  Pin,
  Play,
  Plus,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Undo2,
  X,
} from "lucide-react";
import { type Take, type Beat, now, uid } from "@/lib/model";
import { useRoom } from "./room-context";
import { Badge, Button, Empty, Modal, PageHeading } from "./ui";

export function DirectingRoom() {
  const {
    project: p,
    selectedSceneId,
    setSelectedSceneId,
    commit,
    busy,
    providerConnected,
    generate,
    notify,
    openModal,
  } = useRoom();
  const scene = p.scenes.find((s) => s.id === selectedSceneId) || p.scenes[0];
  const [tab, setTab] = useState("playground");
  const [filter, setFilter] = useState("proposal");
  const [opening, setOpening] = useState("");
  const [reply, setReply] = useState("");
  const [manualReply, setManualReply] = useState(false);
  const [speaker, setSpeaker] = useState(p.characters[0]?.name || "Director");
  const [replySpeaker, setReplySpeaker] = useState(
    p.characters[1]?.name || "Action",
  );
  const [direction, setDirection] = useState("");
  const [title, setTitle] = useState("");
  const [activeTakeId, setActiveTakeId] = useState<string>();
  const [reveal, setReveal] = useState("");
  const [revealKind, setRevealKind] = useState<"knows" | "believes">("knows");
  const [learners, setLearners] = useState<string[]>([]);
  const [running, setRunning] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const composer = useRef<HTMLTextAreaElement>(null);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [comparing, setComparing] = useState(false);
  const [review, setReview] = useState<{
    take: Take;
    beatIds: string[];
  } | null>(null);
  const [reason, setReason] = useState("");
  const all = p.takes
    .filter((t) => !scene || t.sceneId === scene.id)
    .slice()
    .reverse();
  const visible = all.filter((t) => filter === "all" || t.status === filter);
  const pin = async (take: Take, beatIds: string[]) => {
    if (take.warnings.length) {
      setReview({ take, beatIds });
      setReason("");
      return;
    }
    await commit(
      { type: "take.pin", takeId: take.id, beatIds },
      "Pinned to the accepted scene. Only the selected beats and revelations were added.",
    );
  };
  const saveManual = async () => {
    if (!scene || !opening.trim()) return;
    const beats: Beat[] = [
      {
        id: uid(),
        speaker: speaker === "Director" ? "Action" : speaker,
        text: opening.trim(),
        pinned: false,
        revelation: null,
      },
    ];
    if (reply.trim())
      beats.push({
        id: uid(),
        speaker: replySpeaker,
        text: reply.trim(),
        pinned: false,
        revelation: null,
      });
    if (reveal.trim())
      beats[beats.length - 1].revelation = {
        text: reveal.trim(),
        characterIds: learners,
        kind: revealKind,
      };
    const take: Take = {
      id: uid(),
      sceneId: scene.id,
      title: title.trim() || `A new possibility · Take ${p.takes.length + 1}`,
      direction,
      beats,
      source: "user",
      status: "proposal",
      createdAt: now(),
      warnings: [],
    };
    if (
      await commit(
        { type: "take.save", take },
        "Take saved as a proposal. Pin only what you want to keep.",
      )
    ) {
      setOpening("");
      setReply("");
      setReveal("");
      setTitle("");
      setActiveTakeId(undefined);
      setFilter("proposal");
    }
  };
  const ask = async (mode: "choices" | "beat" | "run") => {
    if (!scene) return;
    if (!providerConnected) {
      openModal({ type: "settings" });
      return;
    }
    controller.current = new AbortController();
    setRunning(true);
    const ids = await generate(
      {
        sceneId: scene.id,
        direction:
          direction ||
          "Continue naturally from this line, in the characters’ established voices.",
        openingLine: opening,
        speaker,
        mode,
        activeTakeId,
      },
      controller.current.signal,
    );
    setRunning(false);
    if (ids.length) {
      setFilter("proposal");
      setTab("playground");
    }
  };
  const retake = (take: Take) => {
    setOpening(take.beats[0]?.text || "");
    setSpeaker(take.beats[0]?.speaker || "Director");
    setReply(
      take.beats
        .slice(1)
        .map(
          (b) =>
            `${b.speaker !== take.beats[1]?.speaker ? b.speaker + ": " : ""}${b.text}`,
        )
        .join("\n\n"),
    );
    setReplySpeaker(
      take.beats[1]?.speaker || p.characters[1]?.name || "Action",
    );
    setManualReply(take.beats.length > 1);
    setDirection(take.direction);
    setTitle(`${take.title} · retake`);
    setActiveTakeId(take.status === "proposal" ? take.id : undefined);
    setReveal("");
    setLearners([]);
    setTab("playground");
    window.scrollTo({ top: 0, behavior: "smooth" });
    setTimeout(() => composer.current?.focus(), 100);
    notify("A fresh starting point. The previous take is preserved.");
  };
  const takeCard = (take: Take) => (
    <article className={`take-card card ${take.status}`} key={take.id}>
      <div className="take-heading">
        <div>
          <span className="eyebrow">
            {take.source === "ai"
              ? "CLAUDE PROPOSAL"
              : p.example && take.id.startsWith("take-")
                ? "EDITORIAL EXAMPLE"
                : "YOUR TAKE"}
          </span>
          <h3>{take.title}</h3>
        </div>
        <Badge
          tone={
            take.status === "proposal"
              ? "purple"
              : take.status === "accepted"
                ? "green"
                : "gray"
          }
        >
          {take.status === "proposal"
            ? "A possibility"
            : take.status === "accepted"
              ? "Accepted"
              : "Alternate"}
        </Badge>
      </div>
      {take.direction && <p className="take-direction">{take.direction}</p>}
      {take.warnings.map((w, i) => (
        <div key={i} className="take-warning">
          <Lightbulb size={14} />
          {w}
        </div>
      ))}
      <div className="take-beats">
        {take.beats.map((beat, i) => (
          <div
            className={`take-beat ${beat.pinned ? "pinned" : ""}`}
            key={beat.id}
          >
            <span className="beat-number">
              {String(i + 1).padStart(2, "0")}
            </span>
            <div>
              <span className="beat-speaker">{beat.speaker || "ACTION"}</span>
              <p className={beat.speaker === "Action" ? "action-line" : ""}>
                {beat.text}
              </p>
              {beat.revelation && (
                <span className="revelation-note">
                  <Lightbulb size={12} />
                  {beat.revelation.kind === "believes"
                    ? "Belief"
                    : "Revelation"}
                  : {beat.revelation.text}
                </span>
              )}
            </div>
            {beat.pinned ? (
              <span className="beat-pinned">
                <Check size={13} />
                Pinned
              </span>
            ) : (
              take.status === "proposal" && (
                <button
                  className="beat-pin-button"
                  disabled={busy}
                  title="Pin only this beat"
                  onClick={() => void pin(take, [beat.id])}
                >
                  <Pin size={14} />
                  <span>Pin beat</span>
                </button>
              )
            )}
          </div>
        ))}
      </div>
      <div className="take-footer">
        <div>
          <Button variant="ghost" disabled={busy} onClick={() => retake(take)}>
            <RotateCcw size={14} />
            Retake
          </Button>
          {take.status === "proposal" && (
            <Button
              variant="ghost"
              disabled={busy}
              onClick={() =>
                void commit(
                  { type: "take.discard", takeId: take.id },
                  "Set aside as an alternate. Unpinned revelations never enter canon.",
                )
              }
            >
              <Undo2 size={14} />
              Set aside
            </Button>
          )}
        </div>
        {take.status === "proposal" ? (
          <Button
            variant="primary"
            disabled={busy}
            onClick={() =>
              void pin(
                take,
                take.beats.filter((b) => !b.pinned).map((b) => b.id),
              )
            }
          >
            <Pin size={13} />
            Pin remaining beats
          </Button>
        ) : (
          <span className="take-preserved">
            {take.status === "alternate"
              ? "Preserved, not forgotten"
              : "Part of your story"}
          </span>
        )}
      </div>
      <label className="compare-check">
        <input
          type="checkbox"
          checked={compareIds.includes(take.id)}
          onChange={(e) =>
            setCompareIds((ids) =>
              e.target.checked
                ? [...ids, take.id].slice(-2)
                : ids.filter((id) => id !== take.id),
            )
          }
        />
        Compare this take
      </label>
    </article>
  );
  return (
    <>
      <PageHeading
        eyebrow="THE DIRECTING ROOM"
        title="A little room to improvise."
        subtitle="You start the dialogue. Try another reply. Keep only what feels like your story."
      >
        <Badge tone={providerConnected ? "green" : "gray"}>
          <span className="status-dot" />
          {providerConnected ? "Claude connected" : "Manual mode"}
        </Badge>
      </PageHeading>
      <div className="tabs">
        <button
          className={tab === "playground" ? "active" : ""}
          onClick={() => setTab("playground")}
        >
          <MessageSquareText size={16} />
          Dialogue playground
        </button>
        <button
          className={tab === "library" ? "active" : ""}
          onClick={() => setTab("library")}
        >
          <Clapperboard size={16} />
          Take library<span>{p.takes.length}</span>
        </button>
      </div>
      {!scene ? (
        <Empty
          title="Set a scene, then see what happens."
          description="A one-line situation is enough. Add a scene first so your takes have a place to live."
        >
          <Button
            variant="primary"
            onClick={() => openModal({ type: "scene" })}
          >
            Add a scene
          </Button>
        </Empty>
      ) : (
        <div className="directing-layout">
          <div className="directing-main">
            {tab === "playground" && (
              <section className="dialogue-composer card">
                <div className="composer-header">
                  <span className="composer-icon">
                    <Sparkles size={20} strokeWidth={1.5} />
                  </span>
                  <div>
                    <h2>You give it the first line.</h2>
                    <p>
                      {providerConnected
                        ? "Claude will offer distinct replies. You decide where it goes."
                        : "Write both sides, or connect Claude for reply options."}
                    </p>
                  </div>
                </div>
                {activeTakeId && (
                  <div className="active-take-label">
                    <RotateCcw size={13} />
                    Retaking a saved possibility
                    <button
                      onClick={() => setActiveTakeId(undefined)}
                      aria-label="Clear active take"
                    >
                      <X size={13} />
                    </button>
                  </div>
                )}
                <div className="composer-role">
                  <span>I’m playing</span>
                  <select
                    aria-label="Character you are playing"
                    value={speaker}
                    onChange={(e) => setSpeaker(e.target.value)}
                  >
                    <option value="Director">The director · action only</option>
                    {p.characters.map((c) => (
                      <option key={c.id} value={c.name}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
                <textarea
                  ref={composer}
                  className="opening-line"
                  aria-label="Your opening dialogue"
                  value={opening}
                  onChange={(e) => setOpening(e.target.value)}
                  placeholder={"“You were going to tell me, weren’t you?”"}
                />
                <label className="direction-field">
                  <span>
                    GIVE A LITTLE DIRECTION <small>optional</small>
                  </span>
                  <input
                    value={direction}
                    onChange={(e) => setDirection(e.target.value)}
                    placeholder="Keep it restrained. Let the silence do some of the talking…"
                  />
                </label>
                <details
                  className="manual-take-details"
                  open={manualReply || undefined}
                  onToggle={(e) => setManualReply(e.currentTarget.open)}
                >
                  <summary>
                    <PencilIcon />
                    Write your own reply or revelation
                    <ChevronDown size={14} />
                  </summary>
                  <div className="manual-reply-area">
                    <label className="field">
                      <span>The reply belongs to</span>
                      <select
                        value={replySpeaker}
                        onChange={(e) => setReplySpeaker(e.target.value)}
                      >
                        <option>Action</option>
                        {p.characters.map((c) => (
                          <option key={c.id}>{c.name}</option>
                        ))}
                      </select>
                    </label>
                    <textarea
                      aria-label="Manual reply"
                      value={reply}
                      onChange={(e) => setReply(e.target.value)}
                      placeholder="Give the other person a voice…"
                      rows={3}
                    />
                    <label className="field">
                      <span>
                        Name this take <small>optional</small>
                      </span>
                      <input
                        value={title}
                        onChange={(e) => setTitle(e.target.value)}
                        placeholder="A softer way in"
                      />
                    </label>
                    <label className="field">
                      <span>
                        Does the last beat reveal something?{" "}
                        <small>optional</small>
                      </span>
                      <input
                        value={reveal}
                        onChange={(e) => setReveal(e.target.value)}
                        placeholder="A specific fact or belief disclosed in this beat"
                      />
                    </label>
                    {reveal && (
                      <>
                        <label className="field">
                          <span>This is a…</span>
                          <select
                            value={revealKind}
                            onChange={(e) =>
                              setRevealKind(
                                e.target.value as "knows" | "believes",
                              )
                            }
                          >
                            <option value="knows">Fact being learned</option>
                            <option value="believes">
                              Belief, not objective truth
                            </option>
                          </select>
                        </label>
                        <div className="learner-checks">
                          <span>Who learns or believes it?</span>
                          {p.characters.map((c) => (
                            <label key={c.id}>
                              <input
                                type="checkbox"
                                checked={learners.includes(c.id)}
                                onChange={(e) =>
                                  setLearners((ids) =>
                                    e.target.checked
                                      ? [...ids, c.id]
                                      : ids.filter((id) => id !== c.id),
                                  )
                                }
                              />
                              {c.name}
                            </label>
                          ))}
                        </div>
                      </>
                    )}
                  </div>
                </details>
                <div className="composer-actions">
                  <Button
                    variant={providerConnected ? "default" : "primary"}
                    disabled={busy || !opening.trim()}
                    onClick={() => void saveManual()}
                  >
                    <Plus size={14} />
                    Save manual take
                  </Button>
                  <div>
                    {running ? (
                      <Button onClick={() => controller.current?.abort()}>
                        <Pause size={14} />
                        Hold
                      </Button>
                    ) : (
                      <>
                        <Button
                          variant={providerConnected ? "primary" : "default"}
                          disabled={
                            busy ||
                            (providerConnected &&
                              !opening.trim() &&
                              !direction.trim())
                          }
                          onClick={() => void ask("choices")}
                        >
                          <Sparkles size={15} />
                          {providerConnected
                            ? "Give me reply options"
                            : "Connect Claude"}
                        </Button>
                        {providerConnected && (
                          <button
                            className="icon-button"
                            title="One beat only"
                            aria-label="Generate one beat"
                            disabled={busy}
                            onClick={() => void ask("beat")}
                          >
                            <CornerDownRight size={16} />
                          </button>
                        )}
                      </>
                    )}
                  </div>
                </div>
                {providerConnected && (
                  <div className="run-controls">
                    <button disabled={busy} onClick={() => void ask("run")}>
                      <Play size={12} />
                      Run a little longer
                    </button>
                    <span>4–8 beats · still a proposal</span>
                  </div>
                )}
                <div className="composer-safe">
                  <ShieldCheck size={12} />
                  This is exploration. Nothing changes your script until you pin
                  it.
                </div>
              </section>
            )}
            <div className="takes-section-heading">
              <h2>
                {tab === "playground"
                  ? "On the table"
                  : "Every version has a place"}
                <span>{visible.length}</span>
              </h2>
              <div>
                {compareIds.length === 2 && (
                  <Button onClick={() => setComparing(true)}>
                    <Columns2 size={14} />
                    Compare 2 takes
                  </Button>
                )}
                <select
                  aria-label="Filter takes"
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                >
                  <option value="proposal">Possibilities</option>
                  <option value="accepted">Accepted</option>
                  <option value="alternate">Alternates</option>
                  <option value="all">All takes</option>
                </select>
              </div>
            </div>
            {visible.length ? (
              <div className="takes-list">{visible.map(takeCard)}</div>
            ) : (
              <Empty
                title="Room for a different version."
                description="Start with a line above. Your possibilities will live here, separate from the accepted story."
              />
            )}
            {tab === "playground" && (
              <button
                className="something-else"
                onClick={() => {
                  setDirection("");
                  setActiveTakeId(undefined);
                  composer.current?.focus();
                  window.scrollTo({ top: 0, behavior: "smooth" });
                }}
              >
                <Plus size={15} />
                <span>
                  <strong>Something else entirely?</strong> Give the story your
                  own direction.
                </span>
                <ArrowRight size={16} />
              </button>
            )}
          </div>
          <aside className="directing-context">
            <section className="context-card card">
              <span className="eyebrow">SET THE SCENE</span>
              <select
                aria-label="Directing scene"
                value={scene.id}
                onChange={(e) => {
                  setSelectedSceneId(e.target.value);
                  setActiveTakeId(undefined);
                  setCompareIds([]);
                }}
              >
                {p.scenes.map((s, i) => (
                  <option key={s.id} value={s.id}>
                    {String(i + 1).padStart(2, "0")} · {s.title}
                  </option>
                ))}
              </select>
              <p className="context-slug">{scene.heading}</p>
              <p className="context-excerpt">
                {scene.content.slice(0, 210)}
                {scene.content.length > 210 ? "…" : ""}
              </p>
              <Badge tone={scene.status === "accepted" ? "green" : "amber"}>
                {scene.status === "accepted"
                  ? "Accepted scene"
                  : "Draft — accept before pinning"}
              </Badge>
            </section>
            <section className="context-card card">
              <span className="eyebrow">
                <Pin size={12} />
                WHAT’S ALREADY TRUE
              </span>
              {p.facts
                .filter((f) => f.sceneId === scene.id)
                .slice(0, 4)
                .map((f) => (
                  <p className="context-fact" key={f.id}>
                    <Check size={12} />
                    {f.text}
                  </p>
                ))}
              {!p.facts.some((f) => f.sceneId === scene.id) && (
                <p className="quiet-copy">
                  No canon facts linked to this scene yet.
                </p>
              )}
            </section>
            <section className="context-card card">
              <span className="eyebrow">WHO KNOWS WHAT</span>
              {p.characters.slice(0, 3).map((c) => (
                <div className="context-knowledge" key={c.id}>
                  <strong>{c.name}</strong>
                  <p>
                    {c.knowledge[0]
                      ? `${c.knowledge[0].kind === "believes" ? "Believes: " : ""}${c.knowledge[0].text}`
                      : "No accepted knowledge recorded."}
                  </p>
                </div>
              ))}
            </section>
            <div className="directing-note">
              <Lightbulb size={20} strokeWidth={1.3} />
              <p>
                Try “change viewpoint,” “jump cut,” or “make it lighter” in your
                direction. A different possibility, never a silent rewrite.
              </p>
            </div>
          </aside>
        </div>
      )}
      {comparing && (
        <Modal
          wide
          title="Two ways the story could go."
          subtitle="Compare the actual saved beats. Pin a whole take or just the line that belongs."
          onClose={() => setComparing(false)}
        >
          <div className="compare-grid">
            {p.takes.filter((t) => compareIds.includes(t.id)).map(takeCard)}
          </div>
        </Modal>
      )}
      {review && (
        <Modal
          title="A continuity choice, not an accident."
          subtitle="This proposal may conflict with the saved story. You can choose deliberate unreliability or a revision."
          onClose={() => setReview(null)}
        >
          <div className="modal-body">
            {review.take.warnings.map((w, i) => (
              <div className="info-strip amber" key={i}>
                {w}
              </div>
            ))}
            <label className="field">
              <span>
                Why are you keeping this? <small>required</small>
              </span>
              <textarea
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                rows={3}
                placeholder="For example: Ella is deliberately lying in this beat."
              />
            </label>
            <div className="form-actions">
              <Button onClick={() => setReview(null)}>Keep exploring</Button>
              <Button
                variant="primary"
                disabled={!reason.trim() || busy}
                onClick={async () => {
                  if (
                    await commit(
                      {
                        type: "take.pin",
                        takeId: review.take.id,
                        beatIds: review.beatIds,
                        acknowledgeConflicts: true,
                        reason,
                      },
                      "Pinned with your continuity decision recorded.",
                    )
                  )
                    setReview(null);
                }}
              >
                Pin with my reason
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </>
  );
}
function PencilIcon() {
  return <MessageSquareText size={14} />;
}
