"use client";
import { useState, type FormEvent, type ReactNode } from "react";
import {
  ArrowDownToLine,
  ArrowRight,
  BookOpen,
  Check,
  Download,
  FileJson,
  FileText,
  FolderPlus,
  Image as ImageIcon,
  Link2,
  Plus,
  Search,
  Settings2,
  ShieldCheck,
  Sparkles,
  Upload,
} from "lucide-react";
import {
  type Character,
  type Project,
  type Relationship,
  type Scene,
  type Knowledge,
  type Fact,
  type Thread,
  type Twist,
  emptyCharacter,
  now,
  uid,
  projectSchema,
} from "@/lib/model";
import { useRoom, type ModalState, type View } from "./room-context";
import { Badge, Button, Empty, Modal, Picture } from "./ui";
import { AssetForm, ShotForm, uploadImage } from "./production-dialogs";

export function RoomDialogs({ modal }: { modal: NonNullable<ModalState> }) {
  const { closeModal } = useRoom();
  const labels: Record<NonNullable<ModalState>["type"], [string, string]> = {
    project: [
      "Make room for a new story.",
      "Start with a title, some writing, or a project you’re bringing back.",
    ],
    scene: [
      "A scene can start anywhere.",
      "An entire exchange or just a line. Your writing is accepted by default.",
    ],
    character: [
      modal.id
        ? "A person, a little closer."
        : "Who’s stepping into the story?",
      "A name is enough to begin. Everything else is optional.",
    ],
    relationship: [
      "The space between two people.",
      "A personal connection, separate from their narrative roles.",
    ],
    knowledge: [
      "What do they know—or believe?",
      "Record the source and moment. A belief never becomes an objective fact.",
    ],
    fact: [
      modal.id ? "A deliberate revision." : "Make something true.",
      modal.id
        ? "Changing accepted canon flags production work for review. Record your reason."
        : "A fact you pin here becomes part of accepted continuity.",
    ],
    thread: [
      "A question worth keeping.",
      "Give an unresolved thread a place to live.",
    ],
    twist: [
      "Keep a possibility in your pocket.",
      "A twist stays outside canon until you deliberately spring it.",
    ],
    shot: [
      modal.id
        ? "A closer look at this moment."
        : "One moment. Your point of view.",
      "Link an accepted script moment, then build only the details you need.",
    ],
    asset: [
      modal.id
        ? "Every reference has a history."
        : "A little piece of your world.",
      "Upload a reference. Keep its alternatives. Decide which version belongs.",
    ],
    export: [
      "Take your story with you.",
      "Everything comes from saved project state. No chat memory required.",
    ],
    search: [
      "Find a thread.",
      "Search the people, scenes, facts, and references in this project.",
    ],
    settings: [
      "The shape of this story.",
      "Useful context, never a required questionnaire.",
    ],
  };
  const content: Record<NonNullable<ModalState>["type"], ReactNode> = {
    project: <ProjectForm />,
    scene: <SceneForm />,
    character: <CharacterForm id={modal.id} />,
    relationship: <RelationshipForm id={modal.id} />,
    knowledge: <KnowledgeForm id={modal.id} />,
    fact: <CanonForm kind="fact" id={modal.id} />,
    thread: <CanonForm kind="thread" id={modal.id} />,
    twist: <CanonForm kind="twist" id={modal.id} />,
    shot: <ShotForm id={modal.id} />,
    asset: <AssetForm id={modal.id} />,
    export: <ExportPanel />,
    search: <SearchPanel />,
    settings: <SettingsForm />,
  };
  return (
    <Modal
      key={`${modal.type}:${modal.id || "new"}`}
      title={labels[modal.type][0]}
      subtitle={labels[modal.type][1]}
      onClose={closeModal}
      wide={["shot", "asset", "character", "export"].includes(modal.type)}
    >
      {content[modal.type]}
    </Modal>
  );
}
export function FormActions({
  label = "Save",
  disabled = false,
  loading = false,
}: {
  label?: string;
  disabled?: boolean;
  loading?: boolean;
}) {
  const { closeModal } = useRoom();
  return (
    <div className="form-actions">
      <Button onClick={closeModal}>Cancel</Button>
      <Button
        variant="primary"
        type="submit"
        disabled={disabled}
        loading={loading}
      >
        <Check size={15} />
        {label}
      </Button>
    </div>
  );
}
function SceneSelect({
  value,
  onChange,
  required = false,
}: {
  value: string;
  onChange: (s: string) => void;
  required?: boolean;
}) {
  const { project } = useRoom();
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      required={required}
    >
      <option value="">Across the story / not set</option>
      {project.scenes.map((s) => (
        <option key={s.id} value={s.id}>
          {s.title}
        </option>
      ))}
    </select>
  );
}

