"use client";
import { useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BookText,
  Check,
  ChevronRight,
  Clapperboard,
  Clock3,
  Feather,
  GalleryVerticalEnd,
  Image as ImageIcon,
  Lightbulb,
  MoreHorizontal,
  Pin,
  Plus,
  ShieldCheck,
  Sparkles,
  UsersRound,
} from "lucide-react";
import { useRoom } from "./room-context";
import {
  Badge,
  Button,
  PageHeading,
  Picture,
  SectionHeading,
  relativeTime,
} from "./ui";

export function Overview() {
  const { project: p, navigate, openModal, selectedSceneId } = useRoom();
  const [adding, setAdding] = useState(false);
  const scene = p.scenes.find((s) => s.id === selectedSceneId) || p.scenes[0];
  const sceneNumber = scene
    ? String(p.scenes.indexOf(scene) + 1).padStart(2, "0")
    : "01";
  const accepted = p.scenes.filter((s) => s.status === "accepted").length;
  const stats = [
    {
      label: "Scenes",
      value: p.scenes.length,
      detail: `${accepted} accepted · ${p.scenes.length - accepted} in draft`,
      icon: BookText,
      view: "script" as const,
    },
    {
      label: "Characters",
      value: p.characters.length,
      detail: `${p.relationships.length} relationships to explore`,
      icon: UsersRound,
      view: "characters" as const,
    },
    {
      label: "Canon facts",
      value: p.facts.length,
      detail: "The things you’ve made true",
      icon: Pin,
      view: "canon" as const,
    },
    {
      label:
        p.medium === "Comic"
          ? "Panels"
          : p.medium === "Audio"
            ? "Sound cues"
            : p.medium === "Stage"
              ? "Blocking cues"
              : "Shots",
      value: p.shots.length,
      detail: `${p.shots.filter((s) => s.status === "approved").length} approved · a world taking shape`,
      icon: GalleryVerticalEnd,
      view: "shots" as const,
    },
  ];
  const featuredAssets = [
    p.assets.find((a) => a.kind === "location"),
    p.assets.find((a) => a.kind === "prop"),
    p.assets.find((a) => a.kind === "atmosphere"),
    p.assets.find((a) => a.kind === "character"),
  ].filter((a) => !!a);
  return (
    <>
      <PageHeading
        eyebrow="PROJECT OVERVIEW"
        title={p.title}
        subtitle={
          p.example
            ? "A story about what we keep. And what we can’t let go."
            : p.premise ||
              "A blank page. A loose thread. Start wherever the story finds you."
        }
      >
        <div className="quick-add-wrap">
          <Button
            variant="primary"
            onClick={() => setAdding(!adding)}
            aria-expanded={adding}
          >
            <Plus size={16} />
            Add to story
          </Button>
          {adding && (
            <>
              <button
                className="menu-dismiss"
                aria-label="Close quick add"
                onClick={() => setAdding(false)}
              />
              <div className="quick-add-menu">
                {(
                  [
                    { type: "scene", icon: BookText, label: "A new scene" },
                    {
                      type: "character",
                      icon: UsersRound,
                      label: "A character",
                    },
                    { type: "fact", icon: Pin, label: "A story fact" },
                    {
                      type: "shot",
                      icon: Clapperboard,
                      label: "A shot or cue",
                    },
                    {
                      type: "asset",
                      icon: ImageIcon,
                      label: "A visual reference",
                    },
                  ] as const
                ).map((item) => (
                  <button
                    key={item.type}
                    onClick={() => {
                      setAdding(false);
                      openModal({ type: item.type });
                    }}
                  >
                    <item.icon size={16} />
                    {item.label}
                    <Plus size={13} />
                  </button>
                ))}
                <button
                  onClick={() => {
                    setAdding(false);
                    navigate("directing");
                  }}
                >
                  <Sparkles size={16} />A line of dialogue
                  <ArrowUpRight size={13} />
                </button>
              </div>
            </>
          )}
        </div>
        <button
          className="icon-button more-project"
          title="Project details"
          aria-label="Edit project details"
          onClick={() => openModal({ type: "settings" })}
        >
          <MoreHorizontal size={20} />
        </button>
      </PageHeading>
      <div className="project-meta">
        <span>
          <Clapperboard size={13} />
          {p.medium}
        </span>
        {p.genre && (
          <>
            <i />
            <span>{p.genre}</span>
          </>
        )}
        {p.tone && (
          <>
            <i />
            <span>{p.tone}</span>
          </>
        )}
        <button onClick={() => openModal({ type: "settings" })}>
          Edit details
          <ArrowUpRight size={11} />
        </button>
        {p.example && <span className="example-tag">EXAMPLE PROJECT</span>}
      </div>
      <div className="overview-hero-grid">
        <section className={`story-hero ${p.cover ? "" : "empty-hero"}`}>
          {p.cover && (
            <Picture
              src={p.cover}
              alt="Warm afternoon light in the old family house"
              className="hero-image"
            />
          )}
          <div className="hero-shade" />
          <div className="hero-copy">
            <span className="hero-eyebrow">
              <span />
              BACK TO YOUR STORY
            </span>
            <h2>
              {p.example ? (
                <>
                  Some things are easier
                  <br />
                  to leave unsaid.
                </>
              ) : p.scenes.length ? (
                <>
                  There’s more
                  <br />
                  to this story.
                </>
              ) : (
                <>
                  It starts with
                  <br />a little possibility.
                </>
              )}
            </h2>
            <p>
              {scene
                ? `Scene ${sceneNumber} · ${scene.title}`
                : "No rules about where to begin."}
            </p>
            <button
              className="hero-button"
              onClick={() =>
                scene
                  ? navigate("script", scene.id)
                  : openModal({ type: "scene" })
              }
            >
              <Feather size={15} />
              {scene ? "Continue writing" : "Write your first scene"}
              <ArrowRight size={16} />
            </button>
          </div>
          <span className="hero-image-label">
            <span /> YOUR STORY IN PROGRESS
          </span>
        </section>
        <section className="possibility-card">
          <div className="possibility-top">
            <span className="eyebrow">THE DIRECTING ROOM</span>
            <Sparkles size={22} strokeWidth={1.35} />
          </div>
          <h2>
            What if it went
            <br />a different way?
          </h2>
          <p>
            Try a line. Follow a feeling. Explore the
            <br className="wide-break" /> possibilities without changing your
            story.
          </p>
          <button
            onClick={() => navigate("directing")}
            className="explore-button"
          >
            <Clapperboard size={16} />
            Explore a scene
            <ArrowRight size={16} />
          </button>
          <span className="possibility-note">
            <ShieldCheck size={12} />
            Nothing is canon until you say so.
          </span>
        </section>
      </div>
      <div className="stats-row">
        {stats.map((stat) => (
          <button
            className="stat-item"
            key={stat.label}
            onClick={() => navigate(stat.view)}
          >
            <span className="stat-icon">
              <stat.icon size={20} strokeWidth={1.5} />
            </span>
            <span className="stat-content">
              <span className="stat-main">
                <strong>{String(stat.value).padStart(2, "0")}</strong>
                <span>{stat.label}</span>
              </span>
              <small>{stat.detail}</small>
            </span>
            <ChevronRight className="stat-arrow" size={14} />
          </button>
        ))}
      </div>
      <SectionHeading
        title="Pick up a thread"
        action="Open your story"
        onAction={() => navigate("script")}
      />
      <div className="desk-grid">
        <section className="recent-scene card">
          <div className="card-eyebrow">
            <span>
              <BookText size={13} />
              ON THE PAGE
            </span>
            {scene && (
              <Badge tone={scene.status === "accepted" ? "green" : "amber"}>
                {scene.status === "accepted" ? (
                  <>
                    <Check size={10} />
                    Accepted
                  </>
                ) : (
                  "In draft"
                )}
              </Badge>
            )}
          </div>
          <div className="scene-preview-title">
            <span>{sceneNumber}</span>
            <h3>{scene?.title || "Your first scene"}</h3>
          </div>
          <p className="screenplay-slug">
            {scene?.heading || "INT. A WORLD OF YOUR MAKING — DAY"}
          </p>
          <p className="scene-preview-copy">
            {scene?.content.split("\n\n")[0] ||
              "A character. A place. Something about to happen. You don’t need to know the ending to begin."}
          </p>
          <div className="recent-scene-footer">
            <span>
              <Clock3 size={12} />
              {scene
                ? `Edited ${relativeTime(scene.updatedAt).toLowerCase()}`
                : "The page is yours"}
            </span>
            <button
              onClick={() =>
                scene
                  ? navigate("script", scene.id)
                  : openModal({ type: "scene" })
              }
            >
              Back to the scene
              <ArrowRight size={14} />
            </button>
          </div>
        </section>
        <section className="character-overview card">
          <div className="card-eyebrow">
            <span>
              <UsersRound size={14} />
              THE PEOPLE IN YOUR STORY
            </span>
            <button
              className="icon-button tiny"
              aria-label="Open characters"
              onClick={() => navigate("characters")}
            >
              <ArrowUpRight size={16} />
            </button>
          </div>
          {p.characters.slice(0, 2).map((c, index) => (
            <button
              className="character-row"
              key={c.id}
              onClick={() => openModal({ type: "character", id: c.id })}
            >
              <span className={`character-avatar color-${index}`}>
                {c.image ? (
                  <Picture src={c.image} alt={c.name} />
                ) : (
                  c.name.charAt(0)
                )}
              </span>
              <span className="character-row-info">
                <strong>{c.name}</strong>
                <small>
                  {c.role.split("·").pop()?.trim() ||
                    "A character waiting to unfold"}
                </small>
              </span>
              <span className="character-role">
                {c.role.split("·")[0].trim() || "Character"}
              </span>
              <ChevronRight size={13} />
            </button>
          ))}
          {!p.characters.length && (
            <p className="quiet-copy">
              Who’s at the heart of your story? Start with a name, a voice, or
              an impossible want.
            </p>
          )}
          <button
            className="add-character-link"
            onClick={() => openModal({ type: "character" })}
          >
            <Plus size={14} />
            Make room for someone new
          </button>
        </section>
      </div>
      <SectionHeading
        title="A world worth seeing"
        action="Open asset library"
        onAction={() => navigate("assets")}
      />
      <div className="reference-strip">
        {featuredAssets.slice(0, 4).map((a) => {
          const version =
            a.versions.find((v) => v.id === a.approvedVersionId) ||
            a.versions[0];
          return (
            <button
              className="reference-mini"
              key={a.id}
              onClick={() => openModal({ type: "asset", id: a.id })}
            >
              <div className="reference-mini-image">
                <Picture src={version?.url} alt={a.name} />
                <span>
                  <Check size={10} />
                  Reference
                </span>
              </div>
              <div>
                <strong>{a.name}</strong>
                <span>
                  {a.kind}
                  <ArrowUpRight size={12} />
                </span>
              </div>
            </button>
          );
        })}
        {!featuredAssets.length && (
          <button
            className="empty-reference"
            onClick={() => openModal({ type: "asset" })}
          >
            <ImageIcon size={24} />
            <strong>Give your world a visual language</strong>
            <span>
              Upload a character, place, or meaningful object.
              <Plus size={16} />
            </span>
          </button>
        )}
      </div>
      <div className="overview-footer">
        <span>
          <Lightbulb size={13} />A scene, a face, a half-formed idea. There’s no
          wrong place to start.
        </span>
        <span>
          Your story. Your call.
          <Feather size={12} />
        </span>
      </div>
    </>
  );
}
