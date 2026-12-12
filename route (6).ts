import { z } from "zod";
import { apiError, checkMutation } from "@/lib/http";
import { createProject, listProjects } from "@/lib/repository";
import { blankProject, importFountain } from "@/lib/seed";
import { projectSchema, now, uid } from "@/lib/model";

export const dynamic = "force-dynamic";
export async function GET() {
  try {
    return Response.json({ projects: await listProjects() });
  } catch (e) {
    return apiError(e);
  }
}
export async function POST(request: Request) {
  try {
    checkMutation(request);
    const body = z
      .object({
        title: z.string().trim().min(1).max(200),
        premise: z.string().max(100000).optional(),
        script: z.string().max(500000).optional(),
        project: projectSchema.optional(),
      })
      .parse(await request.json());
    const project = body.project
      ? {
          ...body.project,
          id: uid(),
          title: body.title,
          example: false,
          createdAt: now(),
          updatedAt: now(),
        }
      : body.script?.trim()
        ? importFountain(body.title, body.script)
        : blankProject(body.title, body.premise);
    return Response.json(await createProject(project), { status: 201 });
  } catch (e) {
    return apiError(e);
  }
}
