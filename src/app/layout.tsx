import type { Metadata } from "next";
import { Outfit, Space_Grotesk } from "next/font/google";
import "./globals.css";
import { Navbar } from "@/components/layout/Navbar";
import { TopBanner } from "@/components/layout/TopBanner";
import { Footer } from "@/components/layout/Footer";
import { SmoothScroll } from "@/components/ui/smooth-scroll";
import { ClerkProvider } from '@clerk/nextjs'

const outfit = Outfit({
  subsets: ["latin"],
  variable: "--font-outfit",
});
const spaceGrotesk = Space_Grotesk({
  subsets: ["latin"],
  variable: "--font-space-grotesk",
});

export const metadata: Metadata = {
  title: "AI7 | Simulating Tomorrow's Biology",
  description: "Digital Bioreactor. Virtual R&D. Target Discovery Pipeline. AI-powered biotech simulation.",
  icons: {
    icon: "/favicon.png",
    shortcut: "/favicon.png",
    apple: "/favicon.png",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <ClerkProvider publishableKey={process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY || "pk_test_c3VwZXItbGFtYi04My5jbGVyay5hY2NvdW50cy5kZXYk"}>
      <html lang="en" className="dark">
        <body
          className={`${outfit.variable} ${spaceGrotesk.variable} antialiased bg-background text-foreground flex flex-col min-h-screen font-sans selection:bg-primary/30 selection:text-primary-foreground`}
        >
          <SmoothScroll>
            <TopBanner />
            <Navbar />
            <main className="flex-grow pt-16">
              {children}
            </main>
            <Footer />
          </SmoothScroll>
        </body>
      </html>
    </ClerkProvider>
  );
}
