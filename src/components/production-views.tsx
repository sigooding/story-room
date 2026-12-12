"use client";
import { useEffect, useState } from "react";
import {
  ArrowDown,
  ArrowRight,
  ArrowUp,
  ArrowUpRight,
  BookOpen,
  Check,
  CheckCheck,
  Clapperboard,
  Clock3,
  Copy,
  Download,
  ExternalLink,
  FileJson,
  Film,
  FolderOpen,
  Image as ImageIcon,
  Layers3,
  LayoutGrid,
  Link2,
  Palette,
  Plus,
  Settings2,
  ShieldCheck,
  Sparkles,
  Upload,
  WandSparkles,
} from "lucide-react";
import type { Asset } from "@/lib/model";
import { shotPrompt } from "@/lib/exports";
import { useRoom } from "./room-context";
import { Badge, Button, Empty, PageHeading, Picture, relativeTime } from "./ui";

export function ShotsView() {
  const { project: p, openModal, commit, busy, notify } = useRoom();
  const [sceneFilter, setSceneFilter] = useState("all");
  const visual = ["Film", "Series"].includes(p.medium);
  const label =
    p.medium === "Comic"
      ? "Panel"
      : p.medium === "Audio"
        ? "Sound cue"
        : p.medium === "Stage"
          ? "Blocking cue"
          : "Shot";
  const shots = p.shots.filter(
    (s) => sceneFilter === "all" || s.sceneId === sceneFilter,
  );
  const stale = p.shots.filter((s) => s.stale).length;
  return (
    <>
      <PageHeading
        eyebrow={`${label.toUpperCase()} BOARD`}
        title={
          p.medium === "Audio"
            ? "A story you can hear."
            : p.medium === "Stage"
              ? "Give the scene its space."
              : "Bring the story into focus."
        }
        subtitle="One accepted moment at a time. Every card remembers the scene and references it comes from."
      >
        <Button variant="primary" onClick={() => openModal({ type: "shot" })}>
          <Plus size={16} />
          Add {label.toLowerCase()}
        </Button>
      </PageHeading>
      <div className="board-toolbar">
        <div>
          <LayoutGrid size={17} />
          <strong>
            {p.shots.length} {label.toLowerCase()}
            {p.shots.length === 1 ? "" : "s"}
          </strong>
          <span className="toolbar-separator" />
          <span>
            {p.shots.reduce((n, s) => n + s.duration, 0)} seconds planned
          </span>
        </div>
        <select
          aria-label="Filter shots by scene"
          value={sceneFilter}
          onChange={(e) => setSceneFilter(e.target.value)}
        >
          <option value="all">All scenes</option>
          {p.scenes.map((s) => (
            <option value={s.id} key={s.id}>
              {s.title}
            </option>
          ))}
        </select>
      </div>
      {stale > 0 && (
        <div className="info-strip amber">
          <Link2 size={17} />
          <span>
            {stale} {label.toLowerCase()}
            {stale === 1 ? " needs" : "s need"} a continuity review. The script
            or a reference changed; your approved work has not been regenerated.
          </span>
        </div>
      )}
      {shots.length ? (
        <div className="shot-grid">
          {shots.map((shot) => {
            const ref = shot.refs[0];
            const asset = p.assets.find((a) => a.id === ref?.assetId);
            const image = asset?.versions.find((v) => v.id === ref?.versionId);
            return (
              <article className="shot-card card" key={shot.id}>
                <button
                  className="shot-image"
                  onClick={() => openModal({ type: "shot", id: shot.id })}
                >
                  <Picture src={image?.url} alt={shot.title} />
                  <span className="shot-number">
                    {String(p.shots.indexOf(shot) + 1).padStart(2, "0")}
                  </span>
                  <span className="shot-duration">
                    <Clock3 size={11} />
                    {shot.duration}s
                  </span>
                  {shot.stale && (
                    <span className="shot-stale">Review needed</span>
                  )}
                </button>
                <div className="shot-card-content">
                  <span className="eyebrow">
                    {p.scenes.find((s) => s.id === shot.sceneId)?.title ||
                      "Linked scene"}
                  </span>
                  <button
                    className="shot-title"
                    onClick={() => openModal({ type: "shot", id: shot.id })}
                  >
                    {shot.title}
                    <ArrowUpRight size={15} />
                  </button>
                  <div className="shot-tech">
                    <span>{shot.type || label}</span>
                    {visual && (
                      <>
                        <i />
                        <span>{shot.lens}</span>
                        <i />
                        <span>{shot.movement}</span>
                      </>
                    )}
                    <Badge tone={shot.status === "approved" ? "green" : "gray"}>
                      {shot.status === "approved" ? "Approved" : "Draft"}
                    </Badge>
                  </div>
                  {shot.beatQuote && (
                    <p className="shot-quote">“{shot.beatQuote}”</p>
                  )}
                  <div className="shot-ref-line">
                    <Layers3 size={12} />
                    {shot.refs.length
                      ? `${shot.refs.length} pinned reference${shot.refs.length === 1 ? "" : "s"}${image ? ` · ${image.label}` : ""}`
                      : "No reference attached yet"}
                  </div>
                  <div className="shot-card-footer">
                    <button
                      onClick={async () => {
                        try {
                          await navigator.clipboard.writeText(
                            JSON.stringify(shotPrompt(p, shot), null, 2),
                          );
                          notify(
                            "Prompt and version-pinned reference manifest copied.",
                          );
                        } catch {
                          notify(
                            "Clipboard unavailable. Open the shot to select and copy its prompt.",
                            true,
                          );
                        }
                      }}
                    >
                      <Copy size={13} />
                      Copy prompt
                    </button>
                    <div>
                      <button
                        aria-label={`Move ${shot.title} earlier`}
                        disabled={busy || p.shots.indexOf(shot) === 0}
                        onClick={() =>
                          void commit({
                            type: "shot.move",
                            shotId: shot.id,
                            direction: "up",
                          })
                        }
                      >
                        <ArrowUp size={14} />
                      </button>
                      <button
                        aria-label={`Move ${shot.title} later`}
                        disabled={
                          busy || p.shots.indexOf(shot) === p.shots.length - 1
                        }
                        onClick={() =>
                          void commit({
                            type: "shot.move",
                            shotId: shot.id,
                            direction: "down",
                          })
                        }
                      >
                        <ArrowDown size={14} />
                      </button>
                    </div>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <Empty
          title={`The first ${label.toLowerCase()} is yours.`}
          description="Choose an accepted scene, link the precise moment it covers, and attach a reference. You can fill in the details as you go."
        >
          <Button variant="primary" onClick={() => openModal({ type: "shot" })}>
            <Plus size={15} />
            Add {label.toLowerCase()}
          </Button>
        </Empty>
      )}
      <div className="board-footnote">
        <ShieldCheck size={14} />
        <span>
          Prompts are copyable production notes, not generated media. References
          stay pinned to the exact version you chose.
        </span>
      </div>
    </>
  );
}

export function AssetsView() {
  const { project: p, openModal } = useRoom();
  const [filter, setFilter] = useState("all");
  const categories: { id: "all" | Asset["kind"]; label: string }[] = [
    { id: "all", label: "All references" },
    { id: "character", label: "Characters" },
    { id: "location", label: "Locations" },
    { id: "prop", label: "Props" },
    { id: "costume", label: "Costumes" },
    { id: "atmosphere", label: "Atmosphere" },
  ];
  const assets = p.assets.filter((a) => filter === "all" || a.kind === filter);
  return (
    <>
      <PageHeading
        eyebrow="ASSET & REFERENCE LIBRARY"
        title="A world worth seeing."
        subtitle="The faces, places, and small details that make this story unmistakably yours."
      >
        <Button variant="primary" onClick={() => openModal({ type: "asset" })}>
          <Upload size={15} />
          Add a reference
        </Button>
      </PageHeading>
      <div className="tabs asset-tabs">
        {categories.map((c) => (
          <button
            key={c.id}
            className={filter === c.id ? "active" : ""}
            onClick={() => setFilter(c.id)}
          >
            {c.label}
            <span>
              {c.id === "all"
                ? p.assets.length
                : p.assets.filter((a) => a.kind === c.id).length}
            </span>
          </button>
        ))}
      </div>
      <div className="info-strip">
        <Layers3 size={17} />
        <span>
          One approved reference. As many possibilities as you need. New
          versions never overwrite old ones.
        </span>
      </div>
      {assets.length ? (
        <div className="asset-grid">
          {assets.map((a) => {
            const version =
              a.versions.find((v) => v.id === a.approvedVersionId) ||
              a.versions.at(-1);
            return (
              <button
                className="asset-card card"
                key={a.id}
                onClick={() => openModal({ type: "asset", id: a.id })}
              >
                <div className="asset-image">
                  <Picture src={version?.url} alt={a.name} />
                  {a.approvedVersionId && (
                    <span className="approved-image-label">
                      <Check size={11} />
                      Approved reference
                    </span>
                  )}
                  <span className="asset-version-count">
                    <Layers3 size={11} />
                    {a.versions.length}{" "}
                    {a.versions.length === 1 ? "version" : "versions"}
                  </span>
                </div>
                <div className="asset-card-body">
                  <span className="eyebrow">{a.kind}</span>
                  <h3>
                    {a.name}
                    <ArrowUpRight size={15} />
                  </h3>
                  <p>{a.notes || "A reference with a story still to tell."}</p>
                  <div>
                    <span>{version?.label || "No reference uploaded"}</span>
                    <span>
                      {
                        p.shots.filter((s) =>
                          s.refs.some((r) => r.assetId === a.id),
                        ).length
                      }{" "}
                      linked shots
                    </span>
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      ) : (
        <Empty
          title="Give the story a visual language."
          description="Upload an image of a character, room, object, costume, or atmosphere. Keep alternatives and approve the version you want to use."
        >
          <Button
            variant="primary"
            onClick={() => openModal({ type: "asset" })}
          >
            <Upload size={15} />
            Upload a reference
          </Button>
        </Empty>
      )}
      <div className="board-footnote">
        <Palette size={15} />
        <span>
          Character studies, room layouts, costume boards, prop states, and
          scene look sheets all belong here. Upload PNG, JPEG, WebP, or GIF up
          to 5 MB.
        </span>
      </div>
    </>
  );
}

export function ProjectsView() {
  const { projects, project, switchProject, openModal, refreshProjects } =
    useRoom();
  useEffect(() => {
    void refreshProjects();
  }, [refreshProjects]);
  return (
    <>
      <PageHeading
        eyebrow="YOUR WORKSPACE"
        title="There’s room for another story."
        subtitle="Every project keeps its own writing, canon, possibilities, and production materials."
      >
        <Button onClick={() => openModal({ type: "project" })}>
          <Upload size={15} />
          Import project
        </Button>
        <Button
          variant="primary"
          onClick={() => openModal({ type: "project" })}
        >
          <Plus size={16} />
          New project
        </Button>
      </PageHeading>
      <div className="project-grid">
        {projects.map((p) => (
          <button
            className="project-card card"
            key={p.id}
            onClick={() => void switchProject(p.id)}
          >
            <div className="project-cover">
              {p.cover ? (
                <Picture src={p.cover} alt={p.title} />
              ) : (
                <BookOpen size={46} strokeWidth={1} />
              )}
              <span>
                {p.example ? "EDITABLE EXAMPLE" : p.medium.toUpperCase()}
              </span>
              {p.id === project.id && <Badge>Open now</Badge>}
            </div>
            <div className="project-card-body">
              <h3>
                {p.title}
                <ArrowUpRight size={18} />
              </h3>
              <p>{p.premise || "A story still finding its shape."}</p>
              <div>
                <span>{p.scenes} scenes</span>
                <span>Updated {relativeTime(p.updatedAt).toLowerCase()}</span>
              </div>
            </div>
          </button>
        ))}
        <button
          className="new-project-card"
          onClick={() => openModal({ type: "project" })}
        >
          <span>
            <Plus size={25} />
          </span>
          <h3>A fresh page.</h3>
          <p>Start anywhere. Make it yours.</p>
        </button>
      </div>
    </>
  );
}

export function SettingsView() {
  const { project: p, providerConnected, openModal } = useRoom();
  return (
    <>
      <PageHeading
        eyebrow="WORKSPACE SETTINGS"
        title="A little space to make it yours."
        subtitle="A manual-first workspace. AI is a collaborator when you choose to connect it."
      >
        <Button onClick={() => openModal({ type: "settings" })}>
          <Settings2 size={15} />
          Project details
        </Button>
      </PageHeading>
      <div className="settings-grid">
        <section className="settings-card card">
          <span className="settings-icon">
            <BookOpen size={24} strokeWidth={1.4} />
          </span>
          <h2>Your current story</h2>
          <h3>{p.title}</h3>
          <p>
            {p.medium} · {p.genre || "Genre open"} · {p.tone || "Tone open"}
          </p>
          <Button onClick={() => openModal({ type: "settings" })}>
            Edit optional project settings
            <ArrowRight size={14} />
          </Button>
        </section>
        <section className="settings-card card">
          <div className="settings-card-top">
            <span className="settings-icon">
              <Sparkles size={24} strokeWidth={1.4} />
            </span>
            <Badge tone={providerConnected ? "green" : "gray"}>
              {providerConnected ? "Connected" : "Not connected"}
            </Badge>
          </div>
          <h2>Claude, when you want it.</h2>
          <p>
            Dialogue reply options, one-beat improvisation, longer runs, and
            retakes through the official Anthropic Messages API.
          </p>
          <div className="config-note">
            <strong>Server configuration</strong>
            <p>
              Add <code>ANTHROPIC_API_KEY</code> to your environment and
              restart. Optionally set <code>ANTHROPIC_MODEL</code>. Keys never
              enter browser code.
            </p>
          </div>
          <p className="small-note">
            This is a replaceable provider adapter, not a claimed Claude Code
            subscription integration. All output remains a proposal.
          </p>
        </section>
        <section className="settings-card card">
          <span className="settings-icon">
            <ImageIcon size={24} strokeWidth={1.4} />
          </span>
          <h2>References, without a provider.</h2>
          <p>
            Uploads, approved reference versions, alternates, shot manifests,
            and copyable image/motion prompts work now.
          </p>
          <div className="info-strip">
            <span>
              Image, video, and audio generation are not connected. No fake
              generations or speculative service endpoints.
            </span>
          </div>
          <p className="small-note">
            Voice assignments and sound/performance notes are saved with
            characters and shots. Media-generation adapters are a follow-up.
          </p>
        </section>
        <section className="settings-card card">
          <span className="settings-icon">
            <Download size={24} strokeWidth={1.4} />
          </span>
          <h2>Your story can travel.</h2>
          <p>
            Portable JSON with embedded uploads, an accepted Fountain script,
            and a readable handoff summary.
          </p>
          <div className="integration-row">
            <span>Scarlet Keyframe</span>
            <Badge tone="amber">Storyboard adapter · Beta</Badge>
          </div>
          <div className="integration-row">
            <span>PlayFrame</span>
            <Badge tone="gray">Repository unavailable</Badge>
          </div>
          <Button onClick={() => openModal({ type: "export" })}>
            Export your project
            <ArrowRight size={14} />
          </Button>
        </section>
      </div>
      <div className="workspace-principles card">
        <ShieldCheck size={23} strokeWidth={1.5} />
        <div>
          <h3>Your story. Your decisions.</h3>
          <p>
            PostgreSQL stores your project independently of chat history.
            Unsprung twists and discarded takes are excluded from accepted
            continuity. Previous references are preserved. This is a single-user
            workspace; add authentication before exposing a production
            deployment publicly.
          </p>
        </div>
      </div>
      <div className="keyboard-hints">
        <span>
          <kbd>⌘ / Ctrl</kbd>
          <kbd>K</kbd>Search this project
        </span>
        <span>
          <kbd>⌘ / Ctrl</kbd>
          <kbd>S</kbd>Save the focused script editor
        </span>
        <span>
          <kbd>Esc</kbd>Close a dialog
        </span>
      </div>
    </>
  );
}
