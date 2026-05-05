import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PRISM — Progressive Research Ideation",
  description: "Structured MCTS + 15D parallel validation for scientific ideation.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="topbar">
          <h1>
            PRISM <span className="sub">/ progressive research ideation via structured MCTS</span>
          </h1>
          <span className="muted">v0.1.0</span>
        </header>
        {children}
      </body>
    </html>
  );
}
