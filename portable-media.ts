import { db } from "@/db";
import { media } from "@/db/schema";
import { eq } from "drizzle-orm";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import type { Project } from "./model";

export async function embedProjectMedia(project: Project): Promise<Project> {
  const p = structuredClone(project);
  const cache = new Map<string, string>();
  async function embed(url: string): Promise<string> {
    if (cache.has(url)) return cache.get(url)!;
    let result = url;
    if (/^\/api\/media\/[\w-]+$/.test(url)) {
      const [row] = await db
        .select()
        .from(media)
        .where(eq(media.id, url.split("/").pop()!))
        .limit(1);
      if (!row)
        throw new Error(
          "An uploaded reference is missing. Export was stopped rather than omitting it.",
        );
      result = `data:${row.mimeType};base64,${row.data}`;
    } else if (/^\/images\/[\w.-]+$/.test(url)) {
      const bytes = await readFile(join(process.cwd(), "public", url));
      const ext = url.split(".").pop();
      result = `data:image/${ext === "jpg" ? "jpeg" : ext};base64,${bytes.toString("base64")}`;
    }
    cache.set(url, result);
    return result;
  }
  p.cover = await embed(p.cover);
  for (const character of p.characters)
    character.image = await embed(character.image);
  for (const asset of p.assets)
    for (const version of asset.versions)
      version.url = await embed(version.url);
  return p;
}
