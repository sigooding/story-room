import { test } from "node:test";
import assert from "node:assert/strict";
import { applyCommand } from "../src/lib/domain";
import { exampleProject } from "../src/lib/seed";
import { scarletExport, shotPrompt } from "../src/lib/exports";

test("Scarlet's documented traversal reaches every accepted scene and planned shot", () => {
  const project = exampleProject();
  const { story } = scarletExport(project);
  const visited: string[] = [];
  let next: string | undefined = story.startSceneId;
  let frameCount = 0;
  while (next && !visited.includes(next)) {
    const scene = story.scenes.find((s) => s.id === next);
    assert.ok(scene, "No dangling target scene IDs");
    visited.push(scene.id);
    frameCount += scene.dialogueBeats.length;
    next = scene.autoAdvanceTargetSceneId;
  }
  assert.deepEqual(
    visited,
    project.scenes.filter((s) => s.status === "accepted").map((s) => s.id),
  );
  assert.equal(frameCount, project.shots.length);
});

test("unillustrated Scarlet shots are gaps, not accidentally carried images", () => {
  const project = exampleProject();
  project.shots[0].refs = [];
  const bundle = scarletExport(project);
  const beat = bundle.story.scenes.find((s) => s.id === "scene-3")!
    .dialogueBeats[0];
  assert.equal(beat.gap, true);
  assert.equal(beat.background, undefined);
});

test("audio, stage, and comic manifests omit irrelevant film production fields", () => {
  const p = exampleProject();
  p.characters[0].voiceAssignment = "Performer A · low, measured";
  p.medium = "Audio";
  const audio = shotPrompt(p, p.shots[0]);
  assert.ok(!("camera" in audio));
  assert.ok(!("imagePrompt" in audio));
  assert.ok(!("motionPrompt" in audio));
  assert.ok(!("aspectRatio" in audio));
  assert.equal(audio.voices[0].character, "Ella Bennett");
  p.medium = "Stage";
  const stage = shotPrompt(p, p.shots[0]);
  assert.ok("blocking" in stage);
  assert.ok(!("camera" in stage));
  assert.ok(!("imagePrompt" in stage));
  p.medium = "Comic";
  const comic = shotPrompt(p, p.shots[0]);
  assert.ok("imagePrompt" in comic);
  assert.ok(!("durationSeconds" in comic));
  assert.ok(!("camera" in comic));
});

test("a medium or visual-style change flags saved production work without rewriting it", () => {
  const p = exampleProject();
  const next = applyCommand(p, {
    type: "settings",
    values: {
      title: p.title,
      premise: p.premise,
      medium: "Audio",
      genre: p.genre,
      tone: p.tone,
      visualStyle: p.visualStyle,
    },
  });
  assert.ok(next.shots.every((s) => s.stale));
  assert.equal(next.shots[0].title, p.shots[0].title);
  assert.deepEqual(next.shots[0].refs, p.shots[0].refs);
});

test("a canon revision records both versions and only the reason supplied by the user", () => {
  const p = exampleProject();
  const old = p.facts[0];
  const text = "Ella and Margot grew up as cousins.";
  const next = applyCommand(p, {
    type: "fact.save",
    fact: { ...old, text },
    reason: "Changing the family connection deliberately.",
  });
  const decision = next.decisions.at(-1)!;
  assert.ok(decision.detail.includes(old.text));
  assert.ok(decision.detail.includes(text));
  assert.equal(decision.reason, "Changing the family connection deliberately.");
});
