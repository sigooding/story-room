import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";

export const metadata: Metadata = {
  title: "Story Room — Make room for your story",
  icons: { icon: "/icon.svg" },
  description:
    "A thoughtful workspace for writing stories, exploring scenes, and bringing your world into focus. Your story. Your call.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
