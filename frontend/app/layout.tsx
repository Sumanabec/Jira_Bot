import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Jira Assistant",
  description: "Work with Jira in natural language",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
