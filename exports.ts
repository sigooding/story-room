import { type Project, type Shot } from "./model";
import { acceptedContext } from "./domain";

export function fountainExport(p: Project) {
  return `Title: ${p.title}\nCredit: Written in Story Room\n\n${p.scenes
    .filter((s) => s.status === "accepted")
    .map((s) => `${s.heading}\n\n${s.content}`)
    .join("\n\n===\n\n")}\n`;
}
export function portableExport(p: Project) {
  return {
    format: "story-room",
    version: 1,
    exportedAt: new Date().toISOString(),
    project: p,
    accepted: acceptedContext(p),
    assetManifest: p.assets.map((a) => ({
      id: a.id,
      name: a.name,
      kind: a.kind,
      approvedVersionId: a.approvedVersionId,
      versions: a.versions,
    })),
    note: "The project contains drafts and alternates with explicit statuses. Only accepted is authoritative continuity. Uploaded/local images are embedded; external stock references remain URLs.",
  };
}
export function handoffExport(p: Project) {
  const names = (id: string) =>
    p.characters.find((c) => c.id === id)?.name || id;
  return `# Resume: ${p.title}\n\nSaved ${p.updatedAt}. Generated directly from saved state, not AI.\n\n## Project\n${p.premise || "No premise set."}\n\n${p.medium} · ${p.genre || "Genre open"} · ${p.tone || "Tone open"}\n\n## Accepted script\n${p.scenes
    .filter((s) => s.status === "accepted")
    .map((s) => `### ${s.title}\n${s.heading}\n\n${s.content}`)
    .join(
      "\n\n",
    )}\n\n## Accepted canon\n${p.facts.map((f) => `- ${f.text}`).join("\n") || "No facts pinned yet."}\n\n## Characters and knowledge\n${p.characters.map((c) => `### ${c.name}\nRole: ${c.role || "Open"}\n${c.description}\nVoice: ${c.voice || "Unspecified"}\nObjective: ${c.objective || "Open"}\nSecret: ${c.secret || "Unspecified"}\n${c.knowledge.map((k) => `- ${k.kind.toUpperCase()}: ${k.text} (source: ${k.source || "not recorded"}; scene: ${k.sceneId || "not recorded"}; beat: ${k.beatId || "not recorded"})`).join("\n")}`).join("\n\n")}\n\n## Relationships\n${p.relationships.map((r) => `- ${names(r.fromId)} ↔ ${names(r.toId)}: ${r.label}. ${r.history} ${r.evolves}`).join("\n")}\n\n## Open threads\n${p.threads
    .filter((t) => t.status === "open")
    .map((t) => `- ${t.text}`)
    .join("\n")}\n\n## Possibilities — NOT canon\n${p.twists
    .filter((t) => t.status === "possibility")
    .map((t) => `- Unsprung twist: ${t.text}`)
    .join("\n")}\n${p.takes
    .filter((t) => t.status === "proposal")
    .map((t) => `- Pending take: ${t.title}`)
    .join(
      "\n",
    )}\n\n## Production\n${p.shots.map((s) => `- ${s.title} (${s.type}, ${s.duration}s, ${s.status})${s.stale ? " — NEEDS CONTINUITY REVIEW" : ""}; scene ${s.sceneId}; ${s.refs.length} version-pinned references.`).join("\n")}\n\n## Recent decisions\n${p.decisions
    .slice(-20)
    .map(
      (d) =>
        `- ${d.at}: ${d.action} — ${d.detail}${d.reason ? ` Reason: ${d.reason}` : ""}`,
    )
    .join(
      "\n",
    )}\n\n## Working rules\nAccepted state is authoritative. Drafts, unsprung twists, and discarded takes do not establish facts. Character beliefs are not objective truth. AI material must be reviewed and pinned; never overwrite accepted work silently.\n`;
}
export function shotPrompt(p: Project, shot: Shot) {
  const references = shot.refs.map((r) => {
    const asset = p.assets.find((a) => a.id === r.assetId);
    const version = asset?.versions.find((v) => v.id === r.versionId);
    return {
      assetId: r.assetId,
      versionId: r.versionId,
      name: asset?.name,
      kind: asset?.kind,
      url: version?.url,
      approved: asset?.approvedVersionId === r.versionId,
    };
  });
  const film = ["Film", "Series"].includes(p.medium);
  const visual = !["Audio", "Stage"].includes(p.medium);
  return {
    format: "story-room-shot-prompt",
    provider: "generic — not submitted to a generation service",
    medium: p.medium,
    shot: shot.title,
    sceneId: shot.sceneId,
    acceptedMoment: shot.beatQuote,
    action: shot.framing,
    ...(visual
      ? {
          imagePrompt:
            shot.imagePrompt ||
            `${shot.type} of ${shot.title}. ${shot.framing} ${shot.lighting}. ${p.visualStyle}.`,
          aspectRatio: shot.aspectRatio,
        }
      : {}),
    ...(film
      ? {
          motionPrompt:
            shot.motionPrompt ||
            `${shot.framing || shot.beatQuote} ${shot.movement} camera. ${shot.duration} seconds. ${shot.aspectRatio}.`,
          camera: {
            type: shot.type,
            movement: shot.movement,
            angle: shot.angle,
            lens: shot.lens,
          },
        }
      : {}),
    ...(p.medium !== "Comic" ? { durationSeconds: shot.duration } : {}),
    ...(p.medium === "Stage"
      ? { blocking: shot.framing, lighting: shot.lighting }
      : {}),
    sound: shot.audioNotes,
    voices: p.characters
      .filter((c) => c.voiceAssignment)
      .map((c) => ({
        characterId: c.id,
        character: c.name,
        assignment: c.voiceAssignment,
      })),
    references,
    stale: shot.stale,
  };
}
// Mapped to PortableStoryBundle / StoryLike / BeatLike in scarlet-keyframe:
// src/core/exportBundle.ts and src/core/model.ts. One shot becomes one beat, at 24fps.
export function scarletExport(p: Project) {
  if (!["Film", "Series"].includes(p.medium))
    throw new Error("Scarlet export supports film and series projects only.");
  const scenes = p.scenes.filter((s) => s.status === "accepted");
  if (!scenes.length)
    throw new Error("Accept at least one scene before exporting a storyboard.");
  const assets: {
    id: string;
    name: string;
    type: string;
    mime: string;
    size: number;
    uploadedAt: number;
    dataUrl: string;
  }[] = [];
  const picture = (shot: Shot) => {
    const ref = shot.refs[0];
    if (!ref) return undefined;
    const asset = p.assets.find((a) => a.id === ref.assetId);
    const v = asset?.versions.find((v) => v.id === ref.versionId);
    if (!v) return undefined;
    if (!v.url.startsWith("data:")) return v.url;
    if (!assets.some((a) => a.id === v.id)) {
      const base64 = v.url.split(",")[1] || "";
      assets.push({
        id: v.id,
        name: asset!.name,
        type: "image",
        mime: v.url.slice(5, v.url.indexOf(";")),
        size: Math.floor(base64.length * 0.75),
        uploadedAt: new Date(v.createdAt).getTime(),
        dataUrl: v.url,
      });
    }
    return `asset:${v.id}`;
  };
  const story = {
    id: p.id,
    title: p.title,
    tagline: p.premise,
    startSceneId: scenes[0].id,
    scenes: scenes.map((s, index) => ({
      id: s.id,
      title: s.title,
      autoAdvanceTargetSceneId: scenes[index + 1]?.id,
      prose: `${s.heading}\n\n${s.content}`,
      choices: [],
      dialogueBeats: p.shots
        .filter((shot) => shot.sceneId === s.id)
        .map((shot) => ({
          id: shot.id,
          text: shot.beatQuote,
          shotDescription: [
            shot.title,
            shot.type,
            shot.framing,
            shot.lighting,
            shot.stale ? "CONTINUITY REVIEW REQUIRED" : "",
          ]
            .filter(Boolean)
            .join(" · "),
          background: picture(shot),
          gap: !shot.refs[0],
          backgroundHold: false,
          durationFrames: Math.max(1, Math.round(shot.duration * 24)),
          silent: true,
          cinematic: { mode: "static" },
        })),
    })),
  };
  return { story, assets, missing: [], audioClips: [] };
}
