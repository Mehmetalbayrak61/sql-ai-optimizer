import type { Metadata } from "next";
import type { ReactNode } from "react";

import { LanguageProvider } from "@/lib/i18n";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI SQL Optimizer",
  description: "MSSQL performance tuning workspace powered by deterministic rules and AI analysis.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en" className="dark">
      <body>
        <LanguageProvider>{children}</LanguageProvider>
      </body>
    </html>
  );
}
