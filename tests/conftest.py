import pytest

from src.schema import DraftBullets, ExperienceEntry, FitScore, JobPosting, Profile


def with_updates(posting: JobPosting, **updates) -> JobPosting:
    """Build a new JobPosting from an existing one with fields overridden,
    re-validating through the constructor rather than bypassing it."""
    data = posting.model_dump()
    data.update(updates)
    return JobPosting(**data)


@pytest.fixture
def sample_posting() -> JobPosting:
    return JobPosting(
        title="AI Engineer (LLM, RAG)",
        company="Acme Corp",
        location="Ho Chi Minh",
        source_url="https://example.com/jobs/ai-engineer-acme",
        raw_description="Build RAG pipelines and agentic workflows using Python and LangChain.",
    )


@pytest.fixture
def sample_profile() -> Profile:
    return Profile(
        name="Test Candidate",
        skills=["Python", "RAG", "LangChain", "FastAPI"],
        experience=[
            ExperienceEntry(
                id="exp-1",
                title="AI Engineer",
                company="Previous Co",
                bullets=["Built a RAG pipeline serving 1000+ daily queries."],
            ),
            ExperienceEntry(
                id="exp-2",
                title="Backend Developer",
                company="Older Co",
                bullets=["Built REST APIs handling 100+ daily requests."],
            ),
        ],
    )


@pytest.fixture
def sample_fit_score() -> FitScore:
    return FitScore(
        score=72.0,
        matched_skills=["Python", "RAG"],
        missing_skills=["Kubernetes"],
        rationale="Strong overlap on core AI engineering skills.",
    )


@pytest.fixture
def sample_draft_bullets(sample_posting) -> DraftBullets:
    return DraftBullets(
        posting_source_url=str(sample_posting.source_url),
        bullets=[
            {"text": "Built a RAG pipeline serving 1000+ daily queries.", "source_experience_id": "exp-1"},
            {"text": "Built REST APIs handling 100+ daily requests.", "source_experience_id": "exp-2"},
        ],
    )
