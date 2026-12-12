import { ZodError } from "zod";
import { DomainError } from "./domain";
import { ConflictError } from "./repository";

export function checkMutation(request: Request) {
  if (request.headers.get("sec-fetch-site") === "cross-site")
    throw new DomainError("Cross-site mutations are not allowed.");
  const origin = request.headers.get("origin");
  const host =
    request.headers.get("x-forwarded-host") || request.headers.get("host");
  if (origin && host && new URL(origin).host !== host.split(",")[0].trim())
    throw new DomainError("The request origin does not match this workspace.");
}
export function apiError(error: unknown) {
  if (error instanceof ZodError)
    return Response.json(
      {
        error: error.issues
          .map((i) => `${i.path.join(".")}: ${i.message}`)
          .slice(0, 4)
          .join(" · "),
      },
      { status: 400 },
    );
  if (error instanceof ConflictError)
    return Response.json({ error: error.message }, { status: 409 });
  if (error instanceof DomainError)
    return Response.json({ error: error.message }, { status: 400 });
  console.error(
    "Story Room server error:",
    error instanceof Error ? error.message : "Unknown error",
  );
  return Response.json(
    {
      error:
        "This action could not be completed. Your previously saved work is safe. Please try again.",
    },
    { status: 500 },
  );
}
