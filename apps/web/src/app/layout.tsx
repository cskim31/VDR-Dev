import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "InvestMatch VDR — Development Scaffold",
  description: "Private data-room foundation and optional diligence analysis.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
