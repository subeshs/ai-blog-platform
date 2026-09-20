from app.services.scoring_service import ScoringService
from app.models.topic import CachedTopic


def test_calculate_score_authorities_and_keywords():
    service = ScoringService()

    arxiv_item = {
        "title": "Quantum Error Mitigation for Distributed Architectures",
        "summary": "This research analyzes quantum error mitigation frameworks under high noise variance in distributed quantum processors.",
        "source": "arXiv",
    }
    score_arxiv = service.calculate_score(arxiv_item, query="quantum")
    assert score_arxiv >= 80

    generic_item = {
        "title": "Short title",
        "summary": "Brief note.",
        "source": "Random Blog",
    }
    score_generic = service.calculate_score(generic_item, query="quantum")
    assert score_generic < score_arxiv


def test_deduplicate_against_existing_articles():
    service = ScoringService()

    existing_articles = [
        {"title": "Introduction to Quantum Error Correction"}
    ]

    candidates = [
        # Highly similar to existing -> should be dropped
        {"title": "Introduction to Quantum Error Correction", "source": "arXiv"},
        # Distinct -> should be kept
        {"title": "Autonomous Drone Fleet Coordination", "source": "Hacker News"},
    ]

    unique = service.deduplicate(candidates, existing_articles)
    assert len(unique) == 1
    assert unique[0]["title"] == "Autonomous Drone Fleet Coordination"


def test_rank_and_cache_persists_to_db(db_session):
    service = ScoringService()

    raw_items = [
        {"title": "Breakthrough in Fusion Energy", "summary": "Scientists achieve net energy gain in latest experiment.", "source": "Google News", "source_url": "http://fusion1"},
        {"title": "New State Space Models for Audio", "summary": "A deep analysis of state space architectures.", "source": "arXiv", "source_url": "http://ssm1"},
    ]

    cached = service.rank_and_cache(raw_items, [], query="energy", db=db_session)
    assert len(cached) == 2
    # Verify saved in SQLite database
    db_count = db_session.query(CachedTopic).count()
    assert db_count == 2

    # Verify retrieval
    retrieved = service.get_cached_topics("energy", db=db_session)
    assert len(retrieved) == 2
    assert retrieved[0].score >= retrieved[1].score
