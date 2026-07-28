import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  metadataBase: new URL("https://career-canon.glasscurrent.chatgpt.site"),
  title: "Job Hunt — Michael Kushman",
  description:
    "A verified, searchable ledger of Michael Kushman's job applications, with additive compensation and work-mode figures.",
  openGraph: {
    title: "Job Hunt — Michael Kushman",
    description:
      "A verified job-application ledger with compensation and work-mode figures.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
