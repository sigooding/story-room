import { db } from "@/db";
import { media } from "@/db/schema";
import { eq } from "drizzle-orm";
import { apiError } from "@/lib/http";
export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  try {
    const [row] = await db
      .select()
      .from(media)
      .where(eq(media.id, (await params).id))
      .limit(1);
    if (!row) return new Response("Image not found", { status: 404 });
    return new Response(Buffer.from(row.data, "base64"), {
      headers: {
        "Content-Type": row.mimeType,
        "Cache-Control": "public, max-age=31536000, immutable",
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "default-src 'none'",
      },
    });
  } catch (e) {
    return apiError(e);
  }
}
