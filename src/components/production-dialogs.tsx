"use client";
import { useState, type FormEvent } from "react";
import {
  Check,
  Copy,
  Image,
  Layers3,
  Plus,
  ShieldCheck,
  Upload,
  X,
} from "lucide-react";
import {
  type Asset,
  type AssetVersion,
  type Shot,
  emptyShot,
  now,
  uid,
} from "@/lib/model";
import { shotPrompt } from "@/lib/exports";
import { useRoom } from "./room-context";
import { Badge, Button, Empty, Picture } from "./ui";

export async function uploadImage(file: File): Promise<string> {
  if (file.size > 5 * 1024 * 1024)
    throw new Error("Choose an image smaller than 5 MB.");
  const form = new FormData();
  form.append("file", file);
  const response = await fetch("/api/media", { method: "POST", body: form });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Upload failed.");
  return data.url;
}
export function ShotForm({ id }: { id?: string }) {
  const {
    project: p,
    selectedSceneId,
    commit,
    busy,
    closeModal,
    notify,
    openModal,
  } = useRoom();
  const accepted = p.scenes.filter((s) => s.status === "accepted");
  const existing = p.shots.find((s) => s.id === id);
  const [shot, setShot] = useState<Shot>(() => {
    if (existing) return existing;
    const initial = emptyShot(
      accepted.find((s) => s.id === selectedSceneId)?.id ||
        accepted[0]?.id ||
        "",
    );
    if (p.medium === "Audio")
      Object.assign(initial, {
        type: "Dialogue",
        movement: "",
        angle: "",
        lens: "",
        lighting: "",
        aspectRatio: "",
        transition: "Crossfade",
      });
    if (p.medium === "Stage")
      Object.assign(initial, {
        type: "Blocking",
        movement: "",
        angle: "",
        lens: "",
        aspectRatio: "",
        transition: "Continuous",
      });
    if (p.medium === "Comic")
      Object.assign(initial, {
        type: "Standard panel",
        movement: "",
        angle: "",
        lens: "",
        duration: 0,
        transition: "Panel break",
      });
    return initial;
  });
  const [reviewed, setReviewed] = useState(false);
  const [tab, setTab] = useState("details");
  const visual = ["Film", "Series"].includes(p.medium);
  const images = !["Audio", "Stage"].includes(p.medium);
  const scene = p.scenes.find((s) => s.id === shot.sceneId);
  const label =
    p.medium === "Comic"
      ? "panel"
      : p.medium === "Audio"
        ? "sound cue"
        : p.medium === "Stage"
          ? "blocking cue"
          : "shot";
  if (!accepted.length)
    return (
      <Empty
        title="Start with an accepted scene."
        description="Production cards follow your accepted script. Add a scene or change a draft scene’s status before creating a linked card."
      >
        <Button variant="primary" onClick={() => openModal({ type: "scene" })}>
          Add a scene
        </Button>
      </Empty>
    );
  const update = (values: Partial<Shot>) =>
    setShot((s) => ({ ...s, ...values }));
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (
      await commit(
        {
          type: "shot.save",
          shot: { ...shot, stale: shot.stale && !reviewed },
        },
        `${label.charAt(0).toUpperCase() + label.slice(1)} saved with its exact scene and reference versions.`,
      )
    )
      closeModal();
  };
  const field = (key: keyof Shot, title: string, placeholder = "") => (
    <label className="field" key={key}>
      <span>{title}</span>
      <input
        value={String(shot[key])}
        onChange={(e) => update({ [key]: e.target.value })}
        placeholder={placeholder}
      />
    </label>
  );
  const reference = (asset: Asset, checked: boolean) => {
    update({
      refs: checked
        ? [
            ...shot.refs,
            {
              assetId: asset.id,
              versionId:
                asset.approvedVersionId || asset.versions.at(-1)?.id || "",
            },
          ]
        : shot.refs.filter((r) => r.assetId !== asset.id),
    });
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <div className="segmented-control">
        {[
          [
            "details",
            `${label.charAt(0).toUpperCase() + label.slice(1)} details`,
          ],
          ["references", "References"],
          [
            "prompts",
            p.medium === "Audio" ? "Sound & performance" : "Prompts & sound",
          ],
        ].map(([key, name]) => (
          <button
            type="button"
            key={key}
            className={tab === key ? "active" : ""}
            onClick={() => setTab(key)}
          >
            {name}
          </button>
        ))}
      </div>
      <div hidden={tab !== "details"}>
        <div className="form-grid">
          <label className="field">
            <span>{label.charAt(0).toUpperCase() + label.slice(1)} title</span>
            <input
              required
              value={shot.title}
              onChange={(e) => update({ title: e.target.value })}
              placeholder="The space between them"
            />
          </label>
          <label className="field">
            <span>Accepted scene</span>
            <select
              value={shot.sceneId}
              onChange={(e) =>
                update({ sceneId: e.target.value, beatQuote: "", stale: false })
              }
            >
              {accepted.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
          </label>
        </div>
        <label className="field">
          <span>The precise moment this covers</span>
          <select
            aria-label="Choose a script moment"
            value=""
            onChange={(e) => update({ beatQuote: e.target.value })}
          >
            <option value="">Pick a passage from the accepted scene…</option>
            {scene?.content
              .split("\n\n")
              .filter(Boolean)
              .map((passage, i) => (
                <option value={passage} key={i}>
                  {passage.slice(0, 115)}
                </option>
              ))}
          </select>
          <textarea
            required
            aria-label="Exact script quote"
            rows={2}
            value={shot.beatQuote}
            onChange={(e) => update({ beatQuote: e.target.value })}
            placeholder="Or paste an exact phrase from the scene."
          />
          <small>
            This must match the accepted script. It is not silently changed when
            the script changes.
          </small>
        </label>
        <div className="form-grid three">
          <label className="field">
            <span>
              {visual
                ? "Shot type"
                : p.medium === "Comic"
                  ? "Panel layout"
                  : "Cue type"}
            </span>
            <input
              list="shot-type-options"
              value={shot.type}
              onChange={(e) => update({ type: e.target.value })}
            />
            <datalist id="shot-type-options">
              {(visual
                ? [
                    "Wide",
                    "Medium",
                    "Close-up",
                    "Extreme close-up",
                    "Insert",
                    "Over the shoulder",
                    "Establishing",
                  ]
                : p.medium === "Comic"
                  ? [
                      "Standard panel",
                      "Wide panel",
                      "Inset panel",
                      "Splash page",
                    ]
                  : p.medium === "Audio"
                    ? ["Dialogue", "Ambience", "Effect", "Music cue"]
                    : ["Entrance", "Exit", "Blocking", "Lighting cue"]
              ).map((v) => (
                <option key={v}>{v}</option>
              ))}
            </datalist>
          </label>
          <label className="field">
            <span>Duration (seconds)</span>
            <input
              type="number"
              min={0}
              max={3600}
              step={0.1}
              value={shot.duration}
              onChange={(e) => update({ duration: Number(e.target.value) })}
            />
          </label>
          <label className="field">
            <span>Status</span>
            <select
              value={shot.status}
              onChange={(e) =>
                update({ status: e.target.value as Shot["status"] })
              }
            >
              <option value="draft">Draft</option>
              <option value="approved">Approved</option>
            </select>
          </label>
        </div>
        {visual && (
          <div className="form-grid three">
            {field("movement", "Movement", "Static, slow push, handheld…")}
            {field("angle", "Angle", "Eye level")}
            {field("lens", "Lens", "50mm")}
          </div>
        )}
        <label className="field">
          <span>
            {p.medium === "Stage"
              ? "Blocking & performance"
              : p.medium === "Audio"
                ? "Performance direction"
                : "Framing & action notes"}{" "}
            <small>optional</small>
          </span>
          <textarea
            rows={3}
            value={shot.framing}
            onChange={(e) => update({ framing: e.target.value })}
          />
        </label>
        <div className="form-grid">
          {p.medium !== "Audio" && field("lighting", "Lighting")}
          {field(
            "transition",
            p.medium === "Audio" ? "Audio transition" : "Transition",
          )}
        </div>
        {shot.stale && (
          <div className="stale-review">
            <Badge tone="amber">Continuity review needed</Badge>
            <p>
              The source scene, canon, or a reference changed. Review this card
              before clearing the flag.
            </p>
            <label className="check-label">
              <input
                type="checkbox"
                checked={reviewed}
                onChange={(e) => setReviewed(e.target.checked)}
              />
              I reviewed this against the current accepted story.
            </label>
          </div>
        )}
      </div>
      <div hidden={tab !== "references"}>
        <div className="info-strip">
          <Layers3 size={17} />
          <span>
            Each reference is pinned to a version. Approving a newer image will
            never silently swap the image used by this {label}.
          </span>
        </div>
        {p.assets.length ? (
          <div className="shot-reference-picker">
            {p.assets
              .filter((a) => a.versions.length)
              .map((asset) => {
                const ref = shot.refs.find((r) => r.assetId === asset.id);
                const version =
                  asset.versions.find(
                    (v) => v.id === (ref?.versionId || asset.approvedVersionId),
                  ) || asset.versions[0];
                return (
                  <div
                    className={`reference-pick-row ${ref ? "checked" : ""}`}
                    key={asset.id}
                  >
                    <input
                      type="checkbox"
                      aria-label={`Attach ${asset.name}`}
                      checked={!!ref}
                      onChange={(e) => reference(asset, e.target.checked)}
                    />
                    <Picture src={version?.url} alt={asset.name} />
                    <div>
                      <strong>{asset.name}</strong>
                      <span>{asset.kind}</span>
                    </div>
                    {ref && (
                      <select
                        aria-label={`Version of ${asset.name}`}
                        value={ref.versionId}
                        onChange={(e) =>
                          update({
                            refs: shot.refs.map((r) =>
                              r.assetId === asset.id
                                ? { ...r, versionId: e.target.value }
                                : r,
                            ),
                          })
                        }
                      >
                        {asset.versions.map((v) => (
                          <option key={v.id} value={v.id}>
                            {v.label} · {v.status}
                          </option>
                        ))}
                      </select>
                    )}
                  </div>
                );
              })}
          </div>
        ) : (
          <p className="quiet-copy">
            No image references yet. Save this card, then upload a reference in
            the asset library and attach it here.
          </p>
        )}
      </div>
      <div hidden={tab !== "prompts"}>
        {images && (
          <>
            <div className="form-grid">
              {field("aspectRatio", "Aspect ratio", "16:9")}
            </div>
            <label className="field">
              <span>
                Image / keyframe prompt <small>optional</small>
              </span>
              <textarea
                rows={4}
                value={shot.imagePrompt}
                onChange={(e) => update({ imagePrompt: e.target.value })}
                placeholder="Describe the intended composition, characters, setting, and lighting."
              />
            </label>
            {visual && (
              <label className="field">
                <span>
                  Motion / video prompt <small>optional</small>
                </span>
                <textarea
                  rows={4}
                  value={shot.motionPrompt}
                  onChange={(e) => update({ motionPrompt: e.target.value })}
                  placeholder="Describe the action, camera movement, and intended duration. Provider-neutral until an actual service is connected."
                />
              </label>
            )}
          </>
        )}
        <label className="field">
          <span>
            Sound, dialogue & performance notes <small>optional</small>
          </span>
          <textarea
            rows={4}
            value={shot.audioNotes}
            onChange={(e) => update({ audioNotes: e.target.value })}
            placeholder="Room tone, ambience, effects, performance direction, voice references…"
          />
        </label>
        <details className="form-details">
          <summary>Copyable prompt & reference manifest</summary>
          <pre className="prompt-preview">
            {JSON.stringify(shotPrompt(p, shot), null, 2)}
          </pre>
          <Button
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(
                  JSON.stringify(shotPrompt(p, shot), null, 2),
                );
                notify("Prompt and manifest copied.");
              } catch {
                notify("Select the prompt text above to copy it manually.");
              }
            }}
          >
            <Copy size={14} />
            Copy manifest
          </Button>
        </details>
        <div className="form-note">
          <ShieldCheck size={14} />
          No media service is connected. These are editable, copyable production
          materials—not generated media.
        </div>
      </div>
      <div className="form-actions">
        <Button onClick={closeModal}>Cancel</Button>
        <Button
          type="submit"
          variant="primary"
          loading={busy}
          disabled={!shot.title.trim() || !shot.beatQuote.trim()}
          onClick={() => {
            if (!shot.title.trim() || !shot.beatQuote.trim()) setTab("details");
          }}
        >
          <Check size={15} />
          Save {label}
        </Button>
      </div>
    </form>
  );
}

