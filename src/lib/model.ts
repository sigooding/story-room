import { z } from "zod";

const id = z.string().min(1).max(100);
const short = z.string().max(500);
const text = z.string().max(100000);
export const mediaUrl = z
  .string()
  .max(12000000)
  .refine(
    (v) =>
      !v ||
      /^https?:\/\//.test(v) ||
      /^\/api\/media\/[\w-]+$/.test(v) ||
      /^\/images\/[\w.-]+$/.test(v) ||
      /^data:image\/(png|jpeg|webp|gif);base64,[A-Za-z0-9+/=]+$/.test(v),
    "Use an image upload or an http(s) image URL.",
  );
export const sceneSchema = z.object({
  id,
  title: short,
  heading: short,
  content: text,
  status: z.enum(["accepted", "draft"]),
  updatedAt: z.string(),
});
export const knowledgeSchema = z.object({
  id,
  text,
  kind: z.enum(["knows", "believes"]),
  sceneId: short,
  source: short,
  beatId: short,
});
export const characterSchema = z.object({
  id,
  name: short,
  role: short,
  description: text,
  voice: text,
  objective: text,
  fear: text,
  secret: text,
  appearance: text,
  costume: text,
  image: mediaUrl,
  voiceAssignment: short,
  knowledge: z.array(knowledgeSchema).max(500),
});
export const relationshipSchema = z.object({
  id,
  fromId: id,
  toId: id,
  label: short,
  history: text,
  evolves: text,
});
export const factSchema = z.object({
  id,
  text,
  sceneId: short,
  kind: z.enum(["fact", "revelation"]),
  source: short,
});
export const threadSchema = z.object({
  id,
  text,
  status: z.enum(["open", "resolved"]),
  sceneId: short,
});
export const twistSchema = z.object({
  id,
  text,
  status: z.enum(["possibility", "sprung", "discarded"]),
  sceneId: short,
});
export const revelationSchema = z.object({
  text,
  characterIds: z.array(id),
  kind: z.enum(["knows", "believes"]),
});
export const beatSchema = z.object({
  id,
  speaker: short,
  text,
  revelation: revelationSchema.nullable(),
  pinned: z.boolean(),
});
export const takeSchema = z.object({
  id,
  sceneId: short,
  title: short,
  direction: text,
  beats: z.array(beatSchema).max(200),
  status: z.enum(["proposal", "accepted", "alternate"]),
  source: z.enum(["user", "ai"]),
  createdAt: z.string(),
  warnings: z.array(short).max(30),
});
export const versionSchema = z.object({
  id,
  url: mediaUrl,
  label: short,
  status: z.enum(["candidate", "approved", "alternate"]),
  createdAt: z.string(),
});
export const assetSchema = z.object({
  id,
  name: short,
  kind: z.enum(["character", "location", "prop", "costume", "atmosphere"]),
  notes: text,
  characterId: short,
  approvedVersionId: short,
  versions: z.array(versionSchema).max(100),
});
export const shotSchema = z.object({
  id,
  sceneId: id,
  title: short,
  beatQuote: text,
  type: short,
  movement: short,
  angle: short,
  lens: short,
  lighting: text,
  transition: short,
  duration: z.number().min(0).max(3600),
  framing: text,
  aspectRatio: short,
  imagePrompt: text,
  motionPrompt: text,
  audioNotes: text,
  refs: z.array(z.object({ assetId: id, versionId: id })).max(50),
  stale: z.boolean(),
  status: z.enum(["draft", "approved"]),
});
export const decisionSchema = z.object({
  id,
  at: z.string(),
  action: short,
  detail: text,
  reason: text.optional(),
});
export const projectSchema = z.object({
  id,
  title: z.string().min(1).max(200),
  premise: text,
  medium: z.enum(["Film", "Series", "Comic", "Audio", "Stage", "Other"]),
  genre: short,
  tone: short,
  visualStyle: short,
  cover: mediaUrl,
  example: z.boolean(),
  createdAt: z.string(),
  updatedAt: z.string(),
  scenes: z.array(sceneSchema).max(1000),
  characters: z.array(characterSchema).max(500),
  relationships: z.array(relationshipSchema).max(1000),
  facts: z.array(factSchema).max(2000),
  threads: z.array(threadSchema).max(1000),
  twists: z.array(twistSchema).max(1000),
  takes: z.array(takeSchema).max(1000),
  shots: z.array(shotSchema).max(5000),
  assets: z.array(assetSchema).max(1000),
  decisions: z.array(decisionSchema).max(10000),
});
export type Project = z.infer<typeof projectSchema>;
export type Scene = z.infer<typeof sceneSchema>;
export type Character = z.infer<typeof characterSchema>;
export type Relationship = z.infer<typeof relationshipSchema>;
export type Fact = z.infer<typeof factSchema>;
export type Thread = z.infer<typeof threadSchema>;
export type Twist = z.infer<typeof twistSchema>;
export type Take = z.infer<typeof takeSchema>;
export type Beat = z.infer<typeof beatSchema>;
export type Asset = z.infer<typeof assetSchema>;
export type AssetVersion = z.infer<typeof versionSchema>;
export type Shot = z.infer<typeof shotSchema>;
export type Knowledge = z.infer<typeof knowledgeSchema>;
export type ProjectSummary = {
  id: string;
  title: string;
  premise: string;
  medium: string;
  updatedAt: string;
  scenes: number;
  cover: string;
  example: boolean;
};
export type ProjectRecord = { project: Project; revision: number };

