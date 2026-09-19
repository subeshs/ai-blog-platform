'use client';

import React, { useEffect, useState } from 'react';
import { notFound } from 'next/navigation';
import { api } from '@/lib/api';
import { ArticleDetail } from '@/types';
import { ArticleForm } from '@/components/ArticleForm';

interface EditArticlePageProps {
  params: {
    id: string;
  };
}

export default function EditArticlePage({ params }: EditArticlePageProps) {
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    const articleId = Number(params.id);
    if (isNaN(articleId)) {
      setError(true);
      setLoading(false);
      return;
    }

    api.admin
      .getArticleById(articleId)
      .then((data) => {
        setArticle(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load article:', err);
        setError(true);
        setLoading(false);
      });
  }, [params.id]);

  if (loading) {
    return (
      <div className="p-12 text-center text-sm text-zinc-500">
        Loading dispatch for editing...
      </div>
    );
  }

  if (error || !article) {
    return notFound();
  }

  return <ArticleForm initialArticle={article} isEditing={true} />;
}
