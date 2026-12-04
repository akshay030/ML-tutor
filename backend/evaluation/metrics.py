
from pathlib import Path
from dotenv import load_dotenv

from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    FaithfulnessMetric,
)

# Load backend root .env
BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_ROOT / ".env")


def build_metrics():
    from evaluation.groq_judge import GroqJudge

    judge = GroqJudge()

    return [
        ContextualPrecisionMetric(
            threshold=0.6,
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
        ContextualRecallMetric(
            threshold=0.6,
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
        FaithfulnessMetric(
            threshold=0.6,
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
        AnswerRelevancyMetric(
            threshold=0.6,
            model=judge,
            include_reason=True,
            async_mode=False,
        ),
    ]
