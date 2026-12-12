import { StoryRoom } from "@/components/story-room";
import { getProject, listProjects } from "@/lib/repository";

export const dynamic = "force-dynamic";
export default async function HomePage({
  searchParams,
}: {
  searchParams: Promise<{ project?: string }>;
}) {
  const projects = await listProjects();
  const query = await searchParams;
  const record =
    (await getProject(query.project || "story-room-example")) ||
    (await getProject("story-room-example"));
  if (!record) throw new Error("The example workspace could not be loaded.");
  return (
    <StoryRoom
      initialRecord={record}
      initialProjects={projects}
      providerConnected={!!process.env.ANTHROPIC_API_KEY}
    />
  );
}
