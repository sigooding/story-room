import { getProject } from "@/lib/repository";
import { embedProjectMedia } from "@/lib/portable-media";
import {
  fountainExport,
  portableExport,
  handoffExport,
  scarletExport,
} from "@/lib/exports";
import { apiError } from "@/lib/http";
import { DomainError } from "@/lib/domain";

export async function GET(
  request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  try {
    const record = await getProject((await params).id);
    if (!record)
      return Response.json({ error: "Project not found." }, { status: 404 });
    const format =
      new URL(request.url).searchParams.get("format") || "portable";
    const p = record.project;
    let content: string;
    let extension: string;
    let mime = "application/json";
    if (format === "fountain") {
      content = fountainExport(p);
      extension = "fountain";
      mime = "text/plain; charset=utf-8";
    } else if (format === "handoff") {
      content = handoffExport(p);
      extension = "handoff.md";
      mime = "text/markdown; charset=utf-8";
    } else if (format === "portable") {
      content = JSON.stringify(
        portableExport(await embedProjectMedia(p)),
        null,
        2,
      );
      extension = "storyroom.json";
    } else if (format === "scarlet") {
      if (
        !["Film", "Series"].includes(p.medium) ||
        !p.scenes.some((s) => s.status === "accepted")
      )
        throw new DomainError(
          "Scarlet needs a film or series project with an accepted scene.",
        );
      content = JSON.stringify(
        scarletExport(await embedProjectMedia(p)),
        null,
        2,
      );
      extension = "reel.json";
    } else throw new DomainError("Unknown export format.");
    const filename = `${
      p.title
        .replace(/[^a-z0-9 -]/gi, "")
        .trim()
        .replace(/\s+/g, "-")
        .toLowerCase() || "story"
    }.${extension}`;
    return new Response(content, {
      headers: {
        "Content-Type": mime,
        "Content-Disposition": `attachment; filename="${filename}"`,
        "Cache-Control": "no-store",
      },
    });
  } catch (e) {
    return apiError(e);
  }
}
