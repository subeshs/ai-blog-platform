import React from 'react';
import Link from 'next/link';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { cn } from '@/lib/utils';

interface PaginationProps {
  currentPage: number;
  totalPages: number;
  baseUrl?: string;
  onPageChange?: (page: number) => void;
}

export function Pagination({
  currentPage,
  totalPages,
  baseUrl,
  onPageChange,
}: PaginationProps) {
  if (totalPages <= 1) return null;

  const pages = Array.from({ length: totalPages }, (_, i) => i + 1);

  const renderPageButton = (page: number) => {
    const isCurrent = page === currentPage;
    const commonClasses = cn(
      'inline-flex items-center justify-center w-9 h-9 rounded-lg text-sm font-medium transition-colors',
      isCurrent
        ? 'bg-zinc-900 text-white dark:bg-white dark:text-zinc-900 shadow-xs'
        : 'text-zinc-700 dark:text-zinc-300 hover:bg-zinc-100 dark:hover:bg-zinc-800'
    );

    if (baseUrl) {
      const url = page === 1 ? baseUrl : `${baseUrl}?page=${page}`;
      return (
        <Link key={page} href={url} className={commonClasses} aria-current={isCurrent ? 'page' : undefined}>
          {page}
        </Link>
      );
    }

    return (
      <button
        key={page}
        onClick={() => onPageChange?.(page)}
        className={commonClasses}
        aria-current={isCurrent ? 'page' : undefined}
      >
        {page}
      </button>
    );
  };

  return (
    <nav className="flex items-center justify-center space-x-1 sm:space-x-2 my-10" aria-label="Pagination">
      {/* Previous */}
      {baseUrl ? (
        <Link
          href={currentPage > 1 ? (currentPage === 2 ? baseUrl : `${baseUrl}?page=${currentPage - 1}`) : '#'}
          className={cn(
            'inline-flex items-center justify-center w-9 h-9 rounded-lg border border-zinc-200 dark:border-zinc-800 text-zinc-700 dark:text-zinc-300 transition-colors',
            currentPage <= 1
              ? 'opacity-40 pointer-events-none cursor-not-allowed'
              : 'hover:bg-zinc-100 dark:hover:bg-zinc-800'
          )}
          aria-disabled={currentPage <= 1}
        >
          <ChevronLeft className="w-4 h-4" />
        </Link>
      ) : (
        <button
          onClick={() => onPageChange?.(currentPage - 1)}
          disabled={currentPage <= 1}
          className={cn(
            'inline-flex items-center justify-center w-9 h-9 rounded-lg border border-zinc-200 dark:border-zinc-800 text-zinc-700 dark:text-zinc-300 transition-colors',
            currentPage <= 1
              ? 'opacity-40 cursor-not-allowed'
              : 'hover:bg-zinc-100 dark:hover:bg-zinc-800'
          )}
        >
          <ChevronLeft className="w-4 h-4" />
        </button>
      )}

      {/* Page Numbers */}
      {pages.map((p) => renderPageButton(p))}

      {/* Next */}
      {baseUrl ? (
        <Link
          href={currentPage < totalPages ? `${baseUrl}?page=${currentPage + 1}` : '#'}
          className={cn(
            'inline-flex items-center justify-center w-9 h-9 rounded-lg border border-zinc-200 dark:border-zinc-800 text-zinc-700 dark:text-zinc-300 transition-colors',
            currentPage >= totalPages
              ? 'opacity-40 pointer-events-none cursor-not-allowed'
              : 'hover:bg-zinc-100 dark:hover:bg-zinc-800'
          )}
          aria-disabled={currentPage >= totalPages}
        >
          <ChevronRight className="w-4 h-4" />
        </Link>
      ) : (
        <button
          onClick={() => onPageChange?.(currentPage + 1)}
          disabled={currentPage >= totalPages}
          className={cn(
            'inline-flex items-center justify-center w-9 h-9 rounded-lg border border-zinc-200 dark:border-zinc-800 text-zinc-700 dark:text-zinc-300 transition-colors',
            currentPage >= totalPages
              ? 'opacity-40 cursor-not-allowed'
              : 'hover:bg-zinc-100 dark:hover:bg-zinc-800'
          )}
        >
          <ChevronRight className="w-4 h-4" />
        </button>
      )}
    </nav>
  );
}
