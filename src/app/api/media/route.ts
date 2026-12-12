import { db } from "@/db";
import { media } from "@/db/schema";
import { uid } from "@/lib/model";
import { apiError, checkMutation } from "@/lib/http";
import { DomainError } from "@/lib/domain";

export async function POST(request: Request) {
  try {
    checkMutation(request);
    if (Number(request.headers.get("content-length") || 0) > 6 * 1024 * 1024)
      throw new DomainError("Images must be smaller than 5 MB.");
    const data = await request.formData();
    const file = data.get("file");
    if (!(file instanceof File)) throw new DomainError("Choose an image file.");
    if (file.size > 5 * 1024 * 1024 || file.size === 0)
      throw new DomainError("Choose an image between 1 byte and 5 MB.");
    const buffer = Buffer.from(await file.arrayBuffer());
    const isPng = buffer
      .subarray(0, 8)
      .equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]));
    const isJpeg = buffer[0] === 255 && buffer[1] === 216 && buffer[2] === 255;
    const isWebp =
      buffer.toString("ascii", 0, 4) === "RIFF" &&
      buffer.toString("ascii", 8, 12) === "WEBP";
    const isGif = ["GIF87a", "GIF89a"].includes(buffer.toString("ascii", 0, 6));
    const mime = isPng
      ? "image/png"
      : isJpeg
        ? "image/jpeg"
        : isWebp
          ? "image/webp"
          : isGif
            ? "image/gif"
            : null;
    if (!mime)
      throw new DomainError(
        "Upload a valid PNG, JPEG, WebP, or GIF. SVG is not supported.",
      );
    const id = uid();
    await db
      .insert(media)
      .values({
        id,
        name: file.name.slice(0, 200),
        mimeType: mime,
        data: buffer.toString("base64"),
      });
    return Response.json(
      { id, url: `/api/media/${id}`, name: file.name },
      { status: 201 },
    );
  } catch (e) {
    return apiError(e);
  }
}
