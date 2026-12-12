import { getStoryProvider } from "@/lib/provider";
export const dynamic = "force-dynamic";
export async function GET() {
  const provider = getStoryProvider();
  return Response.json({
    connected: !!provider,
    name: provider?.name || "Manual mode",
    model: provider ? process.env.ANTHROPIC_MODEL || "claude-sonnet-4-6" : null,
    imageGeneration: false,
    audioGeneration: false,
  });
}
