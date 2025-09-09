import type { Metadata } from "next";
import { Inter, Cormorant_Garamond, Manrope } from "next/font/google";
import "./globals.css";
import { ThemeProvider } from "@/components/theme-provider";
import { MainNavigation } from "@/components/ui/main-navigation";
import { ToastProvider } from "@/components/ui/toast-provider";
import { QuantumModeProvider } from "@/contexts/QuantumModeContext";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const cormorantGaramond = Cormorant_Garamond({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
  style: ["normal", "italic"],
  variable: "--font-cormorant",
  display: "swap",
});

const manrope = Manrope({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700", "800"],
  variable: "--font-manrope",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://hodos.ai"),
  title: "HODOS AI Marketing - Ultra-Luxury Marketing Atelier",
  description:
    "Experience the pinnacle of marketing sophistication. The world's most exclusive AI marketing platform with ultra-luxury design and 65+ AI agents working in perfect harmony.",
  keywords:
    "AI marketing, user-friendly platform, revolutionary UI, HODOS, artificial intelligence, marketing automation, enterprise software, luxury design",
  authors: [{ name: "HODOS AI Marketing" }],
  openGraph: {
    title: "HODOS AI Marketing - Ultra-Luxury Marketing Atelier",
    description:
      "Enter the world's most exclusive marketing atelier. Ultra-luxury design meets unparalleled AI sophistication with 65+ agents crafting your success.",
    type: "website",
    locale: "en_US",
    siteName: "HODOS AI Marketing",
    images: [
      {
        url: "/og-luxury-platform.jpg",
        width: 1200,
        height: 630,
        alt: "HODOS AI Marketing - Revolutionary User-Friendly Platform",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "HODOS AI Marketing - Ultra-Luxury Marketing Atelier",
    description:
      "The world's most exclusive AI marketing platform with ultra-luxury sophistication and divine craftsmanship.",
    images: ["/og-luxury-platform.jpg"],
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${inter.variable} ${cormorantGaramond.variable} ${manrope.variable} ultra-luxury`}
    >
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
      </head>
      <body
        className={`${manrope.className} font-body antialiased bg-obsidian text-ivory`}
      >
        <QuantumModeProvider>
          <ThemeProvider>
            <ToastProvider>
              {/* Ultra-Luxury Background */}
              <div className="fixed inset-0 -z-10 gradient-living-obsidian opacity-8" />
              <div className="fixed inset-0 -z-10 gradient-obsidian-glow opacity-20" />

              {/* Ambient Background Noise */}
              <div
                className="fixed inset-0 -z-10 opacity-[0.015]"
                style={{
                  backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 400 400' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E")`,
                  backgroundSize: "100px 100px",
                }}
              />

              {/* Main Navigation System */}
              <MainNavigation />

              {/* Main Content */}
              <div className="relative min-h-screen">{children}</div>

              {/* Luxury Cursor Follow Effect */}
              <div
                id="cursor-glow"
                className="fixed pointer-events-none -z-10 transition-opacity duration-300 opacity-0"
              >
                <div className="absolute -top-4 -left-4 w-8 h-8 rounded-full bg-gradient-radial from-[hsl(var(--gold)/0.1)] via-[hsl(var(--gold)/0.05)] to-transparent blur-md" />
              </div>
            </ToastProvider>
          </ThemeProvider>
        </QuantumModeProvider>

        {/* Luxury Cursor Script */}
        <script
          dangerouslySetInnerHTML={{
            __html: `
            (function() {
              if (typeof document === 'undefined') return;
              const cursorGlow = document.getElementById('cursor-glow');
              if (!cursorGlow) return;
              
              let mouseX = 0;
              let mouseY = 0;
              let cursorX = 0;
              let cursorY = 0;
              
              document.addEventListener('mousemove', (e) => {
                mouseX = e.clientX;
                mouseY = e.clientY;
                cursorGlow.style.opacity = '1';
              });
              
              document.addEventListener('mouseleave', () => {
                cursorGlow.style.opacity = '0';
              });
              
              function updateCursor() {
                cursorX += (mouseX - cursorX) * 0.1;
                cursorY += (mouseY - cursorY) * 0.1;
                cursorGlow.style.transform = 'translate(' + cursorX + 'px, ' + cursorY + 'px)';
                requestAnimationFrame(updateCursor);
              }
              
              updateCursor();
            })();
          `,
          }}
        />
      </body>
    </html>
  );
}
