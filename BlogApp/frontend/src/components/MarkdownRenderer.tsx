'use client';

import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { slugify } from '@/lib/utils';

interface MarkdownRendererProps {
  content: string;
}

export function MarkdownRenderer({ content }: MarkdownRendererProps) {
  return (
    <div className="prose dark:prose-invert max-w-none text-zinc-800 dark:text-zinc-200">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ node, ...props }) => {
            const text = String(props.children);
            const id = slugify(text);
            return (
              <h1
                id={id}
                className="font-serif text-3xl sm:text-4xl font-black tracking-tight text-zinc-900 dark:text-zinc-50 mt-12 mb-6 border-b border-zinc-200 dark:border-zinc-800 pb-4"
                {...props}
              />
            );
          },
          h2: ({ node, ...props }) => {
            const text = String(props.children);
            const id = slugify(text);
            return (
              <h2
                id={id}
                className="font-serif text-2xl sm:text-3xl font-bold tracking-tight text-zinc-900 dark:text-zinc-100 mt-10 mb-4 scroll-mt-20"
                {...props}
              />
            );
          },
          h3: ({ node, ...props }) => {
            const text = String(props.children);
            const id = slugify(text);
            return (
              <h3
                id={id}
                className="font-serif text-xl sm:text-2xl font-bold text-zinc-900 dark:text-zinc-100 mt-8 mb-3 scroll-mt-20"
                {...props}
              />
            );
          },
          p: ({ node, ...props }) => (
            <p className="text-base sm:text-lg leading-relaxed text-zinc-700 dark:text-zinc-300 mb-6 font-normal" {...props} />
          ),
          blockquote: ({ node, ...props }) => (
            <blockquote
              className="border-l-4 border-zinc-900 dark:border-zinc-100 pl-6 my-8 italic font-serif text-lg sm:text-xl text-zinc-800 dark:text-zinc-200 bg-zinc-50/70 dark:bg-zinc-900/40 py-4 rounded-r-xl"
              {...props}
            />
          ),
          ul: ({ node, ...props }) => (
            <ul className="list-disc list-outside pl-6 mb-6 space-y-2 text-zinc-700 dark:text-zinc-300" {...props} />
          ),
          ol: ({ node, ...props }) => (
            <ol className="list-decimal list-outside pl-6 mb-6 space-y-2 text-zinc-700 dark:text-zinc-300" {...props} />
          ),
          li: ({ node, ...props }) => (
            <li className="leading-relaxed pl-1" {...props} />
          ),
          code: ({ node, className, children, ...props }: any) => {
            const match = /language-(\w+)/.exec(className || '');
            const isInline = !match && !String(children).includes('\n');
            if (isInline) {
              return (
                <code
                  className="font-mono text-xs sm:text-sm px-1.5 py-0.5 rounded bg-zinc-100 dark:bg-zinc-800 text-pink-600 dark:text-pink-400 font-medium"
                  {...props}
                >
                  {children}
                </code>
              );
            }
            return (
              <div className="relative my-6 rounded-xl overflow-hidden border border-zinc-200 dark:border-zinc-800 bg-[#151518]">
                {match && (
                  <div className="px-4 py-1.5 bg-[#1e1e23] border-b border-zinc-800/80 text-[11px] font-mono text-zinc-400 uppercase tracking-wider">
                    {match[1]}
                  </div>
                )}
                <pre className="p-4 overflow-x-auto text-xs sm:text-sm font-mono text-zinc-200 leading-relaxed">
                  <code {...props}>{children}</code>
                </pre>
              </div>
            );
          },
          a: ({ node, href, ...props }) => {
            const isExternal = href?.startsWith('http');
            return (
              <a
                href={href}
                className="font-medium text-indigo-600 dark:text-indigo-400 underline decoration-indigo-300 dark:decoration-indigo-700 underline-offset-4 hover:decoration-indigo-600 dark:hover:decoration-indigo-300 transition-colors"
                target={isExternal ? '_blank' : undefined}
                rel={isExternal ? 'noopener noreferrer' : undefined}
                {...props}
              />
            );
          },
          table: ({ node, ...props }) => (
            <div className="overflow-x-auto my-8 border border-zinc-200 dark:border-zinc-800 rounded-xl">
              <table className="w-full text-left text-sm" {...props} />
            </div>
          ),
          th: ({ node, ...props }) => (
            <th className="px-4 py-3 bg-zinc-100 dark:bg-zinc-800/60 font-semibold text-zinc-900 dark:text-zinc-100 border-b border-zinc-200 dark:border-zinc-800" {...props} />
          ),
          td: ({ node, ...props }) => (
            <td className="px-4 py-3 border-b border-zinc-100 dark:border-zinc-800/40 text-zinc-700 dark:text-zinc-300" {...props} />
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
