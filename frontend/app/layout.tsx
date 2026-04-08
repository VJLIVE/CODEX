import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "CodeX AI - Repository Code Analysis Tool",
  description: "Analyze GitHub repositories with AI. Clone any repo and ask questions about the code using local LLM powered by Ollama.",
  keywords: ["code analysis", "AI", "GitHub", "repository", "Ollama", "LLM", "code assistant"],
  authors: [{ name: "CodeX AI" }],
  creator: "CodeX AI",
  publisher: "CodeX AI",
  robots: "index, follow",
  openGraph: {
    type: "website",
    title: "CodeX AI - Repository Code Analysis Tool",
    description: "Analyze GitHub repositories with AI. Clone any repo and ask questions about the code using local LLM.",
    siteName: "CodeX AI",
  },
  twitter: {
    card: "summary_large_image",
    title: "CodeX AI - Repository Code Analysis Tool",
    description: "Analyze GitHub repositories with AI. Clone any repo and ask questions about the code.",
  },
  icons: {
    icon: [
      { url: "/favicon.svg", type: "image/svg+xml" },
    ],
    shortcut: "/favicon.svg",
    apple: "/favicon.svg",
  },
  manifest: "/site.webmanifest",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
