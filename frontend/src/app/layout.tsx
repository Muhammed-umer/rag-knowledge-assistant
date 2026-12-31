import type { Metadata } from "next";
import { ClerkProvider } from "@clerk/nextjs";
import { DemoSessionProvider } from "@/components/auth/DemoSessionProvider";
import "./globals.css";

export const metadata: Metadata = {
  title: "RAG Knowledge Assistant",
  description: "Production-minded RAG Knowledge Assistant with Gemini Embeddings and Nemotron Generation",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="bg-canvas text-ink antialiased selection:bg-accent selection:text-white">
        <ClerkProvider>
          <DemoSessionProvider>{children}</DemoSessionProvider>
        </ClerkProvider>
      </body>
    </html>
  );
}
