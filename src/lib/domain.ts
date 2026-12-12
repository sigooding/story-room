import {
  type Command,
  type Project,
  type Take,
  now,
  uid,
  projectSchema,
} from "./model";

export class DomainError extends Error {}
function requireThat(condition: unknown, message: string): asserts condition {
  if (!condition) throw new DomainError(message);
}
function upsert<T extends { id: string }>(items: T[], value: T) {
  const index = items.findIndex((x) => x.id === value.id);
  if (index < 0) items.push(value);
  else items[index] = value;
}
export function acceptedContext(project: Project) {
  return {
    title: project.title,
    premise: project.premise,
    medium: project.medium,
    genre: project.genre,
    tone: project.tone,
    visualStyle: project.visualStyle,
    scenes: project.scenes.filter((s) => s.status === "accepted"),
    characters: project.characters,
    relationships: project.relationships,
    facts: project.facts,
    threads: project.threads,
    sprungTwists: project.twists.filter((t) => t.status === "sprung"),
  };
}
export function applyCommand(original: Project, command: Command): Project {
  const p = structuredClone(original);
  const log = (action: string, detail: string, reason?: string) =>
    p.decisions.push({
      id: uid(),
      at: now(),
      action,
      detail,
      ...(reason?.trim() ? { reason: reason.trim() } : {}),
    });
  const stale = (sceneId?: string) => {
    p.shots.forEach((s) => {
      if (!sceneId || s.sceneId === sceneId) s.stale = true;
    });
  };
  const sceneExists = (sceneId: string) =>
    requireThat(
      !sceneId || p.scenes.some((s) => s.id === sceneId),
      "The linked scene no longer exists.",
    );
  switch (command.type) {
    case "settings":
      if (
        p.medium !== command.values.medium ||
        p.visualStyle !== command.values.visualStyle
      )
        stale();
      Object.assign(p, command.values);
      log("Project updated", p.title);
      break;
    case "scene.save": {
      const previous = p.scenes.find((s) => s.id === command.scene.id);
      if (
        previous &&
        (previous.content !== command.scene.content ||
          previous.status !== command.scene.status ||
          previous.heading !== command.scene.heading)
      )
        stale(previous.id);
      upsert(p.scenes, { ...command.scene, updatedAt: now() });
      log(previous ? "Scene revised" : "Scene added", command.scene.title);
      break;
    }
    case "character.save": {
      const previous = p.characters.find((c) => c.id === command.character.id);
      upsert(p.characters, {
        ...command.character,
        knowledge: previous?.knowledge ?? command.character.knowledge,
      });
      if (previous) stale();
      log(
        previous ? "Character revised" : "Character added",
        command.character.name,
      );
      break;
    }
    case "knowledge.add": {
      const character = p.characters.find((c) => c.id === command.characterId);
      requireThat(character, "Character not found.");
      sceneExists(command.knowledge.sceneId);
      requireThat(
        !character.knowledge.some((k) => k.id === command.knowledge.id),
        "This knowledge is already recorded.",
      );
      character.knowledge.push(command.knowledge);
      log(
        "Knowledge recorded",
        `${character.name} ${command.knowledge.kind}: ${command.knowledge.text}`,
      );
      break;
    }
    case "relationship.save":
      requireThat(
        command.relationship.fromId !== command.relationship.toId,
        "Choose two different characters.",
      );
      requireThat(
        [command.relationship.fromId, command.relationship.toId].every((id) =>
          p.characters.some((c) => c.id === id),
        ),
        "A relationship needs two existing characters.",
      );
      upsert(p.relationships, command.relationship);
      log("Relationship saved", command.relationship.label);
      break;
    case "fact.save": {
      const previous = p.facts.find((f) => f.id === command.fact.id);
      sceneExists(command.fact.sceneId);
      requireThat(
        !previous ||
          previous.text === command.fact.text ||
          command.reason?.trim(),
        "Add a reason when revising an accepted fact.",
      );
      upsert(p.facts, command.fact);
      stale();
      log(
        previous ? "Canon revised" : "Fact pinned",
        previous
          ? `${previous.text} → ${command.fact.text}`
          : command.fact.text,
        command.reason,
      );
      break;
    }
    case "thread.save":
      sceneExists(command.thread.sceneId);
      upsert(p.threads, command.thread);
      log("Thread updated", command.thread.text);
      break;
    case "twist.save": {
      sceneExists(command.twist.sceneId);
      const previous = p.twists.find((t) => t.id === command.twist.id);
      if (
        previous?.status === "sprung" &&
        (command.twist.text !== previous.text ||
          command.twist.status !== "sprung")
      )
        requireThat(
          command.reason?.trim(),
          "Add a reason to revise a twist that is already canon.",
        );
      upsert(p.twists, command.twist);
      const source = `twist:${command.twist.id}`;
      p.facts = p.facts.filter((f) => f.source !== source);
      if (command.twist.status === "sprung") {
        p.facts.push({
          id: uid(),
          text: command.twist.text,
          kind: "revelation",
          sceneId: command.twist.sceneId,
          source,
        });
        stale();
      }
      if (previous?.status === "sprung") stale();
      log(
        command.twist.status === "sprung" ? "Twist sprung" : "Twist updated",
        command.twist.text,
        command.reason,
      );
      break;
    }
    case "take.save": {
      sceneExists(command.take.sceneId);
      requireThat(
        !p.takes.some((t) => t.id === command.take.id),
        "Retakes must be saved as a new version.",
      );
      requireThat(
        command.take.status === "proposal" &&
          command.take.beats.every((b) => !b.pinned),
        "New takes must start as unpinned proposals.",
      );
      const ids = command.take.beats.map((b) => b.id);
      requireThat(new Set(ids).size === ids.length, "Beat IDs must be unique.");
      for (const beat of command.take.beats)
        requireThat(
          !beat.revelation ||
            beat.revelation.characterIds.every((id) =>
              p.characters.some((c) => c.id === id),
            ),
          "A revelation references an unknown character.",
        );
      p.takes.push(command.take);
      log("Take created", command.take.title);
      break;
    }
    case "take.pin": {
      const take = p.takes.find((t) => t.id === command.takeId);
      requireThat(take, "Take not found.");
      requireThat(
        take.status === "proposal",
        "Only an active proposal can be pinned. Retake an alternate first.",
      );
      requireThat(
        !take.warnings.length ||
          (command.acknowledgeConflicts && command.reason?.trim()),
        "Review the continuity warning and give a reason before accepting this take.",
      );
      const scene = p.scenes.find((s) => s.id === take.sceneId);
      requireThat(
        scene && scene.status === "accepted",
        "Choose an accepted scene before pinning a take.",
      );
      const beats = take.beats.filter(
        (b) => command.beatIds.includes(b.id) && !b.pinned,
      );
      requireThat(beats.length > 0, "No new beats selected.");
      for (const beat of beats) {
        beat.pinned = true;
        scene.content += `${scene.content ? "\n\n" : ""}${beat.speaker && beat.speaker !== "Action" ? beat.speaker.toUpperCase() + "\n" : ""}${beat.text}`;
        if (beat.revelation) {
          const r = beat.revelation;
          if (r.kind === "knows")
            p.facts.push({
              id: uid(),
              text: r.text,
              kind: "revelation",
              sceneId: scene.id,
              source: `take:${take.id}:beat:${beat.id}`,
            });
          for (const characterId of r.characterIds) {
            const character = p.characters.find((c) => c.id === characterId);
            requireThat(character, "Revelation character not found.");
            character.knowledge.push({
              id: uid(),
              text: r.text,
              kind: r.kind,
              sceneId: scene.id,
              source: `Take: ${take.title}; ${beat.speaker || "action"}`,
              beatId: beat.id,
            });
          }
        }
      }
      scene.updatedAt = now();
      stale(scene.id);
      if (take.beats.every((b) => b.pinned)) take.status = "accepted";
      log(
        "Take pinned",
        `${beats.length} beat${beats.length === 1 ? "" : "s"} from “${take.title}” → ${scene.title}`,
        command.reason,
      );
      break;
    }
    case "take.discard": {
      const take = p.takes.find((t) => t.id === command.takeId);
      requireThat(take, "Take not found.");
      requireThat(
        take.status === "proposal",
        "This take is not an active proposal.",
      );
      take.status = "alternate";
      log(
        "Take set aside",
        `${take.title}. Previously pinned beats, if any, remain accepted.`,
      );
      break;
    }
    case "shot.save": {
      const shot = command.shot;
      const scene = p.scenes.find((s) => s.id === shot.sceneId);
      requireThat(
        scene?.status === "accepted",
        "Shots must link to an accepted scene.",
      );
      requireThat(
        !shot.beatQuote || scene.content.includes(shot.beatQuote),
        "The linked quote must match a precise moment in the accepted scene.",
      );
      for (const ref of shot.refs)
        requireThat(
          p.assets.some(
            (a) =>
              a.id === ref.assetId &&
              a.versions.some((v) => v.id === ref.versionId),
          ),
          "A shot reference version is missing.",
        );
      upsert(p.shots, shot);
      log("Shot saved", shot.title);
      break;
    }
    case "shot.move": {
      const index = p.shots.findIndex((s) => s.id === command.shotId);
      requireThat(index >= 0, "Shot not found.");
      const target = index + (command.direction === "up" ? -1 : 1);
      if (target >= 0 && target < p.shots.length)
        [p.shots[index], p.shots[target]] = [p.shots[target], p.shots[index]];
      break;
    }
    case "asset.save": {
      const previous = p.assets.find((a) => a.id === command.asset.id);
      if (previous)
        upsert(p.assets, {
          ...command.asset,
          versions: previous.versions,
          approvedVersionId: previous.approvedVersionId,
        });
      else {
        requireThat(
          !command.asset.approvedVersionId ||
            command.asset.versions.some(
              (v) =>
                v.id === command.asset.approvedVersionId &&
                v.status === "approved",
            ),
          "Approved version is missing.",
        );
        p.assets.push(command.asset);
      }
      log("Reference saved", command.asset.name);
      break;
    }
    case "asset.version": {
      const asset = p.assets.find((a) => a.id === command.assetId);
      requireThat(asset, "Asset not found.");
      requireThat(
        !asset.versions.some((v) => v.id === command.version.id),
        "Never overwrite a reference version.",
      );
      asset.versions.push({ ...command.version, status: "candidate" });
      log("Reference candidate added", asset.name);
      break;
    }
    case "asset.reject": {
      const asset = p.assets.find((a) => a.id === command.assetId);
      requireThat(asset, "Asset not found.");
      const version = asset.versions.find((v) => v.id === command.versionId);
      requireThat(version, "Version not found.");
      requireThat(
        version.status !== "approved",
        "Approve a replacement before setting aside the approved reference.",
      );
      version.status = "alternate";
      log("Reference set aside", `${asset.name} · ${version.label}`);
      break;
    }
    case "asset.approve": {
      const asset = p.assets.find((a) => a.id === command.assetId);
      requireThat(asset, "Asset not found.");
      requireThat(
        asset.versions.some((v) => v.id === command.versionId),
        "Version not found.",
      );
      for (const v of asset.versions)
        v.status =
          v.id === command.versionId
            ? "approved"
            : v.status === "approved"
              ? "alternate"
              : v.status;
      asset.approvedVersionId = command.versionId;
      for (const s of p.shots)
        if (
          s.refs.some(
            (r) => r.assetId === asset.id && r.versionId !== command.versionId,
          )
        )
          s.stale = true;
      log(
        "Reference approved",
        `${asset.name} · ${asset.versions.find((v) => v.id === command.versionId)?.label}`,
      );
      break;
    }
  }
  p.updatedAt = now();
  return projectSchema.parse(p);
}
export function retake(take: Take): Take {
  return {
    ...structuredClone(take),
    id: uid(),
    title: `${take.title} · retake`,
    status: "proposal",
    createdAt: now(),
    beats: take.beats.map((b) => ({ ...b, id: uid(), pinned: false })),
  };
}
