import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { Nav } from "@/components/Nav";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: "AgriSignal - Weather-Driven Agricultural Market Intelligence",
  description:
    "Quantitative risk intelligence for Kenya's export crop sector. Weather-driven supply risk, logistics risk, and price pressure signals.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className={`${inter.variable} antialiased`}>
        <Nav />
        <main className="min-h-screen pb-20 md:ml-56 md:pb-0">{children}</main>
      </body>
    </html>
  );
}
