import { chromium, type Page } from "@playwright/test";
import { mkdir, readFile } from "node:fs/promises";
import assert from "node:assert/strict";
import { eq, inArray } from "drizzle-orm";
import { db, pool } from "../src/db";
import { media, projects } from "../src/db/schema";

const base = process.env.STORY_ROOM_TEST_URL || "http://localhost:3000";
const png = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=",
  "base64",
);
async function main() {
  await mkdir("artifacts", { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1000 },
    deviceScaleFactor: 1,
  });
  const errors: string[] = [];
  const uploaded: string[] = [];
  let fixtureId = "";
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("response", async (response) => {
    if (
      response.url().endsWith("/api/media") &&
      response.request().method() === "POST" &&
      response.ok()
    ) {
      try {
        const data = await response.json();
        uploaded.push(data.id);
      } catch {
        /* no-op */
      }
    }
  });
  const waitSaved = async () => {
    await page.getByRole("dialog").waitFor({ state: "hidden" });
  };
  try {
    await page.goto(`${base}/?project=story-room-example`, {
      waitUntil: "networkidle",
    });
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: "artifacts/story-room-desktop.png",
      fullPage: true,
    });
    assert.equal(await page.locator("h1").textContent(), "The things we leave");
    await page
      .getByRole("button", { name: "Search project (Control K)", exact: true })
      .click();
    await page
      .getByRole("textbox", { name: "Search this project" })
      .fill("letter");
    assert.ok((await page.locator(".search-results>button").count()) >= 2);
    await page.keyboard.press("Escape");
    for (const [name, screenshot] of [
      ["Story & script", "script"],
      ["Characters", "characters"],
      ["Canon & continuity", "canon"],
      ["Directing room", "directing"],
      ["Shot board", "shots"],
      ["Asset library", "assets"],
    ]) {
      await page
        .getByRole("navigation", { name: "Project workspaces" })
        .getByRole("button", { name, exact: true })
        .click();
      await page.waitForTimeout(180);
      await page.screenshot({
        path: `artifacts/story-room-${screenshot}.png`,
        fullPage: true,
      });
    }
    await page
      .getByRole("button", { name: "All projects", exact: true })
      .click();
    await page
      .getByRole("button", { name: "New project", exact: true })
      .click();
    await page
      .getByRole("textbox", { name: "Project title", exact: true })
      .fill("Browser workflow fixture");
    await page
      .getByRole("button", { name: "Create project", exact: true })
      .click();
    await waitSaved();
    fixtureId = new URL(page.url()).searchParams.get("project")!;
    assert.ok(fixtureId && fixtureId !== "story-room-example");
    await page
      .getByRole("button", { name: "Write your first scene", exact: true })
      .click();
    await page
      .getByRole("textbox", { name: "Scene title", exact: true })
      .fill("The platform");
    await page
      .getByRole("textbox", { name: "Scene heading", exact: true })
      .fill("EXT. STATION — NIGHT");
    await page
      .getByLabel(/The writing/)
      .fill("Rain gathers on the empty platform.");
    await page.getByRole("button", { name: "Add scene", exact: true }).click();
    await waitSaved();
    await page
      .getByRole("textbox", { name: "Scene script", exact: true })
      .waitFor();
    const editor = page.getByRole("textbox", {
      name: "Scene script",
      exact: true,
    });
    const revisedText =
      "Rain gathers on the empty platform.\n\nA late train is the last thing either of them needs.";
    await editor.fill(revisedText);
    page.once("dialog", (dialog) => {
      void dialog.dismiss();
    });
    await page
      .getByRole("navigation", { name: "Project workspaces" })
      .getByRole("button", { name: "Characters", exact: true })
      .click();
    assert.equal(
      await editor.inputValue(),
      revisedText,
      "Cancelling navigation preserves unsaved writing.",
    );
    await page.getByRole("button", { name: "Save scene", exact: true }).click();
    await page.getByRole("button", { name: "Saved", exact: true }).waitFor();
    assert.equal(
      await editor.inputValue(),
      revisedText,
      "Saving and revision-key remount preserve the saved writing.",
    );
    for (const name of ["June", "Kit"]) {
      await page
        .getByRole("navigation", { name: "Project workspaces" })
        .getByRole("button", { name: "Characters", exact: true })
        .click();
      await page
        .getByRole("button", { name: "Add character", exact: true })
        .click();
      await page.getByRole("textbox", { name: "Name", exact: true }).fill(name);
      await page
        .getByRole("dialog")
        .getByRole("button", { name: "Add character", exact: true })
        .click();
      await waitSaved();
    }
    await page.getByRole("button", { name: /^Relationships/ }).click();
    await page
      .getByRole("button", { name: "Add relationship", exact: true })
      .click();
    await page.getByLabel("How are they connected?").fill("Old friends");
    await page
      .getByRole("button", { name: "Save relationship", exact: true })
      .click();
    await waitSaved();
    await page
      .getByRole("navigation", { name: "Project workspaces" })
      .getByRole("button", { name: "Directing room", exact: true })
      .click();
    await page
      .getByRole("textbox", { name: "Your opening dialogue", exact: true })
      .fill("You kept the ticket.");
    await page.locator(".manual-take-details>summary").click();
    await page
      .getByRole("textbox", { name: "Manual reply", exact: true })
      .fill("It was always a return ticket.");
    await page.getByLabel(/Name this take/).fill("The version we keep");
    await page
      .getByLabel(/Does the last beat reveal something/)
      .fill("Kit bought a return ticket.");
    await page
      .locator(".learner-checks")
      .getByRole("checkbox", { name: "June", exact: true })
      .check();
    await page
      .getByRole("button", { name: "Save manual take", exact: true })
      .click();
    await page
      .getByRole("heading", { name: "The version we keep", exact: true })
      .waitFor();
    await page
      .getByRole("button", { name: "Pin remaining beats", exact: true })
      .click();
    await page
      .getByText("Pinned to the accepted scene.", { exact: false })
      .waitFor();
    await page
      .getByRole("navigation", { name: "Project workspaces" })
      .getByRole("button", { name: "Shot board", exact: true })
      .click();
    await page
      .getByRole("button", { name: "Add shot", exact: true })
      .first()
      .click();
    await page
      .getByLabel("Shot title", { exact: true })
      .fill("The ticket home");
    await page
      .getByRole("textbox", { name: "Exact script quote", exact: true })
      .fill("It was always a return ticket.");
    await page.getByRole("button", { name: "Save shot", exact: true }).click();
    await waitSaved();
    await page
      .getByRole("navigation", { name: "Project workspaces" })
      .getByRole("button", { name: "Asset library", exact: true })
      .click();
    await page
      .getByRole("button", { name: "Add a reference", exact: true })
      .click();
    await page
      .getByLabel("Reference name", { exact: true })
      .fill("Platform reference");
    await page
      .getByLabel("Upload reference image", { exact: true })
      .setInputFiles({
        name: "platform.png",
        mimeType: "image/png",
        buffer: png,
      });
    await page
      .getByText("Image ready · click to replace before saving", {
        exact: true,
      })
      .waitFor();
    await page
      .getByRole("button", { name: "Add to library", exact: true })
      .click();
    await waitSaved();
    await page
      .getByRole("navigation", { name: "Project workspaces" })
      .getByRole("button", { name: "Shot board", exact: true })
      .click();
    await page
      .locator(".shot-title")
      .filter({ hasText: "The ticket home" })
      .click();
    await page.getByRole("button", { name: "References", exact: true }).click();
    await page
      .getByRole("checkbox", { name: "Attach Platform reference", exact: true })
      .check();
    await page.getByRole("button", { name: "Save shot", exact: true }).click();
    await waitSaved();
    await page.reload({ waitUntil: "networkidle" });
    assert.equal(
      await page.locator("h1").textContent(),
      "Browser workflow fixture",
    );
    const result = await (
      await page.request.get(`${base}/api/projects/${fixtureId}`)
    ).json();
    assert.equal(result.project.characters.length, 2);
    assert.equal(result.project.relationships.length, 1);
    assert.equal(result.project.characters[0].knowledge.length, 1);
    assert.equal(result.project.shots[0].refs.length, 1);
    assert.equal(result.project.assets[0].versions[0].status, "approved");
    await page
      .getByRole("button", { name: "Export project", exact: true })
      .click();
    const downloadPromise = page.waitForEvent("download");
    await page
      .getByRole("button", { name: "Download The whole room", exact: true })
      .click();
    const download = await downloadPromise;
    assert.ok(download.suggestedFilename().endsWith(".storyroom.json"));
    const path = await download.path();
    const exported = JSON.parse(await readFile(path!, "utf8"));
    assert.equal(exported.accepted.facts.length, 1);
    assert.ok(
      exported.project.assets[0].versions[0].url.startsWith(
        "data:image/png;base64,",
      ),
    );
    await page.keyboard.press("Escape");
    await page.goto(`${base}/?project=story-room-example`, {
      waitUntil: "networkidle",
    });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(350);
    await page.screenshot({
      path: "artifacts/story-room-mobile.png",
      fullPage: true,
    });
    assert.equal(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
      true,
      "Mobile layout must not overflow horizontally.",
    );
    await page
      .getByRole("button", { name: "Open navigation", exact: true })
      .click();
    await page
      .getByRole("navigation", { name: "Project workspaces" })
      .getByRole("button", { name: "Directing room", exact: true })
      .click();
    await page
      .getByRole("textbox", { name: "Your opening dialogue", exact: true })
      .waitFor();
    await page.screenshot({
      path: "artifacts/story-room-mobile-dialogue.png",
      fullPage: true,
    });
    assert.deepEqual(errors, []);
    console.log(
      "PASS: real Chromium vertical slice, saved project reload, embedded-asset download, desktop workspaces, project search, and mobile navigation/layout. No page errors.",
    );
  } catch (error) {
    await page
      .screenshot({ path: "artifacts/browser-failure.png", fullPage: true })
      .catch(() => {});
    console.error("Browser URL:", page.url());
    throw error;
  } finally {
    await browser.close();
    if (fixtureId) await db.delete(projects).where(eq(projects.id, fixtureId));
    if (uploaded.length)
      await db.delete(media).where(inArray(media.id, uploaded));
    await pool.end();
  }
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