export const commandSchema = z.discriminatedUnion("type", [
  z.object({
    type: z.literal("settings"),
    values: projectSchema.pick({
      title: true,
      premise: true,
      medium: true,
      genre: true,
      tone: true,
      visualStyle: true,
    }),
  }),
  z.object({ type: z.literal("scene.save"), scene: sceneSchema }),
  z.object({ type: z.literal("character.save"), character: characterSchema }),
  z.object({
    type: z.literal("knowledge.add"),
    characterId: id,
    knowledge: knowledgeSchema,
  }),
  z.object({
    type: z.literal("relationship.save"),
    relationship: relationshipSchema,
  }),
  z.object({
    type: z.literal("fact.save"),
    fact: factSchema,
    reason: text.optional(),
  }),
  z.object({ type: z.literal("thread.save"), thread: threadSchema }),
  z.object({
    type: z.literal("twist.save"),
    twist: twistSchema,
    reason: text.optional(),
  }),
  z.object({ type: z.literal("take.save"), take: takeSchema }),
  z.object({
    type: z.literal("take.pin"),
    takeId: id,
    beatIds: z.array(id).min(1),
    reason: text.optional(),
    acknowledgeConflicts: z.boolean().optional(),
  }),
  z.object({ type: z.literal("take.discard"), takeId: id }),
  z.object({ type: z.literal("shot.save"), shot: shotSchema }),
  z.object({
    type: z.literal("shot.move"),
    shotId: id,
    direction: z.enum(["up", "down"]),
  }),
  z.object({ type: z.literal("asset.save"), asset: assetSchema }),
  z.object({
    type: z.literal("asset.version"),
    assetId: id,
    version: versionSchema,
  }),
  z.object({ type: z.literal("asset.approve"), assetId: id, versionId: id }),
  z.object({ type: z.literal("asset.reject"), assetId: id, versionId: id }),
]);
export type Command = z.infer<typeof commandSchema>;
export const uid = () => globalThis.crypto.randomUUID();
export const now = () => new Date().toISOString();
export const emptyCharacter = (): Character => ({
  id: uid(),
  name: "",
  role: "",
  description: "",
  voice: "",
  objective: "",
  fear: "",
  secret: "",
  appearance: "",
  costume: "",
  image: "",
  voiceAssignment: "",
  knowledge: [],
});
export const emptyShot = (sceneId: string): Shot => ({
  id: uid(),
  sceneId,
  title: "",
  beatQuote: "",
  type: "Medium",
  movement: "Static",
  angle: "Eye level",
  lens: "50mm",
  lighting: "Natural light",
  transition: "Cut",
  duration: 5,
  framing: "",
  aspectRatio: "16:9",
  imagePrompt: "",
  motionPrompt: "",
  audioNotes: "",
  refs: [],
  stale: false,
  status: "draft",
});
