import { z } from "zod";
import { getProject, saveCommands } from "@/lib/repository";
import { commandSchema } from "@/lib/model";
import { apiError, checkMutation } from "@/lib/http";

type Context = { params: Promise<{ id: string }> };
export async function GET(_request: Request, { params }: Context) {
  try {
    const record = await getProject((await params).id);
    return record
      ? Response.json(record)
      : Response.json({ error: "Project not found." }, { status: 404 });
  } catch (e) {
    return apiError(e);
  }
}
export async function PATCH(request: Request, { params }: Context) {
  try {
    checkMutation(request);
    const body = z
      .object({ revision: z.number().int().positive(), command: commandSchema })
      .parse(await request.json());
    return Response.json(
      await saveCommands((await params).id, body.revision, [body.command]),
    );
  } catch (e) {
    return apiError(e);
  }
}
