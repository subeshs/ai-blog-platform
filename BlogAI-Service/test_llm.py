"""
Quick verification script to test live LLM calls (Tier 1 Fact Extraction & Tier 2 Markdown Synthesis).
Run: python test_llm.py
"""
import asyncio
from app.config import settings
from app.providers.universal_provider import universal_provider


async def main():
    print("=" * 60)
    print("TESTING LIVE LLM CALLS WITH UNIVERSAL PROVIDER")
    print("=" * 60)
    print(f"Base URL:     {settings.AI_BASE_URL}")
    print(f"Tier 1 Model: {settings.TIER1_MODEL}")
    print(f"Tier 2 Model: {settings.TIER2_MODEL}")
    print(f"API Key Set:  {bool(settings.AI_API_KEY)} ({settings.AI_API_KEY[:6]}...{settings.AI_API_KEY[-4:] if len(settings.AI_API_KEY) > 10 else ''})")
    print("-" * 60)

    topic = "usage of bat and ball"
    sample_text = [
        "usage of bat and ball in cricket as game",
        "playing all around"
    ]

    # 1. Test Tier 1: Fact Extraction
    print("\n[Step 1] Testing Tier 1 Fact Extraction...")
    facts = await universal_provider.extract_facts(sample_text, topic)
    print("Tier 1 Output:")
    print(facts)

    # 2. Test Tier 2: Markdown Synthesis
    print("\n[Step 2] Testing Tier 2 Markdown Synthesis...")
    mock_references = [
        {"title": "Quantum Error Mitigation arXiv:2501.99999", "url": "https://arxiv.org/abs/2501.99999", "publisher": "arXiv"}
    ]
    synthesis = await universal_provider.synthesize_markdown(
        topic_title=topic,
        extracted_facts=facts,
        tone_preset="DEEP_DIVE",
        references=None,
    )

    print("\nTier 2 Output:")
    print(f"Title: {synthesis.get('title')}")
    print(f"Excerpt: {synthesis.get('excerpt')}")
    print(f"Tags: {synthesis.get('suggested_tags')}")
    print("\nMarkdown Preview (First 400 chars):")
    print(synthesis.get("content_markdown", "")[:400] + "...")
    print("\n" + "=" * 60)
    print("ALL LLM CALLS COMPLETED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
