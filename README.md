# Story Room

A persistent, manual-first story development and pre-production workspace. Not a wizard and not a chat transcript. Write a scene, develop a character, test a line, approve a reference, or build a shot—then reopen the same saved world.

## Stack and local setup

The repository began as a minimal Next.js / PostgreSQL starter. Story Room reuses **Next.js 16 App Router, React 19, TypeScript, PostgreSQL, Drizzle, and Tailwind 4**. The interface uses local DM Sans / Lora fonts, Lucide icons, and custom responsive CSS. Zod validates project documents, commands, and provider output.

1. Install dependencies: `npm install`.
2. Run PostgreSQL and create an `app_db` database.
3. Copy `.env.example` to `.env` and set `DATABASE_URL` for your database. Anthropic credentials are optional.
4. Apply the schema: `npx drizzle-kit push`. The supplied `drizzle.config.json` targets the sandbox's local database; adjust its database URL for a different local installation.
5. Run `npm run dev`, then open `http://localhost:3000`.

Production: `npm run build`, followed by `npm run start` in your own deployment. In the managed sandbox use the platform's build-and-start lifecycle, not a separate background development server.

The application creates one clearly labeled, fully editable example project, **The things we leave**, on first use. Example text is authored starter content—not presented as a live AI response. Create an empty project from All projects or the project selector. No setup questionnaire is required.

## A complete working path

1. Create a project, paste writing, import a `.fountain` / `.txt` script, or restore a Story Room portable JSON export.
2. Add or edit a scene. User writing/imported scripts are accepted by default, with an explicit draft option. The screenplay editor saves explicitly (also Ctrl/Cmd+S while focused). Unsaved edits are indicated and navigation is guarded.
3. Add characters and optional voice, objective, fear, secret, appearance, costume, portrait, and audio-voice assignment notes. Add personal relationships independently of narrative roles.
4. Start a line in the Directing Room. Write a manual reply or, when Claude is configured, ask for 3–4 distinct reply options, a single beat, or a longer 4–8-beat run.
5. Retake into a fresh draft; compare two saved takes. Pin one beat or all remaining beats. Set the rest aside as an alternate. Nothing overwrites the accepted script: pinned text is appended.
6. Add a shot, panel, sound cue, or blocking cue linked to an **exact quote in an accepted scene**. Reorder cards with the arrow controls. Edit applicable production details and prompts.
7. Upload references for characters, locations, props, costumes, or atmosphere. Upload additional candidates, approve a version, or set a candidate aside. Attach an exact version to a production card.
8. Switch projects, close the tab, or reopen a project URL. Project documents and uploaded files are in PostgreSQL, not chat memory or browser-only storage.
9. Export the complete project, an accepted-only Fountain script, a deterministic handoff summary, or the limited source-verified Scarlet storyboard format.

## Persistence and continuity architecture

- `src/db/schema.ts`: `story_projects` stores a typed JSONB project aggregate, a revision, and timestamps. `story_media` stores immutable uploaded image bytes as base64, MIME type, and file metadata. This is a deliberate simple single-user vertical slice; object storage and normalized tables can be introduced if asset volumes or collaboration justify them.
- `src/lib/model.ts`: bounded Zod schemas and a discriminated command union.
- `src/lib/domain.ts`: pure, immutable command reducer. All editing routes use it; individual mutations are not arbitrary document replacements.
- `src/lib/repository.ts`: Drizzle only. A revision-checked, atomic compare-and-swap update prevents stale tabs from overwriting a newer save. On a conflict the app reports the issue, retains the open editor, and asks the user to reload before retrying.
- `src/lib/provider.ts`: replaceable `StoryProvider` interface and a real server-only Anthropic Messages adapter.
- `src/lib/exports.ts`: pure export functions and provider-neutral production manifests.
- `src/app/api`: validated routes for projects, commands, proposals, media, exports, and health.

### Rules enforced in code

- New takes are unpinned proposals. A retake has a fresh ID. Old takes cannot be silently overwritten.
- Pinning selected beats appends only those beats and commits only their explicitly attached revelations. Knowledge records the character, source, scene, beat, and whether it is knowledge or belief.
- Discarding a take does not update canon or character knowledge. Previously pinned beats remain accepted when the rest of a take is set aside.
- Character beliefs never automatically enter objective facts.
- Unsprung and discarded twists are absent from accepted context. Deliberately springing a twist creates a fact; revising a sprung twist requires a user-supplied reason.
- Accepted-fact text revisions require a reason. The app never invents one. Decisions, source links, and timestamps are recorded.
- Model-reported continuity warnings require explicit acknowledgement and a reason before pinning. Semantic/manual contradiction detection is not claimed to be exhaustive.
- Reference versions are immutable. New uploads are candidates; approval archives the previous approved version rather than deleting it. Rejected candidates are retained as alternates.
- Shots retain exact image-version references. Script/canon/reference changes mark affected cards stale; nothing is regenerated automatically. Canon changes conservatively flag all shots for review.

## AI: real, optional, and replaceable

Set `ANTHROPIC_API_KEY` in the **server environment** and restart. Optionally set `ANTHROPIC_MODEL` (default: `claude-sonnet-4-6`). The key is never stored in the project, committed to source, or exposed in the browser.

The adapter uses the documented `POST https://api.anthropic.com/v1/messages`, `x-api-key`, `anthropic-version: 2023-06-01`, and structured JSON output via `output_config.format`. It loads the saved accepted state before generation, includes only the explicitly active proposal as draft context, validates the result, and persists output as proposals through the same revision checks. Discarded takes and unsprung twists are excluded. The director can give a wholly different direction, tone, viewpoint, jump cut, injected knowledge, or twist in free text. Hold aborts the pending client request; a request that already completed may still have saved a proposal, never canon.

