import { integer, jsonb, pgTable, text, timestamp } from "drizzle-orm/pg-core";
import type { Project } from "@/lib/model";

export const projects = pgTable("story_projects", {
  id: text("id").primaryKey(),
  document: jsonb("document").$type<Project>().notNull(),
  revision: integer("revision").notNull().default(1),
  createdAt: timestamp("created_at", { withTimezone: true })
    .defaultNow()
    .notNull(),
  updatedAt: timestamp("updated_at", { withTimezone: true })
    .defaultNow()
    .notNull(),
});

export const media = pgTable("story_media", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
  mimeType: text("mime_type").notNull(),
  data: text("data").notNull(),
  createdAt: timestamp("created_at", { withTimezone: true })
    .defaultNow()
    .notNull(),
});
