import { z } from "zod";
import { acceptedContext, DomainError } from "./domain";
import { type Project, type Take, now, uid } from "./model";

export const assistanceSchema = z.object({
  revision: z.number().int().positive(),
  sceneId: z.string().max(100),
  direction: z.string().max(10000),
  openingLine: z.string().max(10000).default(""),
  speaker: z.string().max(200).default("Director"),
  mode: z.enum(["beat", "choices", "run"]).default("choices"),
  activeTakeId: z.string().max(100).optional(),
});
export type AssistanceRequest = z.infer<typeof assistanceSchema>;
const replySchema = z.object({
  options: z
    .array(
      z.object({
        title: z.string().max(500),
        beats: z
          .array(
            z.object({
              speaker: z.string().max(500),
              text: z.string().max(20000),
              revelation: z
                .object({
                  text: z.string().max(10000),
                  characterIds: z.array(z.string()),
                  kind: z.enum(["knows", "believes"]),
                })
                .nullable(),
            }),
          )
          .min(1)
          .max(30),
        warnings: z.array(z.string().max(500)).max(20),
      }),
    )
    .min(1)
    .max(4),
});
export interface StoryProvider {
  name: string;
  propose(
    project: Project,
    input: AssistanceRequest,
    signal?: AbortSignal,
  ): Promise<Take[]>;
}
const jsonSchema = {
  type: "object",
  additionalProperties: false,
  required: ["options"],
  properties: {
    options: {
      type: "array",
      items: {
        type: "object",
        additionalProperties: false,
        required: ["title", "beats", "warnings"],
        properties: {
          title: { type: "string" },
          warnings: { type: "array", items: { type: "string" } },
          beats: {
            type: "array",
            items: {
              type: "object",
              additionalProperties: false,
              required: ["speaker", "text", "revelation"],
              properties: {
                speaker: { type: "string" },
                text: { type: "string" },
                revelation: {
                  anyOf: [
                    { type: "null" },
                    {
                      type: "object",
                      additionalProperties: false,
                      required: ["text", "characterIds", "kind"],
                      properties: {
                        text: { type: "string" },
                        characterIds: {
                          type: "array",
                          items: { type: "string" },
                        },
                        kind: { type: "string", enum: ["knows", "believes"] },
                      },
                    },
                  ],
                },
              },
            },
          },
        },
      },
    },
  },
};
export class AnthropicProvider implements StoryProvider {
  name = "Claude";
  async propose(
    project: Project,
    input: AssistanceRequest,
    signal?: AbortSignal,
  ): Promise<Take[]> {
    const scene = project.scenes.find((s) => s.id === input.sceneId);
    if (!scene) throw new DomainError("Choose a saved scene first.");
    const activeTake = project.takes.find(
      (t) => t.id === input.activeTakeId && t.status === "proposal",
    );
    const system = `You are a story-development partner inside Story Room. The user directs; you offer possibilities. Saved accepted state is authoritative. Never rewrite accepted text. Return only NEW proposed beats, not the already-written opening line. Never treat a belief as a fact. Draft-scene input and the active take are exploration, not canon. Exclude any unsprung twist or alternate; they are intentionally absent. Characters know only their own accepted knowledge, not each other's secrets. Flag likely contradictions in warnings instead of fixing continuity silently; include warnings if an opening line or requested direction contradicts saved state. A revelation describes only information actually disclosed by the proposed beat; characterIds must be exact IDs of characters who learn it. A character's mistaken inference uses believes. Use speaker Action for staging, otherwise the character's name. The user may direct a tone change, jump cut, viewpoint, injected knowledge, or twist; these are proposals until pinned. ${input.mode === "choices" ? "Offer exactly 3 or 4 genuinely different story-specific replies/paths. Each option is one short beat or a short exchange, not cosmetic variations." : input.mode === "run" ? "Offer one take of 4–8 new beats. Do not wrap up the whole story." : "Offer one take of exactly one new beat."} Respond with the requested JSON structure. Do not claim any output has been accepted.`;
    const response = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      signal: signal
        ? AbortSignal.any([signal, AbortSignal.timeout(90000)])
        : AbortSignal.timeout(90000),
      headers: {
        "Content-Type": "application/json",
        "x-api-key": process.env.ANTHROPIC_API_KEY!,
        "anthropic-version": "2023-06-01",
      },
      body: JSON.stringify({
        model: process.env.ANTHROPIC_MODEL || "claude-sonnet-4-6",
        max_tokens: 4096,
        system,
        output_config: { format: { type: "json_schema", schema: jsonSchema } },
        messages: [
          {
            role: "user",
            content: JSON.stringify({
              acceptedState: acceptedContext(project),
              currentScene: scene,
              activeTakeDraft: activeTake || null,
              userDirection: input.direction,
              openingLine: input.openingLine,
              userPlays: input.speaker,
            }),
          },
        ],
      }),
    });
    if (!response.ok)
      throw new DomainError(
        response.status === 401
          ? "Claude rejected the API key. Check the server’s ANTHROPIC_API_KEY."
          : response.status === 429
            ? "Claude is rate-limiting requests. Please wait a moment and try again."
            : `Claude could not complete this request (HTTP ${response.status}). No story state was changed.`,
      );
    const payload = await response.json();
    if (payload.stop_reason === "max_tokens")
      throw new DomainError(
        "Claude’s reply was cut short. Try a shorter direction; nothing has been accepted.",
      );
    const content = (payload.content as { type: string; text?: string }[])
      .filter((b) => b.type === "text")
      .map((b) => b.text || "")
      .join("\n");
    let parsed: z.infer<typeof replySchema>;
    try {
      parsed = replySchema.parse(JSON.parse(content));
    } catch {
      throw new DomainError(
        "Claude returned an invalid proposal. Please retry; no saved material was changed.",
      );
    }
    if (input.mode === "choices" && parsed.options.length < 3)
      throw new DomainError(
        "Claude returned too few distinct options. Please retry.",
      );
    return parsed.options.map((option) => ({
      id: uid(),
      sceneId: scene.id,
      title: option.title,
      direction: input.direction,
      source: "ai",
      status: "proposal",
      createdAt: now(),
      warnings: option.warnings,
      beats: [
        ...(input.openingLine.trim()
          ? [
              {
                id: uid(),
                speaker:
                  input.speaker === "Director" ? "Action" : input.speaker,
                text: input.openingLine.trim(),
                revelation: null,
                pinned: false,
              },
            ]
          : []),
        ...option.beats.map((b) => ({ ...b, id: uid(), pinned: false })),
      ],
    }));
  }
}
export function getStoryProvider(): StoryProvider | null {
  return process.env.ANTHROPIC_API_KEY ? new AnthropicProvider() : null;
}
