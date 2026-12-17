import type { Metadata } from "next";
import Nav from "@/components/Nav";
import "./globals.css";

export const metadata: Metadata = {
  title: "LuyenForge",
  description: "Daily practice for AI, cybersecurity, cloud architecture and business development",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full">
        <Nav />
        <main className="mx-auto max-w-[1500px] px-5 pb-16">{children}</main>
      </body>
    </html>
  );
}
