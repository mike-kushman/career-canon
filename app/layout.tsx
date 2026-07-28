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
  metadataBase: new URL("https://career-canon.openai.site"),
  title: "Career Canon — Michael Kushman",
  description:
    "Verified job applications, compensation ranges, work modes, and outcomes in one analytical ledger.",
  openGraph: {
    title: "Career Canon — Michael Kushman",
    description:
      "A verified job-application ledger turned into a salary and decision dashboard.",
    type: "website",
    images: [
      {
        url: "/og.png",
        width: 1659,
        height: 948,
        alt: "Career Canon salary and application analytics",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Career Canon — Michael Kushman",
    description:
      "Verified applications, compensation, place, and follow-through.",
    images: ["/og.png"],
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={`${geistSans.variable} ${geistMono.variable}`}>
        {children}
      </body>
    </html>
  );
}