export function AssetForm({ id }: { id?: string }) {
  const { project: p, commit, busy, closeModal, notify } = useRoom();
  const existing = p.assets.find((a) => a.id === id);
  const [name, setName] = useState(existing?.name || "");
  const [kind, setKind] = useState<Asset["kind"]>(existing?.kind || "location");
  const [notes, setNotes] = useState(existing?.notes || "");
  const [characterId, setCharacterId] = useState(existing?.characterId || "");
  const [url, setUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [label, setLabel] = useState(
    existing
      ? `Reference ${String(existing.versions.length + 1).padStart(2, "0")}`
      : "Reference 01",
  );
  const [approve, setApprove] = useState(true);
  const addFile = async (file?: File) => {
    if (!file) return;
    setUploading(true);
    try {
      const imageUrl = await uploadImage(file);
      if (existing) {
        const version: AssetVersion = {
          id: uid(),
          url: imageUrl,
          label: label.trim() || `Reference ${existing.versions.length + 1}`,
          status: "candidate",
          createdAt: now(),
        };
        if (
          await commit(
            { type: "asset.version", assetId: existing.id, version },
            "Candidate added. Your previously approved reference is preserved.",
          )
        )
          setLabel(
            `Reference ${String(existing.versions.length + 2).padStart(2, "0")}`,
          );
      } else {
        setUrl(imageUrl);
        if (!name)
          setName(file.name.replace(/\.[^.]+$/, "").replace(/[-_]/g, " "));
      }
    } catch (e) {
      notify(e instanceof Error ? e.message : "Image upload failed.", true);
    } finally {
      setUploading(false);
    }
  };
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const version: AssetVersion = {
      id: uid(),
      url,
      label: label || "Reference 01",
      status: approve ? "approved" : "candidate",
      createdAt: now(),
    };
    const asset: Asset = existing
      ? { ...existing, name, kind, notes, characterId }
      : {
          id: uid(),
          name,
          kind,
          notes,
          characterId,
          approvedVersionId: approve && url ? version.id : "",
          versions: url ? [version] : [],
        };
    if (
      await commit(
        { type: "asset.save", asset },
        "Reference saved to the library.",
      )
    )
      closeModal();
  };
  return (
    <form className="modal-body" onSubmit={submit}>
      <div className="form-grid">
        <label className="field">
          <span>Reference name</span>
          <input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Mother’s kitchen, the unopened letter…"
          />
        </label>
        <label className="field">
          <span>Kind of reference</span>
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value as Asset["kind"])}
          >
            <option value="character">Character / character sheet</option>
            <option value="location">Location / room sheet</option>
            <option value="prop">Prop / object state</option>
            <option value="costume">Costume / wardrobe</option>
            <option value="atmosphere">Atmosphere / scene look</option>
          </select>
        </label>
      </div>
      {kind === "character" && (
        <label className="field">
          <span>
            Linked character <small>optional</small>
          </span>
          <select
            value={characterId}
            onChange={(e) => setCharacterId(e.target.value)}
          >
            <option value="">No character selected</option>
            {p.characters.map((c) => (
              <option value={c.id} key={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
      )}
      <label className="field">
        <span>
          Consistency notes <small>optional</small>
        </span>
        <textarea
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="What should stay consistent? Note expressions, layout, lighting variants, or whether the letter is sealed."
        />
      </label>
      {existing && (
        <>
          <div className="version-section-heading">
            <h3>Reference history</h3>
            <span>
              {existing.versions.length} versions · nothing overwritten
            </span>
          </div>
          <div className="asset-version-grid">
            {existing.versions.map((v) => (
              <div className={`asset-version ${v.status}`} key={v.id}>
                <div className="asset-version-image">
                  <Picture src={v.url} alt={`${existing.name}: ${v.label}`} />
                </div>
                <div className="asset-version-info">
                  <strong>{v.label}</strong>
                  <Badge
                    tone={
                      v.status === "approved"
                        ? "green"
                        : v.status === "candidate"
                          ? "purple"
                          : "gray"
                    }
                  >
                    {v.status}
                  </Badge>
                </div>
                <div className="asset-version-actions">
                  {v.status !== "approved" ? (
                    <>
                      <Button
                        disabled={busy || uploading}
                        onClick={() =>
                          void commit(
                            {
                              type: "asset.approve",
                              assetId: existing.id,
                              versionId: v.id,
                            },
                            "Reference approved. Earlier versions and shot links are preserved.",
                          )
                        }
                      >
                        <Check size={12} />
                        Approve this version
                      </Button>
                      {v.status === "candidate" && (
                        <button
                          type="button"
                          className="icon-button"
                          aria-label={`Set aside ${v.label}`}
                          disabled={busy || uploading}
                          onClick={() =>
                            void commit(
                              {
                                type: "asset.reject",
                                assetId: existing.id,
                                versionId: v.id,
                              },
                              "Candidate kept as an alternate.",
                            )
                          }
                        >
                          <X size={14} />
                        </button>
                      )}
                    </>
                  ) : (
                    <span>
                      <ShieldCheck size={13} />
                      The approved reference
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
      <div className="asset-upload-section">
        <label className="field">
          <span>
            {existing ? "Name the new candidate" : "Reference version name"}
          </span>
          <input
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            placeholder="Reference 02 · rainy afternoon"
          />
        </label>
        <label
          className={`upload-zone ${url && !existing ? "with-preview" : ""}`}
        >
          {url && !existing ? (
            <Picture src={url} alt="New reference preview" />
          ) : (
            <Upload size={25} strokeWidth={1.3} />
          )}
          <strong>
            {uploading
              ? "Storing your reference…"
              : existing
                ? "Upload another version"
                : url
                  ? "Image ready · click to replace before saving"
                  : "Give this idea a reference image"}
          </strong>
          <span>
            {existing
              ? "Added as a candidate. Approved images are never overwritten."
              : "PNG, JPEG, WebP, or GIF · up to 5 MB"}
          </span>
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp,image/gif"
            aria-label={
              existing
                ? "Upload a new reference version"
                : "Upload reference image"
            }
            disabled={busy || uploading}
            onChange={(e) => {
              void addFile(e.target.files?.[0]);
              e.currentTarget.value = "";
            }}
          />
        </label>
        {!existing && (
          <>
            <label className="field">
              <span>
                Or use an image URL <small>optional</small>
              </span>
              <input
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://…"
              />
            </label>
            <label className="check-label">
              <input
                type="checkbox"
                checked={approve}
                onChange={(e) => setApprove(e.target.checked)}
              />
              Use this user-selected image as the approved reference
            </label>
          </>
        )}
      </div>
      <div className="form-actions">
        <Button onClick={closeModal}>Close</Button>
        <Button
          variant="primary"
          type="submit"
          loading={busy || uploading}
          disabled={!name.trim()}
        >
          <Check size={15} />
          {existing ? "Save reference details" : "Add to library"}
        </Button>
      </div>
    </form>
  );
}
