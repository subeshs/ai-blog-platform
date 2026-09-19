import os
import sys
from datetime import datetime, timezone, timedelta

# Ensure backend root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import SessionLocal, engine, Base
from app.models.user import User
from app.models.category import Category
from app.models.tag import Tag
from app.models.article import Article, ArticleStatus, Source
from app.services.article_service import calculate_reading_time, generate_excerpt, generate_unique_slug
from app.services.auth_service import hash_password


def seed_database():
    print("Creating all tables if not present...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print("Seeding initial users...")
        admin_user = db.query(User).filter(User.email == "admin@journal.io").first()
        if not admin_user:
            admin_user = User(
                email="admin@journal.io",
                password_hash=hash_password("admin12345"),
                role="admin",
                created_at=datetime.now(timezone.utc) - timedelta(days=60),
            )
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)
        else:
            admin_user.password_hash = hash_password("admin12345")
            db.commit()

        vance_user = db.query(User).filter(User.email == "alexander.vance@journal.io").first()
        if not vance_user:
            vance_user = User(
                email="alexander.vance@journal.io",
                password_hash=hash_password("admin12345"),
                role="admin",
                created_at=datetime.now(timezone.utc) - timedelta(days=60),
            )
            db.add(vance_user)
            db.commit()
            db.refresh(vance_user)
        else:
            vance_user.password_hash = hash_password("admin12345")
            db.commit()

        print("Seeding categories...")
        categories_data = [
            {
                "name": "Artificial Intelligence",
                "slug": "artificial-intelligence",
                "description": "Deep investigations into neural architectures, generative models, and agentic workflows.",
            },
            {
                "name": "Systems Architecture",
                "slug": "systems-architecture",
                "description": "Engineering robust, distributed platforms and microservices that scale under pressure.",
            },
            {
                "name": "Cognitive Science",
                "slug": "cognitive-science",
                "description": "The intersection of human cognition, synthetic reasoning, and neural interfaces.",
            },
            {
                "name": "Future of Computing",
                "slug": "future-of-computing",
                "description": "Exploring quantum mechanics, neuromorphic hardware, and post-silicon computation.",
            },
        ]

        categories = {}
        for c in categories_data:
            cat = db.query(Category).filter(Category.slug == c["slug"]).first()
            if not cat:
                cat = Category(**c)
                db.add(cat)
                db.commit()
                db.refresh(cat)
            categories[c["slug"]] = cat

        print("Seeding tags...")
        tags_data = [
            {"name": "Autonomous Agents", "slug": "autonomous-agents"},
            {"name": "Neural Networks", "slug": "neural-networks"},
            {"name": "Next.js", "slug": "nextjs"},
            {"name": "FastAPI", "slug": "fastapi"},
            {"name": "Distributed Systems", "slug": "distributed-systems"},
            {"name": "LLM Reasoning", "slug": "llm-reasoning"},
            {"name": "Production Engineering", "slug": "production-engineering"},
        ]

        tags = {}
        for t in tags_data:
            tag = db.query(Tag).filter(Tag.slug == t["slug"]).first()
            if not tag:
                tag = Tag(**t)
                db.add(tag)
                db.commit()
                db.refresh(tag)
            tags[t["slug"]] = tag

        now = datetime.now(timezone.utc)

        print("Seeding rich editorial articles...")
        articles_data = [
            {
                "title": "The Architecture of Synthetic Reasoning: Beyond Autoregressive Generation",
                "slug": "architecture-of-synthetic-reasoning-beyond-autoregressive-generation",
                "category": categories["artificial-intelligence"],
                "tags": [tags["autonomous-agents"], tags["neural-networks"], tags["llm-reasoning"]],
                "status": ArticleStatus.PUBLISHED,
                "published_at": now - timedelta(days=2),
                "hero_image_url": "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?auto=format&fit=crop&w=1200&q=80",
                "hero_image_alt": "Abstract dynamic neural flow visualization in deep dark indigo tones",
                "seo_title": "The Architecture of Synthetic Reasoning | Journal",
                "seo_description": "An in-depth analysis of how synthetic reasoning engines are moving from simple next-token prediction to multi-step recursive deliberation.",
                "canonical_url": "https://journal.io/blog/architecture-of-synthetic-reasoning-beyond-autoregressive-generation",
                "content_markdown": """# The Architecture of Synthetic Reasoning

Modern artificial intelligence is experiencing an architectural inflection point. For nearly five years, scaling parameter counts and dataset tokens was the undisputed gospel of machine learning. Yet as frontier foundation models converge on standard linguistic benchmarks, the limitations of unconstrained **autoregressive decoding** have become impossible to ignore.

> *"The future of synthetic cognition does not lie simply in predicting the next token faster; it lies in deliberate tree-search exploration through cognitive state spaces before committing to an answer."*

## The Flaw in Pure Left-to-Right Sampling

Standard autoregressive Transformers generate text sequentially:

$$P(w_1, w_2, \\dots, w_n) = \\prod_{i=1}^n P(w_i \\mid w_1, \\dots, w_{i-1})$$

When faced with intricate logic, mathematical induction, or systems design, a model forced to commit to token $w_i$ in constant time per layer inevitably hallucinates or paints itself into logical corners.

```python
# A conceptual view of heuristic deliberation vs greedy sampling
def deliberate_thought_step(state: CognitiveState, heuristic_evaluator):
    candidates = state.expand_hypotheses(branching_factor=5)
    scored_candidates = [
        (c, heuristic_evaluator.evaluate(c)) 
        for c in candidates
    ]
    # Prune suboptimal search paths using Monte Carlo beam evaluation
    return max(scored_candidates, key=lambda x: x[1])[0]
```

### Key Pillars of Modern Synthetic Reasoning:

1. **Process Supervision**: Rewarding intermediate steps rather than pure outcome accuracy.
2. **Recursive Self-Correction**: Empowering models to execute self-critique loops during inference.
3. **Dynamic Computation Budgets**: Allocating more compute tokens to difficult logical questions while answering trivial queries instantly.

## The Shift to Production Inference

Deploying reasoning models in production requires reimagining latency expectations. Where interactive chat demanded sub-50ms token latency, multi-agent deliberate synthesis welcomes 5-second thinking pauses in exchange for provably sound architectures.

As we look toward Phase 2 of automated publishing, integrating recursive verification pipelines will be the benchmark separating amateur scrapers from authoritative editorial systems.
""",
                "sources": [
                    {
                        "title": "Let's Verify Step by Step",
                        "publisher": "OpenAI Research",
                        "url": "https://arxiv.org/abs/2305.20050",
                        "published_at": now - timedelta(days=120),
                    },
                    {
                        "title": "Large Language Models as Tool-Equipped Autonomous Reasoners",
                        "publisher": "Stanford AI Lab",
                        "url": "https://stanford.edu/research/synthetic-reasoning",
                        "published_at": now - timedelta(days=45),
                    },
                ],
            },
            {
                "title": "Designing Resilient High-Throughput Event Streams in Modern Python",
                "slug": "designing-resilient-high-throughput-event-streams-python",
                "category": categories["systems-architecture"],
                "tags": [tags["fastapi"], tags["distributed-systems"], tags["production-engineering"]],
                "status": ArticleStatus.PUBLISHED,
                "published_at": now - timedelta(days=5),
                "hero_image_url": "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&fit=crop&w=1200&q=80",
                "hero_image_alt": "Server racks with ambient fiber optic lighting",
                "seo_title": "High-Throughput Event Streams in Python | Journal",
                "seo_description": "Architectural blueprints for asynchronous data ingestion and event pipelines with FastAPI and SQLAlchemy 2.0.",
                "canonical_url": "https://journal.io/blog/designing-resilient-high-throughput-event-streams-python",
                "content_markdown": """# Designing Resilient High-Throughput Event Streams

When architecting content ingestion pipelines for high-velocity editorial applications, handling burst traffic without degrading user-facing endpoints is essential.

Python's modern asynchronous ecosystem—anchored by **FastAPI**, **uvloop**, and **SQLAlchemy 2.0 Async**—delivers performance metrics that rival traditionally favored Go and Java stacks, provided connection pooling and concurrency boundaries are meticulously tuned.

## Eliminating the I/O Bottleneck

A common antipattern in Python web services is allowing worker processes to block on synchronous database roundtrips.

```python
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "postgresql+asyncpg://user:password@localhost:5432/blogdb"

engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_recycle=3600,
    pool_pre_ping=True
)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
```

### Design Principles for Sustainable Throughput:

* **Decouple Ingestion from Processing**: Ingest requests to a fast persistent broker before applying CPU-bound natural language transformations.
* **Idempotency Keys**: Guarantee that duplicate webhook events or automated retries never spawn phantom publications.
* **Strict Backpressure**: Protect downstream databases from saturation with token-bucket rate limiters.

By enforcing these invariants early, platforms scale effortlessly from modest personal journals to global content syndicates.
""",
                "sources": [
                    {
                        "title": "FastAPI: High performance, easy to learn, fast to code",
                        "publisher": "Tiangolo",
                        "url": "https://fastapi.tiangolo.com",
                        "published_at": now - timedelta(days=200),
                    },
                ],
            },
            {
                "title": "Neuromorphic Silicon and the Thermodynamics of Continuous Intelligence",
                "slug": "neuromorphic-silicon-thermodynamics-continuous-intelligence",
                "category": categories["future-of-computing"],
                "tags": [tags["neural-networks"], tags["autonomous-agents"]],
                "status": ArticleStatus.PUBLISHED,
                "published_at": now - timedelta(days=12),
                "hero_image_url": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=80",
                "hero_image_alt": "Microchip circuitry close-up illuminated by golden and cyan light",
                "seo_title": "Neuromorphic Silicon & Thermodynamics | Journal",
                "seo_description": "How event-driven spiking neural networks and analog compute substrates slash power budgets for persistent edge models.",
                "canonical_url": "https://journal.io/blog/neuromorphic-silicon-thermodynamics-continuous-intelligence",
                "content_markdown": """# Neuromorphic Silicon and Continuous Intelligence

The thermodynamic cost of intelligence is rapidly becoming the defining constraint of our era. A human brain operates at an astonishing **20 watts**, executing sensory integration, fine motor control, and creative problem solving with thermal dissipation that barely warms a mug of coffee.

By contrast, modern high-density accelerator clusters consume megawatts of power simply to sustain floating-point matrix multiplications.

## The Spiking Paradigm

In biological brains, neurons communicate via discrete, sparse electrical pulses—**spikes**—rather than continuous 16-bit tensors.

When an auditory or visual sensor registers no change, zero energy is expended. Neuromorphic architectures like Intel's Loihi and IBM's TrueNorth mirror this biological frugality.

> *"Computation should only occur when information arrives. In the absence of change, the processor should sleep at zero thermodynamic cost."*

### Why Event-Driven Edge Compute Matters:
1. **Always-On Auditory and Visual Perception** without draining portable batteries.
2. **Sub-millisecond Reflex Latencies** for autonomous navigation.
3. **On-Chip Continual Learning** without catastrophic forgetting.
""",
                "sources": [
                    {
                        "title": "A Review of Neuromorphic Computing Systems",
                        "publisher": "Nature Electronics",
                        "url": "https://nature.com/articles/neuromorphic-review",
                        "published_at": now - timedelta(days=180),
                    }
                ],
            },
            {
                "title": "The Next Generation of Web Rendering: React Server Components & Static Hybridization",
                "slug": "next-generation-web-rendering-rsc-static-hybridization",
                "category": categories["systems-architecture"],
                "tags": [tags["nextjs"], tags["production-engineering"]],
                "status": ArticleStatus.PUBLISHED,
                "published_at": now - timedelta(days=18),
                "hero_image_url": "https://images.unsplash.com/photo-1507238691740-187a5b1d37b8?auto=format&fit=crop&w=1200&q=80",
                "hero_image_alt": "Modern minimal workspace with laptop and notebook",
                "seo_title": "React Server Components & Static Hybridization | Journal",
                "seo_description": "Deconstructing Next.js App Router for optimal editorial performance, instantaneous page transitions, and minimal client bundles.",
                "canonical_url": "https://journal.io/blog/next-generation-web-rendering-rsc-static-hybridization",
                "content_markdown": """# The Next Generation of Web Rendering

Content publications have a unique performance mandate: pages must be instantly readable, have zero layout shift, render perfectly for search engine crawlers, yet feel dynamic with interactive reading controls, dark mode toggles, and live search.

The **Next.js App Router** with React Server Components (RSC) represents the modern solution to this dual requirement.

## Zero-Bundle-Size Markdown Parsing

In previous client-heavy architectures, heavy libraries like `markdown-it` or `rehype` were shipped directly to the browser, bloating client bundles by hundreds of kilobytes.

With React Server Components:
* Markdown parsing and syntax highlighting occur once on the server or at request time.
* The browser receives purely static, pre-rendered semantic HTML with zero JavaScript overhead for article bodies.
* Client components are isolated to interactive islands such as the theme switch and search modals.
""",
                "sources": [
                    {
                        "title": "Next.js App Router Documentation",
                        "publisher": "Vercel",
                        "url": "https://nextjs.org/docs/app",
                        "published_at": now - timedelta(days=90),
                    }
                ],
            },
            # DRAFT articles for admin demonstration
            {
                "title": "Draft: Autonomous Agent Orchestration with Telegram and Vector Stores",
                "slug": "draft-autonomous-agent-orchestration-telegram-vector-stores",
                "category": categories["artificial-intelligence"],
                "tags": [tags["autonomous-agents"], tags["llm-reasoning"]],
                "status": ArticleStatus.DRAFT,
                "published_at": None,
                "hero_image_url": "https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=1200&q=80",
                "hero_image_alt": "Matrix code background with emerald hues",
                "seo_title": "Autonomous Agent Orchestration Draft",
                "seo_description": "Draft post detailing the future Phase 2 integration of Telegram bots and automated editorial synthesis.",
                "canonical_url": None,
                "content_markdown": """# Autonomous Agent Orchestration with Telegram

This is a draft article outlining the upcoming Phase 2 architecture:

- **Topic Ingestion**: Subscribing to curated RSS feeds and academic papers.
- **Telegram Approval Queue**: Sending drafts to the editor's private Telegram channel with one-click 'Approve' or 'Revise' buttons.
- **Automated Publishing**: Scheduling publication slots to maximize reader engagement.

*Status: Under editorial revision.*
""",
                "sources": [],
            },
        ]

        for item in articles_data:
            existing = db.query(Article).filter(Article.slug == item["slug"]).first()
            if existing:
                continue

            sources_data = item.pop("sources", [])
            tags_list = item.pop("tags", [])
            cat = item.pop("category", None)

            reading_time = calculate_reading_time(item["content_markdown"])
            excerpt = generate_excerpt(item["content_markdown"])

            article = Article(
                title=item["title"],
                slug=item["slug"],
                excerpt=excerpt,
                content_markdown=item["content_markdown"],
                hero_image_url=item["hero_image_url"],
                hero_image_alt=item["hero_image_alt"],
                category_id=cat.id if cat else None,
                author_id=admin_user.id,
                status=item["status"],
                published_at=item["published_at"],
                reading_time_minutes=reading_time,
                seo_title=item["seo_title"],
                seo_description=item["seo_description"],
                canonical_url=item["canonical_url"],
            )

            article.tags = tags_list

            for s in sources_data:
                src = Source(
                    title=s["title"],
                    publisher=s.get("publisher"),
                    url=s["url"],
                    published_at=s.get("published_at"),
                )
                article.sources.append(src)

            db.add(article)

        db.commit()
        print("Database seeded successfully with editorial articles, categories, and tags!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
