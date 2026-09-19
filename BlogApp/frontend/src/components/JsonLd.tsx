import React from 'react';
import { ArticleDetail } from '@/types';

interface ArticleJsonLdProps {
  article: ArticleDetail;
  siteUrl?: string;
}

export function ArticleJsonLd({ article, siteUrl = 'https://journal.io' }: ArticleJsonLdProps) {
  const jsonLd = {
    '@context': 'https://schema.org',
    '@type': 'BlogPosting',
    headline: article.seo_title || article.title,
    description: article.seo_description || article.excerpt,
    image: article.hero_image_url ? [article.hero_image_url] : [],
    datePublished: article.published_at || article.created_at,
    dateModified: article.updated_at,
    author: {
      '@type': 'Person',
      name: article.author?.email.split('@')[0] || 'Editorial Staff',
    },
    publisher: {
      '@type': 'Organization',
      name: 'The Synthesis Journal',
      logo: {
        '@type': 'ImageObject',
        url: `${siteUrl}/icon.png`,
      },
    },
    mainEntityOfPage: {
      '@type': 'WebPage',
      '@id': `${siteUrl}/blog/${article.slug}`,
    },
  };

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
    />
  );
}

export function WebsiteJsonLd({ siteUrl = 'https://journal.io' }: { siteUrl?: string }) {
  const jsonLd = {
    '@context': 'https://schema.org',
    '@type': 'WebSite',
    name: 'The Synthesis Journal',
    url: siteUrl,
    description: 'A technical publication interrogating synthetic cognition and systems engineering.',
    potentialAction: {
      '@type': 'SearchAction',
      target: `${siteUrl}/blog?search={search_term_string}`,
      'query-input': 'required name=search_term_string',
    },
  };

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
    />
  );
}
