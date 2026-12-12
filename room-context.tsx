"use client";
import { createContext, useContext } from "react";
import type {
  Project,
  Command,
  ProjectRecord,
  ProjectSummary,
} from "@/lib/model";
export type View =
  | "overview"
  | "script"
  | "characters"
  | "canon"
  | "directing"
  | "shots"
  | "assets"
  | "projects"
  | "settings";
export type ModalState = {
  type:
    | "project"
    | "scene"
    | "character"
    | "relationship"
    | "fact"
    | "thread"
    | "twist"
    | "shot"
    | "asset"
    | "knowledge"
    | "export"
    | "search"
    | "settings";
  id?: string;
} | null;
export type RoomContextValue = {
  project: Project;
  revision: number;
  projects: ProjectSummary[];
  view: View;
  busy: boolean;
  providerConnected: boolean;
  dirty: boolean;
  selectedSceneId: string;
  setSelectedSceneId: (id: string) => void;
  setDirty: (dirty: boolean) => void;
  navigate: (view: View, sceneId?: string) => void;
  openModal: (modal: NonNullable<ModalState>) => void;
  closeModal: () => void;
  commit: (command: Command, message?: string) => Promise<boolean>;
  notify: (message: string, error?: boolean) => void;
  switchProject: (id: string) => Promise<void>;
  adoptProject: (record: ProjectRecord) => void;
  refreshProjects: () => Promise<void>;
  generate: (
    input: {
      sceneId: string;
      direction: string;
      openingLine: string;
      speaker: string;
      mode: "beat" | "choices" | "run";
      activeTakeId?: string;
    },
    signal?: AbortSignal,
  ) => Promise<string[]>;
};
export const RoomContext = createContext<RoomContextValue | null>(null);
export function useRoom() {
  const ctx = useContext(RoomContext);
  if (!ctx) throw new Error("Missing Story Room context");
  return ctx;
}
