import type { Metadata, Viewport } from "next";
import "@fontsource/barlow/400.css";
import "@fontsource/barlow/500.css";
import "@fontsource/barlow/600.css";
import "@fontsource/barlow-condensed/600.css";
import "@fontsource/barlow-condensed/700.css";
import "@fontsource/barlow-condensed/800.css";
import { Header } from "@/components/Header";
import { Shards } from "@/components/Shards";
import "./globals.css";

export const metadata: Metadata = {
  title: "VLR Agent: draft agents like the pros",
  description: "Pick a map and your first agents. VLR Agent suggests the next pick from thousands of recent pro lineups.",
};
export const viewport: Viewport = { themeColor: "#0E151C" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Shards />
        <a className="skip" href="#main">Skip to the draft</a>
        <Header />
        <main id="main" className="pass">{children}</main>
      </body>
    </html>
  );
}
