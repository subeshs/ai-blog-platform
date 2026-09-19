'use client';

import React, { useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { Search } from 'lucide-react';

interface BlogSearchProps {
  defaultValue?: string;
  categorySlug?: string;
}

export function BlogSearch({ defaultValue = '', categorySlug }: BlogSearchProps) {
  const router = useRouter();
  const [searchTerm, setSearchTerm] = useState(defaultValue);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (categorySlug) params.set('category', categorySlug);
    if (searchTerm.trim()) params.set('search', searchTerm.trim());

    const queryString = params.toString() ? `?${params.toString()}` : '';
    router.push(`/blog${queryString}`);
  };

  return (
    <form onSubmit={handleSubmit} className="relative w-full md:w-72">
      <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-400" />
      <input
        type="text"
        value={searchTerm}
        onChange={(e) => setSearchTerm(e.target.value)}
        placeholder="Search dispatches..."
        className="w-full pl-10 pr-4 py-2 rounded-xl text-sm bg-zinc-50 dark:bg-zinc-900 border border-zinc-200 dark:border-zinc-800 text-zinc-900 dark:text-zinc-100 placeholder-zinc-400 focus:outline-none focus:ring-2 focus:ring-zinc-400 transition-colors"
      />
    </form>
  );
}
