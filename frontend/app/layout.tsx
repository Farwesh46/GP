import type { Metadata } from "next";
import "./globals.css";
import Providers from "./providers";
import Navbar from "../components/Navbar";

export const metadata: Metadata = {
  title: "BioNova AI — Scientific Literature Monitoring",
  description: "Powered by Agilisium Consulting",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="flex flex-col h-screen overflow-hidden">
        <Providers>
          <Navbar />
          <main className="flex-1 min-h-0">
            {children}
          </main>
        </Providers>
      </body>
    </html>
  );
}