Documentation inspected:

- https://platform.claude.com/docs/en/api/messages/create
- https://platform.claude.com/docs/en/build-with-claude/structured-outputs

This is the official **Anthropic Messages API**, not an invented “Claude Code API” or a claim that a Claude Code subscription authenticates API requests. A different deployment/Claude Code gateway can implement `StoryProvider` once its real endpoint and authentication contract are supplied. Missing credentials produce an honest not-configured state. No canned response is labeled as an AI generation.

**Not connected:** image/video generation, ElevenLabs/audio generation, provider-specific MiniMax or HappyWan submission, batch generation, or voting. There are no speculative endpoints or fake generation controls. Image uploads, version approval, voice assignment notes, sound/performance notes, and copyable provider-neutral prompts/reference manifests work without any provider.

## Exports and target integration investigation

### Story Room portable export — working

`.storyroom.json` contains a versioned envelope with:

- the complete saved `project`, including separately labeled drafts, proposals, and alternates;
- an `accepted` authoritative projection (accepted script, facts, character knowledge, relationships, threads, sprung twists);
- a versioned asset manifest and decision log.

Uploaded and bundled local image references are embedded as data URLs. External stock-photo URLs remain external references, so those stock files are **not** an offline archive. Import the portable file to restore an independent project with new project ID and intact internal scene/asset/beat links. A text script import is split at Fountain INT./EXT. headings. Imported text is accepted by default.

`.fountain`: accepted scenes only; no draft takes or unaccepted scenes.

`.handoff.md`: readable, deterministic saved-state summary. It is not an AI-generated claim of project memory.

### Scarlet Keyframe — actual format mapped, limited beta

Repository investigated: https://github.com/sigooding/scarlet-keyframe (public; inspected README and actual source):

- `src/core/exportBundle.ts`: `PortableStoryBundle`
- `src/core/model.ts`: `StoryLike`, `SceneLike`, `BeatLike`, `parseImportPayload`
- `src/core/cinematicSchema.ts`

The adapter produces a real `.reel.json` envelope containing `story`, `assets`, `missing`, and `audioClips`, with `story.startSceneId`, accepted scene nodes, and `dialogueBeats`. Accepted scenes are linked with the actual `autoAdvanceTargetSceneId` field used by Scarlet’s `runningSceneIds`. A planned shot becomes one beat in saved order within its scene; seconds map to `durationFrames` at 24 fps. Shot quotes map to text, framing notes map to `shotDescription`, and the first version-pinned image maps to `background`. Embedded uploaded images become bundle assets referenced via `asset:<version-id>`. External HTTP images stay references; unillustrated shots are explicit gaps rather than accidentally carried images. Film and series projects only. Cameras are explicitly static; no invented mapping of lens fields into unsupported camera motion. No generated voice/audio/depth layers are claimed.

Structural mapping is covered by tests and matches the inspected parser contract. **An end-to-end round-trip inside a separately running Scarlet Keyframe installation has not been performed.** Follow-up: validate against a pinned target commit and add richer camera/caption/audio mappings. The portable Story Room export remains the authoritative full-story backup; `.reel.json` is a storyboard handoff, not a replacement for all continuity data.

### PlayFrame — blocked, no fake adapter

Both `https://github.com/sigooding/PlayFrame` and `https://api.github.com/repos/sigooding/PlayFrame` returned unavailable / HTTP 404. The repository may be private or renamed. Need authenticated repository access, sample exported files, or a documented versioned import contract. Until then the UI explicitly says unavailable and offers **no** mislabeled generic JSON export.

## Tests and validation

- Pure continuity/export tests: `npx tsx --test tests/*.test.ts`
- Database/API vertical slice against a running app: `npx tsx --env-file=.env scripts/verify-workflow.ts`
- Real Chromium UI/desktop/mobile checks: install browser once with `npx playwright install chromium --with-deps`, then run `npx tsx --env-file=.env scripts/browser-check.ts`
- Type generation: `npx next typegen`
- TypeScript: `npm exec tsc -- --noEmit --pretty false`
- Production build: `npm run build`
- Lint: `npm run lint`

The workflow/browser scripts create isolated fixtures and clean up their own database records/media. Set `STORY_ROOM_TEST_URL` to test a different running origin (default `http://localhost:3000`). Screenshots are written under ignored `artifacts/`. `/api/health` checks PostgreSQL connectivity through Drizzle.

## Deliberate limits and deployment

This is a finished **single-user vertical slice**, not a multi-tenant service. Add authentication, authorization, per-user tenancy, provider rate/cost limits, and production object storage before exposing a real deployment publicly. Mutating routes enforce same-origin checks and bounded validated data, but these do not replace authentication. Back up PostgreSQL or use portable export. Concurrent collaboration, a fully normalized entity model, full screenplay parser/format round-tripping, arbitrary semantic contradiction analysis, granular undo/history replay, automated visual generations/voting, and target app runtime integration tests are follow-up work.

The image in `public/images/story-house.jpg` is an actually generated starter look reference, not the result of a live in-app provider call. Casting/prop/atmosphere example references are Pexels photography: Andrea Piacquadio (3915391), Matheus Bertelli (13870450), Nur Yilmaz (7784601), and Syed Qaarif Andrabi (9420745). They are illustrative references, not claims about the people portrayed. DM Sans and Lora are open-source Google Fonts; local copies avoid a build-time network dependency.
