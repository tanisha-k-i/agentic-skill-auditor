import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Agentic Skill-Tag Auditor",
  description: "Watch a LangGraph agent plan, retrieve evidence, critique skill tags and refine its verdict."
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
