import pytest
from pydantic import ValidationError

from src.schema import DraftBullets, ExperienceEntry, FitScore, JobPosting, Profile


class TestJobPosting:
    def test_accepts_valid_input(self):
        posting = JobPosting(
            title="AI Engineer",
            company="Acme",
            location="Ho Chi Minh",
            source_url="https://example.com/jobs/1",
            raw_description="Build things.",
        )
        assert posting.title == "AI Engineer"
        assert posting.posted_at is None

    def test_rejects_missing_required_field(self):
        with pytest.raises(ValidationError):
            JobPosting(
                title="AI Engineer",
                company="Acme",
                location="Ho Chi Minh",
                raw_description="Build things.",
            )

    def test_rejects_invalid_url(self):
        with pytest.raises(ValidationError):
            JobPosting(
                title="AI Engineer",
                company="Acme",
                location="Ho Chi Minh",
                source_url="not-a-url",
                raw_description="Build things.",
            )


class TestFitScore:
    def test_accepts_valid_input(self):
        score = FitScore(
            score=72.0,
            matched_skills=["Python"],
            missing_skills=["Go"],
            rationale="Solid overlap.",
        )
        assert score.score == 72.0

    def test_rejects_missing_required_field(self):
        with pytest.raises(ValidationError):
            FitScore(score=72.0, matched_skills=["Python"], rationale="Missing missing_skills.")

    def test_rejects_score_out_of_range(self):
        with pytest.raises(ValidationError):
            FitScore(score=150.0, matched_skills=[], missing_skills=[], rationale="Too high.")

    def test_rejects_multiline_rationale(self):
        with pytest.raises(ValidationError):
            FitScore(
                score=50.0,
                matched_skills=[],
                missing_skills=[],
                rationale="Line one.\nLine two.",
            )


class TestDraftBullets:
    def test_accepts_valid_input(self):
        draft = DraftBullets(
            posting_source_url="https://example.com/jobs/1",
            bullets=[
                {"text": "Built X.", "source_experience_id": "exp-1"},
                {"text": "Built Y.", "source_experience_id": "exp-2"},
            ],
        )
        assert len(draft.bullets) == 2

    def test_rejects_too_few_bullets(self):
        with pytest.raises(ValidationError):
            DraftBullets(
                posting_source_url="https://example.com/jobs/1",
                bullets=[{"text": "Built X.", "source_experience_id": "exp-1"}],
            )

    def test_rejects_too_many_bullets(self):
        with pytest.raises(ValidationError):
            DraftBullets(
                posting_source_url="https://example.com/jobs/1",
                bullets=[
                    {"text": "Built A.", "source_experience_id": "exp-1"},
                    {"text": "Built B.", "source_experience_id": "exp-1"},
                    {"text": "Built C.", "source_experience_id": "exp-1"},
                    {"text": "Built D.", "source_experience_id": "exp-1"},
                ],
            )

    def test_rejects_bullet_missing_source_experience_id(self):
        with pytest.raises(ValidationError):
            DraftBullets(
                posting_source_url="https://example.com/jobs/1",
                bullets=[
                    {"text": "Built X."},
                    {"text": "Built Y.", "source_experience_id": "exp-2"},
                ],
            )


class TestProfile:
    def test_accepts_valid_input(self):
        profile = Profile(
            name="Test",
            skills=["Python"],
            experience=[
                ExperienceEntry(id="exp-1", title="Engineer", company="Acme", bullets=["Did a thing."])
            ],
        )
        assert profile.experience[0].id == "exp-1"

    def test_rejects_experience_entry_missing_id(self):
        with pytest.raises(ValidationError):
            Profile(
                name="Test",
                skills=["Python"],
                experience=[{"title": "Engineer", "company": "Acme", "bullets": ["Did a thing."]}],
            )
