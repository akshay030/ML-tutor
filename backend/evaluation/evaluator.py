
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from deepeval.test_case import LLMTestCase

BACKEND_ROOT = Path(__file__).resolve().parents[1]

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from src.ai.retriever import initialize_retriever
from src.ai.nodes import generate_from_kb
from evaluation.metrics import build_metrics


DATASET_PATH = (
    Path(__file__).resolve().parent
    / "datasets"
    / "dataset.json"
)

REPORT_DIR = Path(__file__).resolve().parent / "reports"


def load_dataset():
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        raise ValueError("dataset.json must contain a list.")

    for item in dataset:
        required = {"id", "input", "expected_output"}

        if not required.issubset(item):
            raise ValueError(
                f"Missing fields: {required - item.keys()}"
            )

    return dataset


def run_evaluation():

    dataset = load_dataset()

    print(f"Loaded {len(dataset)} test cases.")

    print("Initializing retriever...")
    retriever = initialize_retriever()

    print("Initializing DeepEval metrics...")
    metrics = build_metrics()

    results = []

    for index, item in enumerate(dataset, start=1):

        question = item["input"]

        print(f"\n[{index}/{len(dataset)}] Evaluating: {question}")

        try:
            # Retrieve documents
            retrieved_docs = retriever.invoke(question)

            retrieval_context = [
                doc.page_content for doc in retrieved_docs
            ]

            # Generate answer
            state = {
                "question": question,
                "current_query": question,
                "resolved_question": question,
                "kb_docs": retrieved_docs,
            }

            generated_result = generate_from_kb(state)
            actual_output = generated_result["answer"]

            # Create test case
            test_case = LLMTestCase(
                input=question,
                actual_output=actual_output,
                expected_output=item["expected_output"],
                retrieval_context=retrieval_context,
            )

            metric_results = []

            # Evaluate each metric independently
            for metric in metrics:

                try:
                    metric.measure(test_case)

                    metric_results.append({
                        "metric": metric.__class__.__name__,
                        "score": metric.score,
                        "threshold": metric.threshold,
                        "success": metric.success,
                        "reason": metric.reason,
                        "error": None,
                    })

                    print(
                        f"{metric.__class__.__name__}: "
                        f"{metric.score} | Passed: {metric.success}"
                    )

                except Exception as error:

                    metric_results.append({
                        "metric": metric.__class__.__name__,
                        "score": None,
                        "threshold": metric.threshold,
                        "success": False,
                        "reason": None,
                        "error": str(error),
                    })

                    print(
                        f"{metric.__class__.__name__} ERROR: {error}"
                    )

            all_passed = all(
                result["success"] is True
                and result["error"] is None
                for result in metric_results
            )

            results.append({
                "id": item["id"],
                "input": question,
                "expected_output": item["expected_output"],
                "actual_output": actual_output,
                "retrieved_chunks": len(retrieval_context),
                "metrics": metric_results,
                "overall_pass": all_passed,
            })

        except Exception as error:

            print(f"Test case failed: {error}")

            results.append({
                "id": item["id"],
                "input": question,
                "expected_output": item["expected_output"],
                "actual_output": None,
                "retrieved_chunks": 0,
                "metrics": [],
                "overall_pass": False,
                "error": str(error),
            })

    # Save report
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "total_test_cases": len(results),
        "passed": sum(
            result["overall_pass"] for result in results
        ),
        "failed": sum(
            not result["overall_pass"] for result in results
        ),
        "results": results,
    }

    report_path = REPORT_DIR / "evaluation_report.json"

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total test cases : {report['total_test_cases']}")
    print(f"Passed           : {report['passed']}")
    print(f"Failed           : {report['failed']}")
    print(f"Report saved     : {report_path}")


if __name__ == "__main__":
    run_evaluation()
