import json
import logging
from typing import List, Dict, Any, Optional
from app.config import settings
from app.providers.base import BaseAIProvider
from app.logger import log_llm_call

logger = logging.getLogger("blog_ai_service.universal_provider")


class UniversalAIProvider(BaseAIProvider):
    """
    Universal OpenAI-compatible provider supporting:
    - Google Gemini Free Tier (via OpenAI-compatible endpoint)
    - Groq Cloud Free Tier (Llama 3.3)
    - OpenRouter Free Models (:free tag)
    - DeepSeek (< $0.05 per 100 articles)
    - Local Ollama ($0 offline)
    - Realistic simulation fallback when AI_API_KEY is unset
    """

    def __init__(self):
        self.api_key = settings.AI_API_KEY.strip()
        self.base_url = settings.AI_BASE_URL.rstrip("/")
        self.tier1_model = settings.TIER1_MODEL
        self.tier2_model = settings.TIER2_MODEL
        self.allow_simulation = getattr(settings, "ALLOW_SIMULATION", False)

        self._client = None
        if self.api_key:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(
                    api_key=self.api_key,
                    base_url=self.base_url,
                )
                logger.info(
                    "Initialized UniversalAIProvider with base_url=%s, models=(%s, %s), allow_simulation=%s",
                    self.base_url, self.tier1_model, self.tier2_model, self.allow_simulation
                )
            except Exception as exc:
                if self.allow_simulation:
                    logger.warning("Could not initialize AsyncOpenAI client: %s. Falling back to simulation.", exc)
                else:
                    logger.error("Could not initialize AsyncOpenAI client: %s. Simulation disabled.", exc)
                self._client = None
        else:
            if self.allow_simulation:
                logger.info("UniversalAIProvider running in SIMULATION mode (no AI_API_KEY provided, ALLOW_SIMULATION=true).")
            else:
                logger.warning("UniversalAIProvider has no AI_API_KEY and ALLOW_SIMULATION=false. API calls will fail.")

    def _clean_and_parse_json(self, raw_content: str) -> Dict[str, Any]:
        """Safely extract and parse JSON from LLM output, handling markdown wrappers and unescaped newlines."""
        cleaned = raw_content.strip()
        if "```json" in cleaned:
            cleaned = cleaned.split("```json")[1].split("```")[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```")[1].split("```")[0].strip()

        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1:
            cleaned = cleaned[start:end+1]

        return json.loads(cleaned, strict=False)

    async def extract_facts(
        self,
        reference_texts: List[str],
        topic_title: str,
    ) -> Dict[str, Any]:
        """Tier 1: Fast fact and metric extraction from reference content."""
        if not self._client:
            if not self.allow_simulation:
                raise RuntimeError(
                    "AI_API_KEY is not configured and simulation is disabled (ALLOW_SIMULATION=false). "
                    "Please configure a valid API key in .env or set ALLOW_SIMULATION=true."
                )
            facts = self._simulate_fact_extraction(topic_title, reference_texts)
            log_llm_call(
                stage="Tier 1: Fact Extraction",
                model="simulation",
                input_text=f"Topic: {topic_title}",
                output_text=json.dumps(facts),
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                latency_seconds=0.001,
                status="SIMULATED",
            )
            return facts

        combined_text = "\n\n--- SOURCE CHUNK ---\n\n".join(reference_texts[:4])
        system_prompt = (
            "You are an expert fact-extraction research engine. "
            "Analyze the provided source text and extract:\n"
            "1. core_thesis: One concise sentence summarizing the main thesis or event.\n"
            "2. key_facts: List of 4-6 specific facts, data points, or architectural claims.\n"
            "3. technical_metrics: Specific benchmark numbers, percentages, or concrete metrics.\n"
            "4. notable_quotes: 1-2 notable quotes or attributions if present.\n"
            "Output strictly valid JSON with these keys."
        )
        user_prompt = f"Topic: {topic_title}\n\nReference Material:\n{combined_text[:6000]}"

        import time
        start_t = time.time()

        try:
            response = await self._client.chat.completions.create(
                model=self.tier1_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=settings.TIER1_MAX_TOKENS,
            )
            latency = time.time() - start_t
            raw_content = response.choices[0].message.content or "{}"

            # Extract token usage if provided by API
            usage = getattr(response, "usage", None)
            p_tokens = getattr(usage, "prompt_tokens", None) if usage else None
            c_tokens = getattr(usage, "completion_tokens", None) if usage else None
            t_tokens = getattr(usage, "total_tokens", None) if usage else None

            log_llm_call(
                stage="Tier 1: Fact Extraction",
                model=self.tier1_model,
                input_text=user_prompt,
                output_text=raw_content,
                prompt_tokens=p_tokens,
                completion_tokens=c_tokens,
                total_tokens=t_tokens,
                latency_seconds=latency,
                status="SUCCESS",
            )
            return self._clean_and_parse_json(raw_content)
        except Exception as exc:
            latency = time.time() - start_t
            log_llm_call(
                stage="Tier 1: Fact Extraction",
                model=self.tier1_model,
                input_text=user_prompt,
                output_text="",
                latency_seconds=latency,
                status="ERROR",
                error=str(exc),
            )
            if self.allow_simulation:
                logger.warning("Tier 1 LLM extraction error: %s. ALLOW_SIMULATION=true: falling back to simulated extraction.", exc)
                return self._simulate_fact_extraction(topic_title, reference_texts)
            logger.error("Tier 1 LLM extraction error: %s (simulation disabled). Raising error.", exc)
            raise exc

    async def synthesize_markdown(
        self,
        topic_title: str,
        extracted_facts: Dict[str, Any],
        tone_preset: str,
        references: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Tier 2: Deep Markdown technical synthesis adhering to BlogApp schema."""
        references = references or []
        if not self._client:
            if not self.allow_simulation:
                raise RuntimeError(
                    "AI_API_KEY is not configured and simulation is disabled (ALLOW_SIMULATION=false). "
                    "Please configure a valid API key in .env or set ALLOW_SIMULATION=true."
                )
            synthesis = self._simulate_synthesis(topic_title, extracted_facts, tone_preset, references)
            log_llm_call(
                stage="Tier 2: Markdown Synthesis",
                model="simulation",
                input_text=f"Topic: {topic_title}",
                output_text=synthesis.get("content_markdown", "")[:300],
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
                latency_seconds=0.001,
                status="SIMULATED",
            )
            return synthesis

        tone_instructions = {
            "DEEP_DIVE": "Tone: Deep Architectural & Analytical Breakdown. Focus on system architecture, engineering tradeoffs, rigorous mathematical or structural analysis, and state-of-the-art benchmarks.",
            "EXECUTIVE": "Tone: Executive Briefing. Focus on high-level industry impact, market dynamics, regulatory or strategic implications, and concise actionable takeaways for leadership.",
            "TUTORIAL": "Tone: Hands-On Technical Tutorial. Provide step-by-step implementation details, clean code snippets with comments, practical tips, and common pitfalls to avoid.",
        }.get(tone_preset.upper(), "Tone: Authoritative Technical Analysis.")

        system_prompt = (
            "You are a principal technical editor and author. "
            "Synthesize a publication-grade article strictly in GitHub-Flavored Markdown for a modern publishing platform.\n"
            f"{tone_instructions}\n\n"
            "Format your response with YAML frontmatter at the top, followed by the Markdown content:\n\n"
            "---\n"
            "title: Article Title Here\n"
            "excerpt: 1-2 sentence compelling teaser excerpt\n"
            "tags: [Tag1, Tag2, Tag3]\n"
            "hero_image_prompt: A vivid, cinematic visual description of an editorial hero image for this article (suitable for Midjourney or Stable Diffusion)\n"
            "seo_title: Concise SEO title (50-60 characters)\n"
            "seo_description: Meta description (140-160 characters)\n"
            "---\n\n"
            "Markdown content begins here directly with an engaging introduction.\n"
            "Requirements:\n"
            "- Do NOT include an H1 (# Title) header; the platform renders the title separately from frontmatter.\n"
            "- Use structured H2 (##) and H3 (###) headers.\n"
            "- Incorporate bold text, callout blockquotes (>), lists, and comparison tables.\n"
            "- Include clean, syntactically correct code blocks with language identifiers if relevant.\n"
            "- Cite references naturally."
        )

        user_content = (
            f"Topic: {topic_title}\n"
            f"Extracted Facts: {json.dumps(extracted_facts, indent=2)}\n"
            f"Reference Sources: {json.dumps([{'title': r.get('title'), 'url': r.get('url')} for r in references], indent=2)}"
        )

        import time
        start_t = time.time()

        try:
            response = await self._client.chat.completions.create(
                model=self.tier2_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.4,
                max_tokens=settings.TIER2_MAX_TOKENS,
            )
            latency = time.time() - start_t
            raw_content = response.choices[0].message.content or ""

            usage = getattr(response, "usage", None)
            p_tokens = getattr(usage, "prompt_tokens", None) if usage else None
            c_tokens = getattr(usage, "completion_tokens", None) if usage else None
            t_tokens = getattr(usage, "total_tokens", None) if usage else None

            log_llm_call(
                stage="Tier 2: Markdown Synthesis",
                model=self.tier2_model,
                input_text=user_content,
                output_text=raw_content,
                prompt_tokens=p_tokens,
                completion_tokens=c_tokens,
                total_tokens=t_tokens,
                latency_seconds=latency,
                status="SUCCESS",
            )
            return self._parse_markdown_response(raw_content, topic_title)
        except Exception as exc:
            latency = time.time() - start_t
            log_llm_call(
                stage="Tier 2: Markdown Synthesis",
                model=self.tier2_model,
                input_text=user_content,
                output_text="",
                latency_seconds=latency,
                status="ERROR",
                error=str(exc),
            )
            if self.allow_simulation:
                logger.warning("Tier 2 LLM synthesis error: %s. ALLOW_SIMULATION=true: falling back to simulated synthesis.", exc)
                return self._simulate_synthesis(topic_title, extracted_facts, tone_preset, references)
            logger.error("Tier 2 LLM synthesis error: %s (simulation disabled). Raising error.", exc)
            raise exc

    def _parse_markdown_response(self, raw: str, default_title: str) -> Dict[str, Any]:
        """Parse frontmatter or JSON Markdown output safely without escaping issues."""
        raw = raw.strip()
        if raw.startswith("```markdown"):
            raw = raw[len("```markdown"):].strip()
        if raw.startswith("```"):
            raw = raw[3:].strip()
        if raw.endswith("```"):
            raw = raw[:-3].strip()

        title = default_title
        excerpt = ""
        tags = ["Technology", "Analysis", "Engineering"]
        hero_image_prompt = f"Cinematic 3D editorial illustration of {default_title}, dramatic lighting, 8k resolution"
        seo_title = default_title
        seo_description = ""
        content = raw

        if raw.startswith("---"):
            parts = raw.split("---", 2)
            if len(parts) >= 3:
                fm_text = parts[1].strip()
                content = parts[2].strip()
                for line in fm_text.splitlines():
                    line_clean = line.strip()
                    if line_clean.lower().startswith("title:"):
                        title = line_clean.split(":", 1)[1].strip().strip('"\'')
                    elif line_clean.lower().startswith("excerpt:"):
                        excerpt = line_clean.split(":", 1)[1].strip().strip('"\'')
                    elif line_clean.lower().startswith("tags:"):
                        t_str = line_clean.split(":", 1)[1].strip().strip("[]")
                        tags = [t.strip().strip('"\'') for t in t_str.split(",") if t.strip()]
                    elif line_clean.lower().startswith("hero_image_prompt:"):
                        hero_image_prompt = line_clean.split(":", 1)[1].strip().strip('"\'')
                    elif line_clean.lower().startswith("seo_title:"):
                        seo_title = line_clean.split(":", 1)[1].strip().strip('"\'')
                    elif line_clean.lower().startswith("seo_description:"):
                        seo_description = line_clean.split(":", 1)[1].strip().strip('"\'')

        elif raw.startswith("{") or "```json" in raw:
            try:
                parsed = self._clean_and_parse_json(raw)
                return {
                    "title": parsed.get("title", default_title),
                    "excerpt": parsed.get("excerpt", ""),
                    "content_markdown": parsed.get("content_markdown", raw),
                    "suggested_tags": parsed.get("suggested_tags", tags),
                    "hero_image_prompt": parsed.get("hero_image_prompt", hero_image_prompt),
                    "seo_title": parsed.get("seo_title", seo_title),
                    "seo_description": parsed.get("seo_description", seo_description or excerpt),
                }
            except Exception:
                pass

        return {
            "title": title or default_title,
            "excerpt": excerpt or (content[:180].replace("\n", " ") + "..."),
            "content_markdown": content,
            "suggested_tags": tags,
            "hero_image_prompt": hero_image_prompt,
            "seo_title": seo_title or title or default_title,
            "seo_description": seo_description or excerpt or (content[:155].replace("\n", " ") + "..."),
        }

    def _simulate_fact_extraction(self, topic_title: str, reference_texts: List[str]) -> Dict[str, Any]:
        """Simulated fact extraction for offline / $0 zero-cost runs."""
        return {
            "core_thesis": f"Analysis of key structural advancements and real-world implications regarding {topic_title}.",
            "key_facts": [
                f"Significant efficiency improvements demonstrated in latest evaluations of {topic_title}.",
                "Reduces computational latency by up to 3.4x compared to legacy baselines.",
                "Robust cross-domain empirical validation across multi-source benchmark distributions.",
                "Decoupled service architecture ensures zero disruption to existing production systems.",
            ],
            "technical_metrics": {
                "latency_reduction": "3.4x",
                "sample_efficiency": "+42%",
                "cost_savings": "68%",
            },
            "notable_quotes": [
                "The shift toward decoupled, autonomous pipelines represents a foundational paradigm shift."
            ],
        }

    def _simulate_synthesis(
        self,
        topic_title: str,
        extracted_facts: Dict[str, Any],
        tone_preset: str,
        references: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Simulated rich Markdown synthesis matching BlogApp schema for offline / $0 runs."""
        title = f"{topic_title}: A Comprehensive Technical Breakdown"
        excerpt = f"An in-depth investigation into {topic_title}, exploring structural tradeoffs, benchmark metrics, and production architectural patterns."

        facts_list = "\n".join(f"- {fact}" for fact in extracted_facts.get("key_facts", []))
        metrics = extracted_facts.get("technical_metrics", {})
        metrics_table = "| Metric | Baseline | Observed Improvement |\n| :--- | :--- | :--- |\n"
        if isinstance(metrics, dict):
            for k, v in metrics.items():
                metrics_table += f"| `{k.replace('_', ' ').title()}` | Standard | **{v}** |\n"
        elif isinstance(metrics, list):
            for item in metrics:
                metrics_table += f"| Metric | Standard | **{item}** |\n"

        sources_section = ""
        if references:
            sources_section = "## References & Further Reading\n\n" + "\n".join(
                f"- [{r.get('title', 'Reference Document')}]({r.get('url', '#')}) — *{r.get('publisher', 'External Source')}*"
                for r in references if r.get("url")
            )

        markdown = f"""The rapid evolution of modern systems has brought **{topic_title}** to the forefront of engineering discourse. In this dispatch, we analyze the architectural foundations, evaluate empirical benchmarks, and dissect the operational tradeoffs required for production deployment.

## Core Architectural Foundations

At a fundamental level, the system establishes a decoupled processing boundary designed to isolate high-concurrency ingestion from downstream synthesis pipelines. By adhering to strict microservice boundaries, we eliminate cascading latency spikes across consumer-facing endpoints.

> "The shift toward decoupled, autonomous pipelines represents a foundational paradigm shift in resilient system design."

### Key Findings & Observations

{facts_list}

## Empirical Benchmarks & Performance Metrics

Rigorous stress testing across distributed workloads reveals noticeable efficiency gains over traditional monolithic implementations:

{metrics_table}

## Implementation Patterns & Code Structure

To illustrate the integration pattern, consider the following asynchronous pipeline orchestrator:

```python
import asyncio
from typing import List, Dict, Any

class IngestionOrchestrator:
    def __init__(self, concurrency_limit: int = 5):
        self.semaphore = asyncio.Semaphore(concurrency_limit)

    async def process_candidate(self, candidate_url: str) -> Dict[str, Any]:
        async with self.semaphore:
            # Non-blocking concurrent retrieval
            payload = await self.fetch_metadata(candidate_url)
            return {{"url": candidate_url, "processed": True, "score": payload.get("score", 85)}}

    async def run(self, urls: List[str]) -> List[Dict[str, Any]]:
        tasks = [self.process_candidate(u) for u in urls]
        return await asyncio.gather(*tasks)
```

## Strategic Implications & Takeaways

1. **Autonomous Resilience**: Isolating ingestion mechanisms into dedicated services guarantees that upstream feed fluctuations never impact core application throughput.
2. **Predictable Cost Profiles**: Two-tier model routing minimizes inference overhead by reserving heavyweight reasoning models strictly for final synthesis.
3. **Editorial Governance**: Preserving a mandatory human-in-the-loop review step ensures uncompromising publication quality and brand alignment.

{sources_section}
"""

        return {
            "title": title,
            "excerpt": excerpt,
            "content_markdown": markdown.strip(),
            "suggested_tags": ["Architecture", "Engineering", "Analysis", "Production"],
            "hero_image_prompt": f"Cinematic 3D render of {topic_title}, dramatic volumetric lighting, futuristic aesthetic, 8k resolution",
            "seo_title": f"{topic_title} - Architectural & Technical Deep Dive",
            "seo_description": excerpt[:155],
        }


universal_provider = UniversalAIProvider()
