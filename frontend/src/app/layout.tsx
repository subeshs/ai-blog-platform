import type { Metadata } from 'next';
import './globals.css';
import { Navbar } from '@/components/Navbar';
import { Footer } from '@/components/Footer';
import { WebsiteJsonLd } from '@/components/JsonLd';

export const metadata: Metadata = {
  title: {
    default: 'The Synthesis — Journal of Synthetic Intelligence & Systems',
    template: '%s | The Synthesis Journal',
  },
  description:
    'An independent technical publication investigating synthetic reasoning, autonomous agent architectures, and high-performance computing.',
  keywords: [
    'Artificial Intelligence',
    'Machine Learning',
    'Autonomous Agents',
    'FastAPI',
    'Next.js',
    'Systems Architecture',
    'Reasoning Models',
  ],
  authors: [{ name: 'Editorial Staff' }],
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000'),
  openGraph: {
    title: 'The Synthesis — Journal of Synthetic Intelligence & Systems',
    description:
      'An independent technical publication investigating synthetic reasoning, autonomous agent architectures, and high-performance computing.',
    siteName: 'The Synthesis Journal',
    type: 'website',
    locale: 'en_US',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'The Synthesis Journal',
    description:
      'An independent technical publication investigating synthetic reasoning and systems architecture.',
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `
              try {
                const stored = localStorage.getItem('theme');
                const sysDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
                if (stored === 'dark' || (!stored && sysDark)) {
                  document.documentElement.classList.add('dark');
                } else {
                  document.documentElement.classList.remove('dark');
                }
              } catch (_) {}
            `,
          }}
        />
      </head>
      <body className="min-h-screen flex flex-col bg-white text-zinc-900 dark:bg-[#0b0b0d] dark:text-zinc-100">
        <WebsiteJsonLd />
        <Navbar />
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 sm:py-12">
          {children}
        </main>
        <Footer />
      </body>
    </html>
  );
}
