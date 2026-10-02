export type ArticleStatus = 'DRAFT' | 'PUBLISHED' | 'ARCHIVED' | 'AI_DRAFT';

export interface User {
  id: number;
  email: string;
  role: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
  description?: string | null;
  article_count?: number;
}

export interface Tag {
  id: number;
  name: string;
  slug: string;
  article_count?: number;
}

export interface Source {
  id?: number;
  article_id?: number;
  title: string;
  publisher?: string | null;
  url: string;
  published_at?: string | null;
}

export interface Article {
  id: number;
  title: string;
  slug: string;
  excerpt?: string | null;
  hero_image_url?: string | null;
  hero_image_alt?: string | null;
  hero_image_prompt?: string | null;
  category?: Category | null;
  tags: Tag[];
  author?: User | null;
  status: ArticleStatus;
  published_at?: string | null;
  created_at: string;
  reading_time_minutes: number;
}

export interface ArticleDetail extends Article {
  content_markdown: string;
  sources: Source[];
  seo_title?: string | null;
  seo_description?: string | null;
  canonical_url?: string | null;
  updated_at: string;
  related_articles?: Article[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ArchiveMonthGroup {
  month_name: string;
  month_number: number;
  count: number;
  articles: Article[];
}

export interface ArchiveYearGroup {
  year: number;
  count: number;
  months: ArchiveMonthGroup[];
}

export interface AdminStats {
  total_articles: number;
  published_articles: number;
  draft_articles: number;
  ai_draft_articles?: number;
  archived_articles: number;
  total_categories: number;
  total_tags: number;
  total_users: number;
}

export interface ArticleFormData {
  title: string;
  slug?: string;
  excerpt?: string;
  content_markdown: string;
  hero_image_url?: string;
  hero_image_alt?: string;
  hero_image_prompt?: string;
  category_id?: number | null;
  tag_ids?: number[];
  status?: ArticleStatus;
  sources?: {
    title: string;
    publisher?: string;
    url: string;
    published_at?: string;
  }[];
  seo_title?: string;
  seo_description?: string;
  canonical_url?: string;
}
