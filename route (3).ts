import { assistanceSchema, getStoryProvider } from "@/lib/provider";
import { getProject, saveCommands, ConflictError } from "@/lib/repository";
import { checkMutation, apiError } from "@/lib/http";

export const maxDuration = 120;
export async function POST(
  request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  try {
    checkMutation(request);
    const provider = getStoryProvider();
    if (!provider)
      return Response.json(
        {
          error:
            "Claude is not connected. Add ANTHROPIC_API_KEY to the server environment. You can still write and compare takes manually.",
        },
        { status: 503 },
      );
    const input = assistanceSchema.parse(await request.json());
    const { id } = await params;
    const record = await getProject(id);
    if (!record)
      return Response.json({ error: "Project not found." }, { status: 404 });
    if (record.revision !== input.revision)
      throw new ConflictError(
        "Your project changed in another tab. Reload before generating.",
      );
    const takes = await provider.propose(record.project, input, request.signal);
    if (request.signal.aborted)
      return Response.json(
        { error: "Generation held. No proposals saved." },
        { status: 499 },
      );
    const saved = await saveCommands(
      id,
      input.revision,
      takes.map((take) => ({ type: "take.save", take })),
    );
    return Response.json({ ...saved, takeIds: takes.map((t) => t.id) });
  } catch (e) {
    return apiError(e);
  }
}
