import React from 'react';
import Link from 'next/link';
import { Shield, Sparkles, Terminal, BookOpen, ArrowRight } from 'lucide-react';

export const metadata = {
  title: 'Colophon & About',
  description: 'Editorial manifesto, architectural philosophy, and background of The Synthesis Journal.',
};

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto space-y-16 py-4">
      {/* Header */}
      <div className="border-b border-zinc-200 dark:border-zinc-800 pb-8 space-y-4">
        <span className="text-xs font-bold uppercase tracking-widest text-indigo-600 dark:text-indigo-400">
          Publication Colophon
        </span>
        <h1 className="font-serif text-3xl sm:text-5xl font-black tracking-tight text-zinc-900 dark:text-zinc-50">
          Interrogating Synthetic Reason & Systems Architecture
        </h1>
        <p className="font-serif text-lg sm:text-xl text-zinc-600 dark:text-zinc-300 leading-relaxed font-normal">
          The Synthesis is an independent publication exploring the bleeding edge of artificial cognition,
          distributed computing, and the emergence of autonomous software workflows.
        </p>
      </div>

      {/* Editorial Principles Grid */}
      <section className="space-y-8">
        <h2 className="font-serif text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
          Core Editorial Standards
        </h2>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div className="p-6 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-3">
            <div className="w-10 h-10 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
              <Shield className="w-5 h-5" />
            </div>
            <h3 className="font-serif text-lg font-bold text-zinc-900 dark:text-zinc-100">
              Rigorous Source Verification
            </h3>
            <p className="text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
              Every factual assertion and benchmark is grounded in primary literature, peer-reviewed preprints, or empirical codebase benchmarks cited directly in the sources module.
            </p>
          </div>

          <div className="p-6 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
              <Sparkles className="w-5 h-5" />
            </div>
            <h3 className="font-serif text-lg font-bold text-zinc-900 dark:text-zinc-100">
              AI Transparency
            </h3>
            <p className="text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
              As we prepare to integrate autonomous research agents in Phase 2, every synthesis will uphold transparent human editorial curation and provenance tracking.
            </p>
          </div>

          <div className="p-6 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-3">
            <div className="w-10 h-10 rounded-xl bg-amber-50 dark:bg-amber-950/60 text-amber-600 dark:text-amber-400 flex items-center justify-center">
              <Terminal className="w-5 h-5" />
            </div>
            <h3 className="font-serif text-lg font-bold text-zinc-900 dark:text-zinc-100">
              Reproducible Engineering
            </h3>
            <p className="text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
              Architecture essays feature concrete, production-ready code samples in Python, TypeScript, and SQL that engineers can evaluate and execute directly.
            </p>
          </div>

          <div className="p-6 rounded-2xl border border-zinc-200 dark:border-zinc-800 bg-zinc-50/50 dark:bg-zinc-900/30 space-y-3">
            <div className="w-10 h-10 rounded-xl bg-purple-50 dark:bg-purple-950/60 text-purple-600 dark:text-purple-400 flex items-center justify-center">
              <BookOpen className="w-5 h-5" />
            </div>
            <h3 className="font-serif text-lg font-bold text-zinc-900 dark:text-zinc-100">
              High-Density Typography
            </h3>
            <p className="text-sm text-zinc-600 dark:text-zinc-400 leading-relaxed">
              Designed specifically for long-form deep technical focus: distraction-free reading, serif typography, responsive layouts, and soothing dark modes.
            </p>
          </div>
        </div>
      </section>

      {/* Technology Stack Note */}
      <section className="border-t border-zinc-200 dark:border-zinc-800 pt-10 space-y-4">
        <h2 className="font-serif text-2xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100">
          Platform Architecture
        </h2>
        <p className="text-sm sm:text-base text-zinc-600 dark:text-zinc-400 leading-relaxed">
          The blog platform operates as a decoupled architecture:
        </p>
        <ul className="list-disc pl-6 space-y-2 text-sm text-zinc-600 dark:text-zinc-400">
          <li><strong>Frontend:</strong> Next.js 14 App Router, TypeScript, and Tailwind CSS.</li>
          <li><strong>Backend:</strong> Python 3.12, FastAPI, and Pydantic v2 validation.</li>
          <li><strong>Persistence:</strong> SQLAlchemy 2.0 with PostgreSQL and Alembic migrations.</li>
          <li><strong>Content:</strong> Pure Markdown storage with safe sanitization and syntax highlighting.</li>
        </ul>

        <div className="pt-4">
          <Link
            href="/blog"
            className="inline-flex items-center gap-2 font-semibold text-zinc-900 dark:text-zinc-100 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
          >
            Explore all dispatches <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </section>
    </div>
  );
}
