import { test } from "node:test";
import assert from "node:assert/strict";
import {
  applyCommand,
  acceptedContext,
  DomainError,
  retake,
} from "../src/lib/domain";
import { exampleProject, importFountain } from "../src/lib/seed";
import { type Take, projectSchema } from "../src/lib/model";
import {
  fountainExport,
  handoffExport,
  portableExport,
  scarletExport,
} from "../src/lib/exports";

const proposal = (): Take => ({
  id: "test-take",
  sceneId: "scene-3",
  title: "A possible revelation",
  direction: "Test",
  source: "user",
  status: "proposal",
  createdAt: new Date().toISOString(),
  warnings: [],
  beats: [
    {
      id: "new-line",
      speaker: "Margot",
      text: "The will is in the drawer.",
      pinned: false,
      revelation: {
        text: "The will is in the drawer.",
        characterIds: ["ella"],
        kind: "knows",
      },
    },
    {
      id: "unused-line",
      speaker: "Ella",
      text: "I already knew about the stranger.",
      pinned: false,
      revelation: {
        text: "Ella knows about a stranger.",
        characterIds: ["margot"],
        kind: "knows",
      },
    },
  ],
});

test("discarding a revelation never changes accepted canon or character knowledge", () => {
  const original = exampleProject();
  const withTake = applyCommand(original, {
    type: "take.save",
    take: proposal(),
  });
  const discarded = applyCommand(withTake, {
    type: "take.discard",
    takeId: "test-take",
  });
  assert.deepEqual(discarded.facts, original.facts);
  assert.deepEqual(discarded.characters, original.characters);
  assert.deepEqual(discarded.scenes, original.scenes);
  assert.equal(discarded.takes.at(-1)?.status, "alternate");
  assert.equal(original.takes.length, 2);
});
test("pinning one beat updates only that beat, fact, and appropriate character knowledge", () => {
  const original = exampleProject();
  const withTake = applyCommand(original, {
    type: "take.save",
    take: proposal(),
  });
  const pinned = applyCommand(withTake, {
    type: "take.pin",
    takeId: "test-take",
    beatIds: ["new-line"],
  });
  assert.equal(pinned.facts.length, original.facts.length + 1);
  assert.equal(
    pinned.characters.find((c) => c.id === "ella")!.knowledge.length,
    2,
  );
  assert.equal(
    pinned.characters.find((c) => c.id === "margot")!.knowledge.length,
    1,
  );
  assert.equal(
    pinned.characters.find((c) => c.id === "ella")!.knowledge.at(-1)!.beatId,
    "new-line",
  );
  assert.ok(pinned.scenes[2].content.includes("The will is in the drawer."));
  assert.ok(
    !pinned.scenes[2].content.includes("I already knew about the stranger."),
  );
  assert.ok(
    pinned.shots.filter((s) => s.sceneId === "scene-3").every((s) => s.stale),
  );
  assert.throws(
    () =>
      applyCommand(pinned, {
        type: "take.pin",
        takeId: "test-take",
        beatIds: ["new-line"],
      }),
    DomainError,
  );
});
test("discarding the rest of a partly pinned take preserves only approved information", () => {
  let p = applyCommand(exampleProject(), {
    type: "take.save",
    take: proposal(),
  });
  p = applyCommand(p, {
    type: "take.pin",
    takeId: "test-take",
    beatIds: ["new-line"],
  });
  const previous = structuredClone(p);
  p = applyCommand(p, { type: "take.discard", takeId: "test-take" });
  assert.deepEqual(p.facts, previous.facts);
  assert.deepEqual(p.characters, previous.characters);
  assert.ok(!p.facts.some((f) => f.text.includes("stranger")));
});
test("a proposed character belief never becomes an objective fact", () => {
  const t = proposal();
  t.beats = [t.beats[0]];
  t.beats[0].revelation!.kind = "believes";
  let p = exampleProject();
  const count = p.facts.length;
  p = applyCommand(p, { type: "take.save", take: t });
  p = applyCommand(p, {
    type: "take.pin",
    takeId: t.id,
    beatIds: [t.beats[0].id],
  });
  assert.equal(p.facts.length, count);
  assert.equal(p.characters[0].knowledge.at(-1)?.kind, "believes");
});
test("unsprung twists and alternates are excluded from authoritative AI context", () => {
  const p = exampleProject();
  const context = JSON.stringify(acceptedContext(p));
  assert.ok(!context.includes(p.twists[0].text));
  assert.ok(!context.includes(p.takes[1].beats[0].text));
  assert.equal(p.twists[0].status, "possibility");
  const sprung = applyCommand(p, {
    type: "twist.save",
    twist: { ...p.twists[0], status: "sprung" },
  });
  assert.ok(sprung.facts.some((f) => f.text === p.twists[0].text));
  assert.throws(
    () =>
      applyCommand(sprung, {
        type: "twist.save",
        twist: { ...sprung.twists[0], status: "possibility" },
      }),
    DomainError,
  );
});
test("retaking and approving an image preserves the previous version and shot references", () => {
  const p = exampleProject();
  const previous = p.assets[0].versions[0];
  const oldShotRef = p.shots[0].refs[0];
  const withCandidate = applyCommand(p, {
    type: "asset.version",
    assetId: "house",
    version: {
      id: "house-v2",
      url: "https://example.com/new.jpg",
      label: "Rainy version",
      status: "candidate",
      createdAt: new Date().toISOString(),
    },
  });
  assert.equal(withCandidate.assets[0].approvedVersionId, previous.id);
  const approved = applyCommand(withCandidate, {
    type: "asset.approve",
    assetId: "house",
    versionId: "house-v2",
  });
  assert.equal(approved.assets[0].versions.length, 2);
  assert.equal(approved.assets[0].versions[0].url, previous.url);
  assert.equal(approved.assets[0].versions[0].status, "alternate");
  assert.deepEqual(approved.shots[0].refs[0], oldShotRef);
  assert.equal(approved.shots[0].stale, true);
});
test("rejected candidates are archived, never deleted", () => {
  let p = exampleProject();
  p = applyCommand(p, {
    type: "asset.version",
    assetId: "house",
    version: {
      id: "rejected",
      url: "https://example.com/image.png",
      label: "Not this one",
      status: "candidate",
      createdAt: new Date().toISOString(),
    },
  });
  p = applyCommand(p, {
    type: "asset.reject",
    assetId: "house",
    versionId: "rejected",
  });
  assert.equal(p.assets[0].versions.at(-1)?.status, "alternate");
  assert.equal(p.assets[0].approvedVersionId, "house-v1");
});
test("saved project data round-trips without losing accepted state or alternates", () => {
  let p = applyCommand(exampleProject(), {
    type: "take.save",
    take: proposal(),
  });
  p = applyCommand(p, {
    type: "take.pin",
    takeId: "test-take",
    beatIds: ["new-line"],
  });
  const restored = projectSchema.parse(JSON.parse(JSON.stringify(p)));
  assert.deepEqual(restored, p);
  const exported = portableExport(p);
  assert.deepEqual(exported.project.characters, p.characters);
  assert.equal(exported.assetManifest[0].approvedVersionId, "house-v1");
  assert.ok(
    JSON.stringify(exported.accepted).includes("The will is in the drawer."),
  );
  assert.ok(
    !JSON.stringify(exported.accepted).includes(
      "I already knew about the stranger.",
    ),
  );
});
test("Fountain export includes accepted writing, excludes draft scenes and unused takes", () => {
  const p = exampleProject();
  const output = fountainExport(p);
  assert.ok(output.includes(p.scenes[2].content));
  assert.ok(!output.includes(p.scenes[5].content));
  assert.ok(!output.includes(p.takes[0].beats[0].text));
  const imported = importFountain(
    "Round trip",
    `${p.scenes[0].heading}\n\n${p.scenes[0].content}\n\n${p.scenes[1].heading}\n\n${p.scenes[1].content}`,
  );
  assert.equal(imported.scenes.length, 2);
  assert.equal(imported.scenes[0].status, "accepted");
});
test("major canon revisions require a supplied reason and retain it in the log", () => {
  const p = exampleProject();
  const fact = { ...p.facts[0], text: "Ella and Margot are cousins." };
  assert.throws(
    () => applyCommand(p, { type: "fact.save", fact }),
    DomainError,
  );
  const revised = applyCommand(p, {
    type: "fact.save",
    fact,
    reason: "A deliberate revision of the family connection.",
  });
  assert.equal(
    revised.decisions.at(-1)?.reason,
    "A deliberate revision of the family connection.",
  );
  assert.ok(revised.shots.every((s) => s.stale));
});
test("retakes are new unpinned proposals and cannot overwrite their original", () => {
  const p = exampleProject();
  const clone = retake(p.takes[1]);
  assert.notEqual(clone.id, p.takes[1].id);
  assert.equal(clone.status, "proposal");
  assert.ok(clone.beats.every((b) => !b.pinned));
  assert.equal(p.takes[1].status, "alternate");
});
test("continuity warnings require explicit acknowledgement and a real reason", () => {
  const t = proposal();
  t.warnings = ["Ella has not learned about the will."];
  const p = applyCommand(exampleProject(), { type: "take.save", take: t });
  assert.throws(
    () =>
      applyCommand(p, {
        type: "take.pin",
        takeId: t.id,
        beatIds: ["new-line"],
      }),
    DomainError,
  );
  const pinned = applyCommand(p, {
    type: "take.pin",
    takeId: t.id,
    beatIds: ["new-line"],
    acknowledgeConflicts: true,
    reason: "This is the moment she learns.",
  });
  assert.equal(
    pinned.decisions.at(-1)?.reason,
    "This is the moment she learns.",
  );
});
test("shots must quote an accepted scene and preserve exact version links", () => {
  const p = exampleProject();
  assert.throws(
    () =>
      applyCommand(p, {
        type: "shot.save",
        shot: { ...p.shots[0], beatQuote: "This line does not exist." },
      }),
    DomainError,
  );
  assert.throws(
    () =>
      applyCommand(p, {
        type: "shot.save",
        shot: { ...p.shots[0], sceneId: "scene-6" },
      }),
    DomainError,
  );
});
test("Scarlet export uses the inspected bundle contract and preserves order and duration", () => {
  const p = exampleProject();
  const bundle = scarletExport(p);
  assert.equal(bundle.story.startSceneId, p.scenes[0].id);
  assert.equal(bundle.story.scenes.length, 4);
  assert.ok(Array.isArray(bundle.assets));
  assert.ok(Array.isArray(bundle.missing));
  const scene = bundle.story.scenes.find((s) => s.id === "scene-3")!;
  assert.equal(scene.dialogueBeats[0].id, "shot-1");
  assert.equal(scene.dialogueBeats[0].durationFrames, 8 * 24);
  assert.equal(scene.dialogueBeats[0].cinematic.mode, "static");
  assert.ok(!JSON.stringify(bundle).includes(p.takes[0].beats[0].text));
  assert.ok(handoffExport(p).includes("NOT canon"));
});