function ProjectForm() {
  const { adoptProject, notify, dirty } = useRoom();
  const [mode, setMode] = useState("blank");
  const [title, setTitle] = useState("");
  const [premise, setPremise] = useState("");
  const [script, setScript] = useState("");
  const [imported, setImported] = useState<Project | null>(null);
  const [fileName, setFileName] = useState("");
  const [saving, setSaving] = useState(false);
  const importFile = async (file?: File) => {
    if (!file) return;
    try {
      if (file.size > 70 * 1024 * 1024)
        throw new Error("Please use a project file smaller than 70 MB.");
      const content = await file.text();
      setFileName(file.name);
      if (file.name.endsWith(".json")) {
        const data = JSON.parse(content);
        const p = projectSchema.parse(data.project || data);
        setImported(p);
        setTitle(p.title);
        setScript("");
      } else {
        setImported(null);
        setScript(content);
        if (!title)
          setTitle(file.name.replace(/\.[^.]+$/, "").replace(/[-_]/g, " "));
      }
    } catch {
      setImported(null);
      setFileName("");
      notify(
        "That file could not be imported. Use a Story Room portable JSON, Fountain, or plain-text script.",
        true,
      );
    }
  };
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (
      dirty &&
      !window.confirm(
        "Create a new project and leave your unsaved script edits behind?",
      )
    )
      return;
    setSaving(true);
    try {
      const response = await fetch("/api/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: title.trim(),
          premise,
          ...(mode === "paste" || mode === "import" ? { script } : {}),
          ...(mode === "import" && imported ? { project: imported } : {}),
        }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error);
      adoptProject(data);
      notify(
        imported
          ? "Project restored with its accepted version and alternates intact."
          : "Your new story has a room of its own.",
      );
    } catch (error) {
      notify(
        error instanceof Error ? error.message : "Could not create project.",
        true,
      );
    } finally {
      setSaving(false);
    }
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <div className="segmented-control">
        {[
          ["blank", "Start fresh"],
          ["paste", "Paste writing"],
          ["import", "Import a file"],
        ].map(([id, label]) => (
          <button
            type="button"
            className={mode === id ? "active" : ""}
            onClick={() => setMode(id)}
            key={id}
          >
            {label}
          </button>
        ))}
      </div>
      {mode === "import" && (
        <label className="upload-zone">
          <Upload size={25} strokeWidth={1.4} />
          <strong>{fileName || "Bring a story into the room"}</strong>
          <span>Story Room .json · .fountain · .txt</span>
          <input
            type="file"
            accept=".json,.fountain,.txt"
            aria-label="Import project or script file"
            onChange={(e) => void importFile(e.target.files?.[0])}
          />
        </label>
      )}
      <label className="field">
        <span>Project title</span>
        <input
          required
          value={title}
          maxLength={200}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="A working title is a good title"
        />
      </label>
      {mode === "blank" && (
        <label className="field">
          <span>
            A starting point <small>optional</small>
          </span>
          <textarea
            rows={4}
            value={premise}
            onChange={(e) => setPremise(e.target.value)}
            placeholder="A premise, a person, a place, a question. Whatever you have."
          />
        </label>
      )}
      {mode === "paste" && (
        <label className="field">
          <span>Your existing writing</span>
          <textarea
            required
            rows={10}
            className="mono-input"
            value={script}
            onChange={(e) => setScript(e.target.value)}
            placeholder="Paste a scene, a script, or a scrap of writing…"
          />
          <small>
            INT./EXT. scene headings are split into separate scenes. Imported
            writing is accepted by default.
          </small>
        </label>
      )}
      {mode === "import" && fileName && (
        <div className="info-strip green">
          <Check size={16} />
          <span>
            {imported
              ? `${imported.scenes.length} scenes · ${imported.characters.length} characters · ${imported.assets.length} reference assets`
              : `${script.length.toLocaleString()} characters of writing ready to import`}
          </span>
        </div>
      )}
      <div className="form-note">
        <Sparkles size={14} />
        Genre, medium, and tone can wait. You can set them any time.
      </div>
      <FormActions
        label={mode === "import" ? "Import project" : "Create project"}
        loading={saving}
        disabled={!title.trim() || (mode === "import" && !fileName)}
      />
    </form>
  );
}
function SceneForm() {
  const { commit, busy, closeModal, navigate } = useRoom();
  const [scene, setScene] = useState<Scene>({
    id: uid(),
    title: "",
    heading: "INT. UNTITLED — DAY",
    content: "",
    status: "accepted",
    updatedAt: now(),
  });
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (
      await commit({ type: "scene.save", scene }, "Scene added to your story.")
    ) {
      closeModal();
      navigate("script", scene.id);
    }
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <label className="field">
        <span>Scene title</span>
        <input
          required
          value={scene.title}
          onChange={(e) => setScene({ ...scene, title: e.target.value })}
          placeholder="The conversation at the kitchen table"
        />
      </label>
      <label className="field">
        <span>Scene heading</span>
        <input
          value={scene.heading}
          onChange={(e) => setScene({ ...scene, heading: e.target.value })}
          placeholder="INT. KITCHEN — LATE AFTERNOON"
        />
      </label>
      <label className="field">
        <span>
          The writing <small>start with as much or as little as you like</small>
        </span>
        <textarea
          className="mono-input"
          rows={8}
          value={scene.content}
          onChange={(e) => setScene({ ...scene, content: e.target.value })}
          placeholder="Paste an existing scene, or let the first line find you…"
        />
      </label>
      <label className="check-label">
        <input
          type="checkbox"
          checked={scene.status === "draft"}
          onChange={(e) =>
            setScene({
              ...scene,
              status: e.target.checked ? "draft" : "accepted",
            })
          }
        />
        Keep this as a draft instead of accepted writing
      </label>
      <FormActions
        label="Add scene"
        loading={busy}
        disabled={!scene.title.trim()}
      />
    </form>
  );
}
function CharacterForm({ id }: { id?: string }) {
  const { project, commit, busy, closeModal, notify } = useRoom();
  const old = project.characters.find((c) => c.id === id);
  const [c, setC] = useState<Character>(old || emptyCharacter());
  const [uploading, setUploading] = useState(false);
  const field = (
    key: keyof Character,
    label: string,
    placeholder: string,
    multiline = false,
  ) => (
    <label className="field" key={key}>
      <span>
        {label} <small>optional</small>
      </span>
      {multiline ? (
        <textarea
          rows={3}
          value={String(c[key])}
          onChange={(e) => setC({ ...c, [key]: e.target.value })}
          placeholder={placeholder}
        />
      ) : (
        <input
          value={String(c[key])}
          onChange={(e) => setC({ ...c, [key]: e.target.value })}
          placeholder={placeholder}
        />
      )}
    </label>
  );
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (
      await commit(
        { type: "character.save", character: c },
        "Character profile saved.",
      )
    )
      closeModal();
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <div className="character-form-top">
        <div>
          <label className="field">
            <span>Name</span>
            <input
              required
              value={c.name}
              onChange={(e) => setC({ ...c, name: e.target.value })}
              placeholder="What do we call them?"
            />
          </label>
          {field(
            "role",
            "Narrative role",
            "Protagonist, foil, supporting character…",
          )}
        </div>
        <label className="portrait-upload">
          {c.image ? (
            <Picture src={c.image} alt={c.name || "Character portrait"} />
          ) : (
            <ImageIcon size={25} strokeWidth={1.3} />
          )}
          <span>{uploading ? "Uploading…" : "Add portrait"}</span>
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif"
            aria-label="Upload character portrait"
            disabled={uploading}
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              setUploading(true);
              try {
                const url = await uploadImage(file);
                setC({ ...c, image: url });
              } catch (err) {
                notify(
                  err instanceof Error ? err.message : "Upload failed.",
                  true,
                );
              } finally {
                setUploading(false);
              }
            }}
          />
        </label>
      </div>
      {field(
        "description",
        "A little about them",
        "Who are they when no one is watching?",
        true,
      )}
      <div className="form-grid">
        {field(
          "voice",
          "Their voice",
          "Rhythm, vocabulary, what they never say…",
          true,
        )}
        {field(
          "objective",
          "What they want",
          "Their current objective, not a lifetime biography.",
          true,
        )}
      </div>
      <details className="form-details">
        <summary>
          Go a little deeper <span>All optional</span>
        </summary>
        <div className="form-grid">
          {field("fear", "Fear", "What do they stand to lose?")}
          {field("secret", "Secret", "Only if this character has one.")}
          {field(
            "appearance",
            "Appearance",
            "Consistent features and visual notes.",
          )}
          {field(
            "costume",
            "Costume",
            "Clothes, changes, distinctive details.",
          )}
        </div>
        {field(
          "voiceAssignment",
          "Audio voice assignment",
          "A performer, voice ID, or performance reference. No audio is generated.",
        )}
      </details>
      {old && (
        <div className="info-strip">
          <ShieldCheck size={16} />
          <span>
            {old.knowledge.length} accepted knowledge entries are preserved. Add
            knowledge from the ledger or a pinned revelation.
          </span>
        </div>
      )}
      <FormActions
        label={old ? "Save character" : "Add character"}
        loading={busy || uploading}
        disabled={!c.name.trim()}
      />
    </form>
  );
}
function RelationshipForm({ id }: { id?: string }) {
  const { project: p, commit, busy, closeModal } = useRoom();
  const [r, setR] = useState<Relationship>(
    p.relationships.find((r) => r.id === id) || {
      id: uid(),
      fromId: p.characters[0]?.id || "",
      toId: p.characters[1]?.id || "",
      label: "",
      history: "",
      evolves: "",
    },
  );
  if (p.characters.length < 2)
    return (
      <Empty
        title="It takes two."
        description="Add at least two characters before giving their connection a name."
      />
    );
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (
      await commit(
        { type: "relationship.save", relationship: r },
        "Relationship saved.",
      )
    )
      closeModal();
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <div className="form-grid">
        {(["fromId", "toId"] as const).map((key, i) => (
          <label className="field" key={key}>
            <span>{i ? "And this person" : "This person"}</span>
            <select
              value={r[key]}
              onChange={(e) => setR({ ...r, [key]: e.target.value })}
            >
              {p.characters.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
      <label className="field">
        <span>How are they connected?</span>
        <input
          required
          value={r.label}
          onChange={(e) => setR({ ...r, label: e.target.value })}
          placeholder="Sisters, former partners, uneasy allies…"
        />
      </label>
      <label className="field">
        <span>
          Their history <small>optional</small>
        </span>
        <textarea
          rows={3}
          value={r.history}
          onChange={(e) => setR({ ...r, history: e.target.value })}
        />
      </label>
      <label className="field">
        <span>
          How it changes through the story <small>optional</small>
        </span>
        <textarea
          rows={3}
          value={r.evolves}
          onChange={(e) => setR({ ...r, evolves: e.target.value })}
        />
      </label>
      <FormActions
        label="Save relationship"
        loading={busy}
        disabled={!r.label.trim() || r.fromId === r.toId}
      />
    </form>
  );
}
function KnowledgeForm({ id }: { id?: string }) {
  const { project: p, commit, busy, closeModal } = useRoom();
  const c = p.characters.find((c) => c.id === id);
  const [k, setK] = useState<Knowledge>({
    id: uid(),
    text: "",
    kind: "knows",
    source: "",
    sceneId: "",
    beatId: "",
  });
  if (!c)
    return (
      <Empty
        title="Choose a character first."
        description="Open the knowledge ledger and select the person who learns this."
      />
    );
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (
      await commit(
        { type: "knowledge.add", characterId: c.id, knowledge: k },
        "Knowledge recorded without changing objective canon.",
      )
    )
      closeModal();
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <Badge>{c.name}</Badge>
      <div className="form-grid">
        <label className="field">
          <span>They…</span>
          <select
            value={k.kind}
            onChange={(e) =>
              setK({ ...k, kind: e.target.value as Knowledge["kind"] })
            }
          >
            <option value="knows">Know this</option>
            <option value="believes">Believe this</option>
          </select>
        </label>
        <label className="field">
          <span>When did they learn it?</span>
          <SceneSelect
            value={k.sceneId}
            onChange={(sceneId) => setK({ ...k, sceneId })}
          />
        </label>
      </div>
      <label className="field">
        <span>The information</span>
        <textarea
          required
          rows={3}
          value={k.text}
          onChange={(e) => setK({ ...k, text: e.target.value })}
        />
      </label>
      <label className="field">
        <span>
          From whom or what? <small>optional</small>
        </span>
        <input
          value={k.source}
          onChange={(e) => setK({ ...k, source: e.target.value })}
          placeholder="A conversation, a letter, an observation…"
        />
      </label>
      <div className="info-strip">
        <ShieldCheck size={15} />
        <span>
          This records {c.name}’s perspective. Pin an objective fact separately
          when appropriate.
        </span>
      </div>
      <FormActions
        label="Record knowledge"
        loading={busy}
        disabled={!k.text.trim()}
      />
    </form>
  );
}
function CanonForm({
  kind,
  id,
}: {
  kind: "fact" | "thread" | "twist";
  id?: string;
}) {
  const { project: p, commit, busy, closeModal } = useRoom();
  const old =
    kind === "fact"
      ? p.facts.find((f) => f.id === id)
      : kind === "thread"
        ? p.threads.find((t) => t.id === id)
        : p.twists.find((t) => t.id === id);
  const [itemId] = useState(id || uid());
  const [text, setText] = useState(old?.text || "");
  const [sceneId, setSceneId] = useState(old?.sceneId || "");
  const [status, setStatus] = useState(
    old && "status" in old
      ? old.status
      : kind === "thread"
        ? "open"
        : "possibility",
  );
  const [factKind, setFactKind] = useState<Fact["kind"]>(
    old && "kind" in old ? old.kind : "fact",
  );
  const [reason, setReason] = useState("");
  const reasonRequired =
    !!old &&
    ((kind === "fact" && old.text !== text) ||
      (kind === "twist" &&
        "status" in old &&
        old.status === "sprung" &&
        (old.text !== text || old.status !== status)));
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const base = { id: itemId, text: text.trim(), sceneId };
    const success =
      kind === "fact"
        ? await commit(
            {
              type: "fact.save",
              fact: {
                ...base,
                kind: factKind,
                source: old && "source" in old ? old.source : "User-authored",
              },
              reason,
            },
            "Accepted canon saved. Production work is flagged for review.",
          )
        : kind === "thread"
          ? await commit(
              {
                type: "thread.save",
                thread: { ...base, status: status as Thread["status"] },
              },
              "Story thread saved.",
            )
          : await commit(
              {
                type: "twist.save",
                twist: { ...base, status: status as Twist["status"] },
                reason,
              },
              status === "sprung"
                ? "Twist deliberately added to accepted canon."
                : "Possibility saved outside canon.",
            );
    if (success) closeModal();
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <label className="field">
        <span>
          {kind === "fact"
            ? "The accepted fact"
            : kind === "thread"
              ? "The question or unresolved thread"
              : "The possibility"}
        </span>
        <textarea
          required
          rows={4}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={
            kind === "fact"
              ? "Something that is true in this story…"
              : kind === "thread"
                ? "What hasn’t been answered yet?"
                : "What if…"
          }
        />
      </label>
      <div className="form-grid">
        <label className="field">
          <span>
            Linked scene <small>optional</small>
          </span>
          <SceneSelect value={sceneId} onChange={setSceneId} />
        </label>
        <label className="field">
          <span>{kind === "fact" ? "Kind" : "Status"}</span>
          {kind === "fact" ? (
            <select
              value={factKind}
              onChange={(e) => setFactKind(e.target.value as Fact["kind"])}
            >
              <option value="fact">Story fact</option>
              <option value="revelation">Revelation</option>
            </select>
          ) : kind === "thread" ? (
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value as typeof status)}
            >
              <option value="open">Unresolved</option>
              <option value="resolved">Resolved</option>
            </select>
          ) : (
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value as typeof status)}
            >
              <option value="possibility">Possibility — not canon</option>
              <option value="sprung">Spring it — add to canon</option>
              <option value="discarded">Set aside — not canon</option>
            </select>
          )}
        </label>
      </div>
      {kind === "twist" && status === "sprung" && (
        <div className="info-strip amber">
          <Sparkles size={16} />
          <span>
            Saving will make this revelation an accepted story fact. Character
            knowledge is still recorded separately.
          </span>
        </div>
      )}
      {reasonRequired && (
        <label className="field">
          <span>Why are you revising the accepted version?</span>
          <textarea
            required
            rows={3}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Your reason, in your own words."
          />
        </label>
      )}
      <FormActions
        label={
          kind === "fact"
            ? "Pin accepted fact"
            : kind === "thread"
              ? "Save thread"
              : status === "sprung"
                ? "Spring this twist"
                : "Save possibility"
        }
        loading={busy}
        disabled={!text.trim() || (reasonRequired && !reason.trim())}
      />
    </form>
  );
}
function SettingsForm() {
  const { project: p, commit, busy, closeModal, providerConnected } = useRoom();
  const [values, setValues] = useState({
    title: p.title,
    premise: p.premise,
    medium: p.medium,
    genre: p.genre,
    tone: p.tone,
    visualStyle: p.visualStyle,
  });
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (await commit({ type: "settings", values }, "Project details saved."))
      closeModal();
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <label className="field">
        <span>Working title</span>
        <input
          required
          value={values.title}
          onChange={(e) => setValues({ ...values, title: e.target.value })}
        />
      </label>
      <label className="field">
        <span>
          Premise or starting point <small>optional</small>
        </span>
        <textarea
          rows={3}
          value={values.premise}
          onChange={(e) => setValues({ ...values, premise: e.target.value })}
        />
      </label>
      <div className="form-grid">
        <label className="field">
          <span>Medium</span>
          <select
            value={values.medium}
            onChange={(e) =>
              setValues({
                ...values,
                medium: e.target.value as Project["medium"],
              })
            }
          >
            {["Film", "Series", "Comic", "Audio", "Stage", "Other"].map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>
            Genre <small>optional</small>
          </span>
          <input
            value={values.genre}
            onChange={(e) => setValues({ ...values, genre: e.target.value })}
            placeholder="Leave it open if you like"
          />
        </label>
        <label className="field">
          <span>
            Tone <small>optional</small>
          </span>
          <input
            value={values.tone}
            onChange={(e) => setValues({ ...values, tone: e.target.value })}
          />
        </label>
        <label className="field">
          <span>
            Visual style <small>optional</small>
          </span>
          <input
            value={values.visualStyle}
            onChange={(e) =>
              setValues({ ...values, visualStyle: e.target.value })
            }
          />
        </label>
      </div>
      <div className="provider-settings">
        <div>
          <Sparkles size={17} />
          <strong>Claude assistance</strong>
          <Badge tone={providerConnected ? "green" : "gray"}>
            {providerConnected ? "Connected" : "Not connected"}
          </Badge>
        </div>
        <p>
          {providerConnected ? (
            "Suggestions are generated from saved accepted state and always start as proposals."
          ) : (
            <>
              Set <code>ANTHROPIC_API_KEY</code> in the server environment and
              restart to enable real dialogue replies. All manual tools work
              without it. Your key is never stored in browser code.
            </>
          )}
        </p>
      </div>
      <FormActions
        label="Save project details"
        loading={busy}
        disabled={!values.title.trim()}
      />
    </form>
  );
}
function ExportPanel() {
  const { project: p, notify, dirty } = useRoom();
  const [downloading, setDownloading] = useState("");
  const download = async (format: string) => {
    setDownloading(format);
    try {
      const res = await fetch(`/api/projects/${p.id}/export?format=${format}`);
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.error);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download =
        res.headers
          .get("Content-Disposition")
          ?.match(/filename="([^"]+)"/)?.[1] || `${p.title}.${format}`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
      notify("Your saved story is ready to travel.");
    } catch (e) {
      notify(e instanceof Error ? e.message : "Export failed.", true);
    } finally {
      setDownloading("");
    }
  };
  const formats = [
    {
      id: "portable",
      icon: FileJson,
      name: "The whole room",
      tag: ".storyroom.json",
      description:
        "Accepted canon, script, profiles, knowledge, relationships, threads, decisions, shots, and all asset versions. Drafts and alternates are explicitly separated. Uploaded images are embedded.",
      note: "Reimport this file to restore your project.",
    },
    {
      id: "fountain",
      icon: FileText,
      name: "Just the accepted script",
      tag: ".fountain",
      description:
        "A clean, readable screenplay of accepted scenes. Unpinned takes and draft scenes stay out.",
      note: "Works with Fountain-compatible writing tools.",
    },
    {
      id: "handoff",
      icon: BookOpen,
      name: "Resume this project",
      tag: ".handoff.md",
      description:
        "A readable summary from saved state: your story, canon, knowledge, open threads, production status, and recent decisions.",
      note: "A deterministic handoff, not an invented AI summary.",
    },
    {
      id: "scarlet",
      icon: ClapperboardIcon,
      name: "Scarlet Keyframe storyboard",
      tag: ".reel.json · Beta",
      description:
        "Mapped to the repository’s real PortableStoryBundle: accepted scenes, planned shots as 24 fps beats, reference images, and duration. Static camera; no generated audio or depth.",
      note: "Source-verified format. Target-app round-trip validation is still a follow-up.",
    },
  ];
  return (
    <div className="modal-body">
      {dirty && (
        <div className="info-strip amber">
          Your editor has unsaved changes. Save the scene before exporting to
          include them.
        </div>
      )}
      <div className="export-summary">
        <span>
          {p.scenes.filter((s) => s.status === "accepted").length} accepted
          scenes
        </span>
        <i />
        <span>{p.facts.length} canon facts</span>
        <i />
        <span>{p.assets.length} references</span>
      </div>
      <div className="export-options">
        {formats.map((f) => (
          <div className="export-option" key={f.id}>
            <span className="export-format-icon">
              <f.icon size={23} strokeWidth={1.4} />
            </span>
            <div>
              <h3>
                {f.name}
                <span>{f.tag}</span>
              </h3>
              <p>{f.description}</p>
              <small>{f.note}</small>
            </div>
            <Button
              aria-label={`Download ${f.name}`}
              disabled={
                !!downloading ||
                (f.id === "scarlet" &&
                  (!["Film", "Series"].includes(p.medium) ||
                    !p.scenes.some((s) => s.status === "accepted")))
              }
              loading={downloading === f.id}
              onClick={() => void download(f.id)}
            >
              {downloading !== f.id && <ArrowDownToLine size={16} />}
            </Button>
          </div>
        ))}
      </div>
      <div className="blocked-integration">
        <Link2 size={16} />
        <div>
          <strong>PlayFrame</strong>
          <p>
            The supplied repository returns 404. An authenticated source or a
            documented import specification is needed before a real adapter can
            be built.
          </p>
        </div>
        <Badge tone="gray">Not available</Badge>
      </div>
      <div className="form-note">
        <ShieldCheck size={14} />
        External stock references remain URLs. No generic JSON is labeled as a
        PlayFrame export.
      </div>
    </div>
  );
}
function ClapperboardIcon({
  size = 20,
  strokeWidth = 1.5,
}: {
  size?: number;
  strokeWidth?: number;
}) {
  return <FileText size={size} strokeWidth={strokeWidth} />;
}
function SearchPanel() {
  const { project: p, navigate, openModal, closeModal } = useRoom();
  const [query, setQuery] = useState("");
  const results: {
    id: string;
    kind: string;
    title: string;
    detail: string;
    view?: View;
    modal?: NonNullable<ModalState>["type"];
    sceneId?: string;
  }[] = [
    ...p.scenes.map((s) => ({
      id: s.id,
      kind: `Scene · ${s.status}`,
      title: s.title,
      detail: s.content,
      view: "script" as const,
      sceneId: s.id,
    })),
    ...p.characters.map((c) => ({
      id: c.id,
      kind: "Character",
      title: c.name,
      detail: c.description,
      modal: "character" as const,
    })),
    ...p.facts.map((f) => ({
      id: f.id,
      kind: "Accepted fact",
      title: f.text,
      detail: "",
      modal: "fact" as const,
    })),
    ...p.assets.map((a) => ({
      id: a.id,
      kind: `${a.kind} reference`,
      title: a.name,
      detail: a.notes,
      modal: "asset" as const,
    })),
    ...p.shots.map((s) => ({
      id: s.id,
      kind: "Shot",
      title: s.title,
      detail: s.beatQuote,
      modal: "shot" as const,
    })),
    ...p.takes.map((t) => ({
      id: t.id,
      kind: `Take · ${t.status}`,
      title: t.title,
      detail: t.beats.map((b) => b.text).join(" "),
      view: "directing" as const,
      sceneId: t.sceneId,
    })),
  ];
  const found = query.trim()
    ? results
        .filter((r) =>
          `${r.title} ${r.detail}`
            .toLowerCase()
            .includes(query.trim().toLowerCase()),
        )
        .slice(0, 20)
    : results.filter((r) => r.kind.startsWith("Scene")).slice(0, 5);
  return (
    <div className="modal-body">
      <div className="search-input-wrap">
        <Search size={19} />
        <input
          autoFocus
          aria-label="Search this project"
          placeholder="A character, a line, a half-remembered detail…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <kbd>⌘ K</kbd>
      </div>
      <p className="search-result-label">
        {query ? `${found.length} matching threads` : "YOUR SCENES"}
      </p>
      <div className="search-results">
        {found.map((r) => (
          <button
            key={`${r.kind}:${r.id}`}
            onClick={() => {
              if (r.modal) openModal({ type: r.modal, id: r.id });
              else {
                closeModal();
                navigate(r.view!, r.sceneId);
              }
            }}
          >
            <div>
              <small>{r.kind}</small>
              <strong>{r.title}</strong>
              <p>{r.detail.slice(0, 110)}</p>
            </div>
            <ArrowRight size={15} />
          </button>
        ))}
        {!found.length && (
          <Empty
            title="That thread isn’t here yet."
            description="Try a different word, a character name, or a line from the script."
          />
        )}
      </div>
    </div>
  );
}
