import assert from "node:assert/strict";
import { eq, inArray } from "drizzle-orm";
import { db, pool } from "../src/db";
import { media, projects } from "../src/db/schema";
import {
  type ProjectRecord,
  type Command,
  type Take,
  type Asset,
  emptyCharacter,
  emptyShot,
  now,
  uid,
} from "../src/lib/model";

const base = process.env.STORY_ROOM_TEST_URL || "http://localhost:3000";
const png = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=",
  "base64",
);
async function main() {
  let record: ProjectRecord | null = null;
  const uploaded: string[] = [];
  const importedIds: string[] = [];
  async function json(path: string, init?: RequestInit) {
    const res = await fetch(base + path, init);
    const data = await res.json();
    assert.ok(res.ok, `${path}: ${res.status} ${JSON.stringify(data)}`);
    return data;
  }
  async function mutate(command: Command) {
    record = await json(`/api/projects/${record!.project.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ revision: record!.revision, command }),
    });
    return record!;
  }
  try {
    record = await json("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: `Workflow test ${Date.now()}`,
        premise: "Two travelers wait for the last train.",
      }),
    });
    const projectId = record!.project.id;
    const sceneId = uid();
    await mutate({
      type: "scene.save",
      scene: {
        id: sceneId,
        title: "The platform",
        heading: "EXT. STATION — NIGHT",
        content:
          "Rain gathers on the empty platform.\n\nJUNE\nYou kept the ticket.",
        status: "accepted",
        updatedAt: now(),
      },
    });
    const june = {
      ...emptyCharacter(),
      name: "June",
      role: "Protagonist",
      voice: "Direct, but gentle.",
    };
    const kit = {
      ...emptyCharacter(),
      name: "Kit",
      role: "Supporting character",
    };
    await mutate({ type: "character.save", character: june });
    await mutate({ type: "character.save", character: kit });
    await mutate({
      type: "relationship.save",
      relationship: {
        id: uid(),
        fromId: june.id,
        toId: kit.id,
        label: "Old friends",
        history: "They last met at this station.",
        evolves: "They learn to trust each other again.",
      },
    });
    const take: Take = {
      id: uid(),
      sceneId,
      title: "An answer",
      direction: "Manual dialogue test",
      source: "user",
      status: "proposal",
      warnings: [],
      createdAt: now(),
      beats: [
        {
          id: uid(),
          speaker: "Kit",
          text: "It was always a return ticket.",
          pinned: false,
          revelation: {
            text: "Kit bought a return ticket.",
            characterIds: [june.id],
            kind: "knows",
          },
        },
      ],
    };
    await mutate({ type: "take.save", take });
    const preDiscardFacts = structuredClone(record!.project.facts);
    const preDiscardKnowledge = structuredClone(record!.project.characters);
    await mutate({ type: "take.discard", takeId: take.id });
    assert.deepEqual(record!.project.facts, preDiscardFacts);
    assert.deepEqual(record!.project.characters, preDiscardKnowledge);
    const keep = {
      ...take,
      id: uid(),
      title: "The version we keep",
      beats: take.beats.map((b) => ({ ...b, id: uid() })),
    };
    await mutate({ type: "take.save", take: keep });
    await mutate({
      type: "take.pin",
      takeId: keep.id,
      beatIds: keep.beats.map((b) => b.id),
    });
    assert.equal(record!.project.facts.length, 1);
    assert.equal(
      record!.project.characters.find((c) => c.id === june.id)!.knowledge
        .length,
      1,
    );
    assert.ok(record!.project.scenes[0].content.includes(keep.beats[0].text));
    await mutate({
      type: "twist.save",
      twist: {
        id: uid(),
        text: "The station exists outside time.",
        sceneId,
        status: "possibility",
      },
    });
    assert.equal(record!.project.facts.length, 1);
    async function upload(name: string) {
      const form = new FormData();
      form.append("file", new Blob([png], { type: "image/png" }), name);
      const upload = await json("/api/media", { method: "POST", body: form });
      uploaded.push(upload.id);
      const fetched = await fetch(base + upload.url);
      assert.equal(fetched.status, 200);
      assert.equal(fetched.headers.get("content-type"), "image/png");
      return upload.url as string;
    }
    const url = await upload("platform.png");
    const versionId = uid();
    const asset: Asset = {
      id: uid(),
      name: "The platform",
      kind: "location",
      notes: "Wet pavement, late blue light.",
      characterId: "",
      approvedVersionId: versionId,
      versions: [
        {
          id: versionId,
          url,
          label: "Original",
          status: "approved",
          createdAt: now(),
        },
      ],
    };
    await mutate({ type: "asset.save", asset });
    const shot = {
      ...emptyShot(sceneId),
      title: "A ticket home",
      beatQuote: keep.beats[0].text,
      status: "approved" as const,
      refs: [{ assetId: asset.id, versionId }],
    };
    await mutate({ type: "shot.save", shot });
    const nextUrl = await upload("platform-retake.png");
    const nextVersionId = uid();
    await mutate({
      type: "asset.version",
      assetId: asset.id,
      version: {
        id: nextVersionId,
        url: nextUrl,
        label: "Retake",
        status: "candidate",
        createdAt: now(),
      },
    });
    assert.equal(record!.project.assets[0].approvedVersionId, versionId);
    await mutate({
      type: "asset.approve",
      assetId: asset.id,
      versionId: nextVersionId,
    });
    assert.equal(record!.project.assets[0].versions.length, 2);
    assert.equal(record!.project.assets[0].versions[0].status, "alternate");
    assert.equal(record!.project.shots[0].refs[0].versionId, versionId);
    assert.equal(record!.project.shots[0].stale, true);
    const reopened: ProjectRecord = await json(`/api/projects/${projectId}`);
    assert.deepEqual(reopened, record);
    const staleResponse = await fetch(`${base}/api/projects/${projectId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        revision: 1,
        command: { type: "scene.save", scene: record!.project.scenes[0] },
      }),
    });
    assert.equal(staleResponse.status, 409);
    const bundle = await json(
      `/api/projects/${projectId}/export?format=portable`,
    );
    assert.equal(bundle.format, "story-room");
    assert.ok(
      bundle.project.assets[0].versions[0].url.startsWith(
        "data:image/png;base64,",
      ),
    );
    assert.equal(bundle.project.assets[0].versions.length, 2);
    assert.ok(
      !JSON.stringify(bundle.accepted).includes(
        "The station exists outside time.",
      ),
    );
    assert.equal(bundle.accepted.characters[0].knowledge.length, 1);
    const restored: ProjectRecord = await json("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: "Restored workflow fixture",
        project: bundle.project,
      }),
    });
    importedIds.push(restored.project.id);
    assert.equal(restored.project.shots[0].refs[0].versionId, versionId);
    assert.equal(restored.project.characters[0].knowledge.length, 1);
    const fountain = await (
      await fetch(`${base}/api/projects/${projectId}/export?format=fountain`)
    ).text();
    assert.ok(fountain.includes(keep.beats[0].text));
    const scarlet = await json(
      `/api/projects/${projectId}/export?format=scarlet`,
    );
    assert.equal(scarlet.story.startSceneId, sceneId);
    assert.equal(scarlet.story.scenes[0].dialogueBeats[0].durationFrames, 120);
    assert.equal(scarlet.assets[0].id, versionId);
    const provider = await json("/api/provider");
    if (!provider.connected) {
      const response = await fetch(`${base}/api/projects/${projectId}/assist`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          revision: record!.revision,
          sceneId,
          direction: "Continue",
          openingLine: "Hello.",
          speaker: "June",
          mode: "choices",
        }),
      });
      assert.equal(response.status, 503);
    }
    console.log(
      "PASS: create → scene → characters → relationship → discarded/accepted revelation → shot → image version → reopen → portable restore / Fountain / Scarlet export.",
    );
    console.log(
      "PASS: optimistic concurrency, immutable reference versions, unsprung-twist isolation, and honest unconfigured-provider response.",
    );
  } finally {
    const ids = [...importedIds, ...(record ? [record.project.id] : [])];
    if (ids.length) await db.delete(projects).where(inArray(projects.id, ids));
    if (uploaded.length)
      await db.delete(media).where(inArray(media.id, uploaded));
    await pool.end();
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
