"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowUpRight,
  BookOpen,
  BookText,
  Check,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  Clapperboard,
  CloudCheck,
  Download,
  FolderClosed,
  FolderOpen,
  GalleryVerticalEnd,
  Image as ImageIcon,
  LayoutDashboard,
  LoaderCircle,
  Menu,
  PanelLeftClose,
  Pin,
  Plus,
  Search,
  Settings2,
  Sparkles,
  UsersRound,
  X,
} from "lucide-react";
import type { Command, ProjectRecord, ProjectSummary } from "@/lib/model";
import { RoomContext, type ModalState, type View } from "./room-context";
import { Button } from "./ui";
import { Overview } from "./overview";
import { ScriptView, CharactersView, CanonView } from "./story-views";
import { DirectingRoom } from "./directing-room";
import {
  ShotsView,
  AssetsView,
  ProjectsView,
  SettingsView,
} from "./production-views";
import { RoomDialogs } from "./dialogs";

const navigation = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "script", label: "Story & script", icon: BookText },
  { id: "characters", label: "Characters", icon: UsersRound },
  { id: "canon", label: "Canon & continuity", icon: Pin },
  { id: "directing", label: "Directing room", icon: Clapperboard },
  { id: "shots", label: "Shot board", icon: GalleryVerticalEnd },
  { id: "assets", label: "Asset library", icon: ImageIcon },
] as const;
export function StoryRoom({
  initialRecord,
  initialProjects,
  providerConnected,
}: {
  initialRecord: ProjectRecord;
  initialProjects: ProjectSummary[];
  providerConnected: boolean;
}) {
  const [record, setRecord] = useState(initialRecord);
  const recordRef = useRef(record);
  const [projects, setProjects] = useState(initialProjects);
  const [view, setView] = useState<View>("overview");
  const [modal, setModal] = useState<ModalState>(null);
  const [busy, setBusy] = useState(false);
  const busyRef = useRef(false);
  const [dirty, setDirty] = useState(false);
  const dirtyRef = useRef(false);
  const [selectedSceneId, setSelectedSceneId] = useState(
    initialRecord.project.scenes[2]?.id ||
      initialRecord.project.scenes[0]?.id ||
      "",
  );
  const [toast, setToast] = useState<{
    message: string;
    error: boolean;
  } | null>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [mobileNav, setMobileNav] = useState(false);
  const [projectMenu, setProjectMenu] = useState(false);
  const project = record.project;
  const markDirty = useCallback((value: boolean) => {
    dirtyRef.current = value;
    setDirty(value);
  }, []);
  const notify = useCallback((message: string, error = false) => {
    setToast({ message, error });
    if (toastTimer.current) clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(null), error ? 9000 : 4200);
  }, []);
  const updateRecord = useCallback((value: ProjectRecord) => {
    recordRef.current = value;
    setRecord(value);
    const p = value.project;
    const summary: ProjectSummary = {
      id: p.id,
      title: p.title,
      premise: p.premise,
      medium: p.medium,
      updatedAt: p.updatedAt,
      scenes: p.scenes.length,
      cover: p.cover,
      example: p.example,
    };
    setProjects((items) =>
      items.some((item) => item.id === p.id)
        ? items.map((item) => (item.id === p.id ? summary : item))
        : [summary, ...items],
    );
  }, []);
  const confirmLeave = useCallback(
    () =>
      !dirtyRef.current ||
      window.confirm(
        "You have unsaved script edits. Leave without saving them?",
      ),
    [],
  );
  const navigate = useCallback(
    (next: View, sceneId?: string) => {
      if (busyRef.current) {
        notify("Let the current save or generation finish first.");
        return;
      }
      if (!confirmLeave()) return;
      markDirty(false);
      setView(next);
      setProjectMenu(false);
      window.scrollTo({ top: 0, behavior: "instant" });
      if (sceneId) setSelectedSceneId(sceneId);
      setMobileNav(false);
    },
    [confirmLeave, markDirty, notify],
  );
  const refreshProjects = useCallback(async () => {
    try {
      const response = await fetch("/api/projects");
      if (!response.ok) return;
      const data = await response.json();
      setProjects(data.projects);
    } catch {
      /* The current project remains available. */
    }
  }, []);
  const adoptProject = useCallback(
    (value: ProjectRecord) => {
      updateRecord(value);
      markDirty(false);
      setSelectedSceneId(
        value.project.scenes[2]?.id || value.project.scenes[0]?.id || "",
      );
      setView("overview");
      setModal(null);
      setProjectMenu(false);
      localStorage.setItem("story-room:last-project", value.project.id);
      window.history.replaceState(
        null,
        "",
        `/?project=${encodeURIComponent(value.project.id)}`,
      );
      void refreshProjects();
    },
    [updateRecord, markDirty, refreshProjects],
  );
  const switchProject = useCallback(
    async (id: string) => {
      if (busyRef.current || !confirmLeave()) return;
      busyRef.current = true;
      setBusy(true);
      try {
        const response = await fetch(`/api/projects/${encodeURIComponent(id)}`);
        const data = await response.json();
        if (!response.ok) throw new Error(data.error);
        adoptProject(data);
      } catch (e) {
        notify(
          e instanceof Error ? e.message : "Could not reopen project.",
          true,
        );
      } finally {
        busyRef.current = false;
        setBusy(false);
      }
    },
    [adoptProject, confirmLeave, notify],
  );
  useEffect(() => {
    if (new URLSearchParams(window.location.search).has("project")) return;
    const last = localStorage.getItem("story-room:last-project");
    if (
      !last ||
      last === initialRecord.project.id ||
      !initialProjects.some((p) => p.id === last)
    )
      return;
    let cancelled = false;
    fetch(`/api/projects/${encodeURIComponent(last)}`)
      .then((response) => (response.ok ? response.json() : null))
      .then((saved) => {
        if (saved && !cancelled && !dirtyRef.current && !busyRef.current)
          adoptProject(saved);
      })
      .catch(() => {
        if (!cancelled)
          notify(
            "The last project could not be reopened. Your saved projects are still available.",
            true,
          );
      });
    return () => {
      cancelled = true;
    };
  }, [initialRecord.project.id, initialProjects, adoptProject, notify]);
  useEffect(() => {
    const keyboard = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setModal({ type: "search" });
      }
      if (event.key === "Escape") {
        setProjectMenu(false);
        setMobileNav(false);
      }
    };
    const unload = (event: BeforeUnloadEvent) => {
      if (dirtyRef.current || busyRef.current) {
        event.preventDefault();
        event.returnValue = "";
      }
    };
    document.addEventListener("keydown", keyboard);
    window.addEventListener("beforeunload", unload);
    return () => {
      document.removeEventListener("keydown", keyboard);
      window.removeEventListener("beforeunload", unload);
    };
  }, []);
  const commit = useCallback(
    async (command: Command, message?: string): Promise<boolean> => {
      if (busyRef.current) {
        notify("A save is already in progress. Try again in a moment.");
        return false;
      }
      busyRef.current = true;
      setBusy(true);
      try {
        const current = recordRef.current;
        const response = await fetch(`/api/projects/${current.project.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ revision: current.revision, command }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Unable to save.");
        updateRecord(data);
        if (message) notify(message);
        return true;
      } catch (e) {
        notify(
          e instanceof Error ? e.message : "Could not save. Please retry.",
          true,
        );
        return false;
      } finally {
        busyRef.current = false;
        setBusy(false);
      }
    },
    [updateRecord, notify],
  );
  const generate = useCallback(
    async (
      input: {
        sceneId: string;
        direction: string;
        openingLine: string;
        speaker: string;
        mode: "beat" | "choices" | "run";
        activeTakeId?: string;
      },
      signal?: AbortSignal,
    ): Promise<string[]> => {
      if (!providerConnected) {
        notify(
          "Claude is not connected yet. Manual takes are fully available.",
        );
        setModal({ type: "settings" });
        return [];
      }
      if (busyRef.current) return [];
      busyRef.current = true;
      setBusy(true);
      try {
        const current = recordRef.current;
        const response = await fetch(
          `/api/projects/${current.project.id}/assist`,
          {
            method: "POST",
            signal,
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ...input, revision: current.revision }),
          },
        );
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Generation failed.");
        updateRecord(data);
        notify(
          `${data.takeIds.length} new proposal${data.takeIds.length === 1 ? "" : "s"}. Nothing is canon until you pin it.`,
        );
        return data.takeIds;
      } catch (e) {
        if (e instanceof Error && e.name === "AbortError")
          notify(
            "Held. No writing was replaced. Any completed proposal will appear on reload.",
          );
        else
          notify(
            e instanceof Error ? e.message : "Could not generate a proposal.",
            true,
          );
        return [];
      } finally {
        busyRef.current = false;
        setBusy(false);
      }
    },
    [providerConnected, updateRecord, notify],
  );
  const currentName =
    navigation.find((n) => n.id === view)?.label ||
    (view === "projects" ? "All projects" : "Workspace settings");
  return (
    <RoomContext.Provider
      value={{
        project,
        revision: record.revision,
        projects,
        view,
        busy,
        providerConnected,
        dirty,
        selectedSceneId,
        setSelectedSceneId,
        setDirty: markDirty,
        navigate,
        openModal: setModal,
        closeModal: () => setModal(null),
        commit,
        notify,
        switchProject,
        adoptProject,
        refreshProjects,
        generate,
      }}
    >
      <div className="app-shell">
        {mobileNav && (
          <div className="nav-scrim" onClick={() => setMobileNav(false)} />
        )}
        <aside className={`sidebar ${mobileNav ? "mobile-open" : ""}`}>
          <button
            className="brand"
            onClick={() => navigate("overview")}
            aria-label="Story Room overview"
          >
            <span className="brand-mark">
              <svg viewBox="0 0 30 34" fill="none" aria-hidden="true">
                <path
                  d="M4 30V6a2 2 0 0 1 2-2h17v26"
                  stroke="currentColor"
                  strokeWidth="1.7"
                />
                <path
                  d="m10 30 13 0V4L10 8v22Z"
                  fill="currentColor"
                  opacity=".2"
                />
                <path
                  d="M10 30V8l13-4M1 30h27"
                  stroke="currentColor"
                  strokeWidth="1.7"
                />
                <path
                  d="M17 18v3"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                />
              </svg>
            </span>
            <span>
              story room<span className="brand-period">.</span>
            </span>
          </button>
          <div className="sidebar-project-wrap">
            <button
              className="sidebar-project"
              onClick={() => setProjectMenu(!projectMenu)}
              aria-expanded={projectMenu}
            >
              <span className="project-mini-icon">
                <BookOpen size={17} />
              </span>
              <span className="sidebar-project-text">
                <small>CURRENT PROJECT</small>
                <strong>{project.title}</strong>
              </span>
              <ChevronDown size={13} />
            </button>
            {projectMenu && (
              <div className="project-dropdown">
                <p>YOUR PROJECTS</p>
                {projects.map((p) => (
                  <button key={p.id} onClick={() => void switchProject(p.id)}>
                    <BookOpen size={15} />
                    <span>{p.title}</span>
                    {p.id === project.id && <Check size={14} />}
                  </button>
                ))}
                <button
                  onClick={() => {
                    setProjectMenu(false);
                    setModal({ type: "project" });
                  }}
                >
                  <Plus size={15} />
                  New project
                </button>
              </div>
            )}
          </div>
          <p className="nav-section-label">YOUR STORY</p>
          <nav className="primary-navigation" aria-label="Project workspaces">
            {navigation.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                className={`nav-item ${view === id ? "active" : ""} ${id === "directing" ? "directing-nav" : ""}`}
                onClick={() => navigate(id)}
                title={label}
              >
                <Icon size={18} strokeWidth={1.65} />
                <span>{label}</span>
                {id === "directing" && (
                  <span className="nav-spark">
                    <Sparkles size={12} />
                  </span>
                )}
                {view === id && id !== "directing" && (
                  <span className="nav-active-dot" />
                )}
              </button>
            ))}
          </nav>
          <div className="nav-divider" />
          <nav className="utility-navigation" aria-label="Workspace">
            <button
              className={`nav-item ${view === "projects" ? "active" : ""}`}
              onClick={() => navigate("projects")}
            >
              <FolderOpen size={18} strokeWidth={1.65} />
              <span>All projects</span>
            </button>
            <button
              className={`nav-item ${view === "settings" ? "active" : ""}`}
              onClick={() => navigate("settings")}
            >
              <Settings2 size={18} strokeWidth={1.65} />
              <span>Workspace settings</span>
            </button>
          </nav>
          <div className="sidebar-bottom">
            <div className="sidebar-note">
              <Sparkles size={20} strokeWidth={1.2} />
              <p>
                Make room for
                <br />
                <em>the unexpected.</em>
              </p>
              <span>You direct. The possibilities follow.</span>
            </div>
            <button
              className="sidebar-help"
              onClick={() => navigate("settings")}
            >
              <CircleHelp size={16} />
              <span>A little help</span>
              <ArrowUpRight size={13} />
            </button>
            <div className="workspace-profile">
              <span className="profile-avatar">S</span>
              <span>
                <strong>Your workspace</strong>
                <small>A place to make things</small>
              </span>
              <ChevronDown size={13} />
            </div>
          </div>
        </aside>
        <div className="main-shell">
          <header className="topbar">
            <button
              className="icon-button mobile-menu-button"
              aria-label="Open navigation"
              onClick={() => setMobileNav(!mobileNav)}
            >
              <Menu size={20} />
            </button>
            <div className="breadcrumb">
              <FolderClosed size={15} />
              <button onClick={() => navigate("overview")}>
                {project.title}
              </button>
              <ChevronRight size={12} />
              <span>{currentName}</span>
            </div>
            <div className="topbar-actions">
              <span className={`save-status ${dirty ? "unsaved" : ""}`}>
                {busy ? (
                  <LoaderCircle size={14} className="spin" />
                ) : dirty ? (
                  <span className="unsaved-dot" />
                ) : (
                  <CloudCheck size={15} />
                )}
                <span>
                  {busy
                    ? "Working…"
                    : dirty
                      ? "Unsaved edits"
                      : "All changes saved"}
                </span>
              </span>
              <button
                className="search-trigger"
                aria-label="Search project (Control K)"
                onClick={() => setModal({ type: "search" })}
              >
                <Search size={17} />
                <kbd>⌘ K</kbd>
              </button>
              <span className="topbar-divider" />
              <Button
                className="export-top-button"
                onClick={() => setModal({ type: "export" })}
              >
                <Download size={15} />
                <span>
                  Export<span className="export-word"> project</span>
                </span>
              </Button>
            </div>
          </header>
          <main
            className={`page-content ${view === "overview" ? "overview-content" : ""}`}
            key={project.id}
          >
            {view === "overview" && <Overview />}
            {view === "script" && <ScriptView />}
            {view === "characters" && <CharactersView />}
            {view === "canon" && <CanonView />}
            {view === "directing" && <DirectingRoom />}
            {view === "shots" && <ShotsView />}
            {view === "assets" && <AssetsView />}
            {view === "projects" && <ProjectsView />}
            {view === "settings" && <SettingsView />}
          </main>
        </div>
      </div>
      {modal && <RoomDialogs modal={modal} />}
      {toast && (
        <div
          className={`toast ${toast.error ? "error" : ""}`}
          role={toast.error ? "alert" : "status"}
        >
          <span>
            {toast.error ? <CircleHelp size={18} /> : <Check size={18} />}
          </span>
          <p>{toast.message}</p>
          <button
            aria-label="Dismiss notification"
            onClick={() => setToast(null)}
          >
            <X size={16} />
          </button>
        </div>
      )}
    </RoomContext.Provider>
  );
}
