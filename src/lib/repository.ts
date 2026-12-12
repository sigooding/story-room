import { db } from "@/db";
import { projects } from "@/db/schema";
import { and, desc, eq } from "drizzle-orm";
import { applyCommand } from "./domain";
import {
  type Command,
  type Project,
  type ProjectRecord,
  type ProjectSummary,
  projectSchema,
} from "./model";
import { exampleProject } from "./seed";

export class ConflictError extends Error {}
export async function ensureExample() {
  const example = exampleProject();
  await db
    .insert(projects)
    .values({ id: example.id, document: example })
    .onConflictDoNothing();
}
export async function listProjects(): Promise<ProjectSummary[]> {
  await ensureExample();
  const rows = await db
    .select({ document: projects.document })
    .from(projects)
    .orderBy(desc(projects.updatedAt));
  return rows.map(({ document: p }) => ({
    id: p.id,
    title: p.title,
    premise: p.premise,
    medium: p.medium,
    updatedAt: p.updatedAt,
    scenes: p.scenes.length,
    cover: p.cover,
    example: p.example,
  }));
}
export async function getProject(id: string): Promise<ProjectRecord | null> {
  const [row] = await db
    .select()
    .from(projects)
    .where(eq(projects.id, id))
    .limit(1);
  return row ? { project: row.document, revision: row.revision } : null;
}
export async function createProject(project: Project): Promise<ProjectRecord> {
  project = projectSchema.parse(project);
  await db.insert(projects).values({ id: project.id, document: project });
  return { project, revision: 1 };
}
export async function saveCommands(
  id: string,
  revision: number,
  commands: Command[],
): Promise<ProjectRecord> {
  const record = await getProject(id);
  if (!record) throw new Error("Project not found.");
  if (record.revision !== revision)
    throw new ConflictError(
      "This project changed in another tab. Reload the latest saved version before trying again. Your open editor has not been overwritten.",
    );
  const project = commands.reduce(applyCommand, record.project);
  const [row] = await db
    .update(projects)
    .set({ document: project, revision: revision + 1, updatedAt: new Date() })
    .where(and(eq(projects.id, id), eq(projects.revision, revision)))
    .returning();
  if (!row)
    throw new ConflictError(
      "Another save arrived first. Reload the project and retry; no saved work was overwritten.",
    );
  return { project: row.document, revision: row.revision };
}
