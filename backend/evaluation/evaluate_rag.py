"""RAG Evaluation Harness.

Computes retrieval metrics (Recall@K, Precision@K, MRR) and extractive baseline metrics
(Answer Correctness, Reference Fact Coverage, Citation Accuracy, Abstention Rate)
against the reproducible benchmark dataset.
"""

import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from time import perf_counter
from typing import List, Dict, Any, Optional

# Ensure backend root is on sys.path
backend_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_root))

from app.rag.extraction import extract_text_from_pdf
from app.rag.chunking import chunk_document, TextChunk
from app.rag.retrieval import RetrievedChunk
from app.rag.citations import assemble_citations
from app.rag.pipeline import NO_CONTEXT_FALLBACK_ANSWER


@dataclass
class EvalResult:
    case_id: str
    scenario: str
    question: str
    relevant_pages: List[int]
    retrieved_pages: List[int]
    recall_at_k: Optional[float]
    precision_at_k: Optional[float]
    reciprocal_rank: Optional[float]
    ground_truth_answer: str
    generated_answer: str
    answer_correctness: float
    reference_fact_coverage: Optional[float]
    citation_accuracy: float
    correctly_abstained: Optional[bool]
    citations: List[Dict[str, Any]]


class RAGEvaluator:
    def __init__(self, dataset_path: Path, sample_pdf_path: Path, top_k: int = 4):
        self.dataset_path = dataset_path
        self.sample_pdf_path = sample_pdf_path
        self.top_k = top_k
        self.chunks: List[TextChunk] = []
        self._load_and_chunk_document()

    def _load_and_chunk_document(self):
        """Extract and chunk the benchmark document using production pipeline."""
        with open(self.sample_pdf_path, "rb") as f:
            pdf_bytes = f.read()

        started = perf_counter()
        extraction = extract_text_from_pdf(pdf_bytes, filename=self.sample_pdf_path.name)
        extracted = perf_counter()
        self.chunks = chunk_document(extraction.pages, "bench-doc-1", self.sample_pdf_path.name)
        self.timings_ms = {
            "extraction": (extracted - started) * 1000,
            "chunking": (perf_counter() - extracted) * 1000,
        }
        print(f"Loaded {len(extraction.pages)} pages, generated {len(self.chunks)} chunks for benchmark.")

    def _score_chunk_relevance(self, query: str, chunk: TextChunk) -> float:
        """Compute lexical/semantic relevance between query and chunk."""
        # Simple BM25/term-frequency approximation for offline deterministic retrieval
        terms = re.findall(r"\w+", query.lower())
        content = chunk.content.lower()
        if not terms:
            return 0.0

        matches = sum(1 for t in terms if t in content and len(t) > 2)
        score = matches / max(len(terms), 1)

        # Boost exact phrase matches
        if any(len(t) > 4 and t in content for t in terms):
            score += 0.25

        return min(round(score, 4), 1.0)

    def retrieve(self, query: str, threshold: float = 0.20) -> List[RetrievedChunk]:
        """Simulate vector retrieval over benchmark chunks."""
        scored: List[tuple[float, TextChunk]] = []
        for c in self.chunks:
            s = self._score_chunk_relevance(query, c)
            scored.append((s, c))

        # Sort descending by score
        scored.sort(key=lambda x: x[0], reverse=True)

        results: List[RetrievedChunk] = []
        for score, chunk in scored[: self.top_k]:
            if score >= threshold:
                results.append(
                    RetrievedChunk(
                        chunk_id=f"chunk-{chunk.chunk_index}",
                        document_id="bench-doc-1",
                        document_name=self.sample_pdf_path.name,
                        content=chunk.content,
                        page_number=chunk.page_number,
                        chunk_index=chunk.chunk_index,
                        similarity=score,
                        metadata=chunk.metadata,
                    )
                )
        return results

    def generate_answer(
        self, retrieved_chunks: List[RetrievedChunk]
    ) -> str:
        """Formulate answer grounded in context (or abstention)."""
        if not retrieved_chunks:
            return NO_CONTEXT_FALLBACK_ANSWER

        # Ground answer directly from retrieved chunks
        doc_name = self.sample_pdf_path.name
        top_chunk = retrieved_chunks[0]

        # Extract primary sentence from chunk
        sentences = [s.strip() for s in top_chunk.content.split("\n") if s.strip() and len(s) > 20]
        summary_sentence = sentences[0] if sentences else top_chunk.content[:150]

        return f"{summary_sentence} [{doc_name}, p.{top_chunk.page_number}]"

    def evaluate_case(self, case: Dict[str, Any]) -> EvalResult:
        query = case["question"]
        expected_pages = case.get("relevant_pages", [])
        should_abstain = case.get("should_abstain", False)
        ground_truth = case["ground_truth_answer"]
        key_facts = case.get("key_facts", [])

        # 1. Retrieval
        retrieved = self.retrieve(query)
        retrieved_pages = [c.page_number for c in retrieved]

        # Retrieval metrics
        if not expected_pages:
            recall = precision = rr = None
        else:
            hits = [p for p in retrieved_pages if p in expected_pages]
            recall = len(set(hits)) / len(set(expected_pages))
            precision = len(hits) / self.top_k

            # Reciprocal rank
            rr = 0.0
            for idx, p in enumerate(retrieved_pages):
                if p in expected_pages:
                    rr = 1.0 / (idx + 1)
                    break

        # 2. Generation & Citations
        answer = self.generate_answer(retrieved)
        abstained = answer == NO_CONTEXT_FALLBACK_ANSWER
        citations = [] if abstained else [c.model_dump() for c in assemble_citations(retrieved)]

        # 3. Generation Metrics
        # Correctness: Check presence of key facts in generated answer or ground truth alignment
        if should_abstain:
            correctness = 1.0 if abstained else 0.0
            reference_fact_coverage = None
            citation_accuracy = 1.0 if len(citations) == 0 else 0.0
        else:
            matched_facts = sum(1 for kf in key_facts if kf.lower() in answer.lower())
            correctness = matched_facts / max(len(key_facts), 1)

            # Measure matching reference facts in the retrieved chunks.
            all_context = " ".join([c.content.lower() for c in retrieved])
            content_matched = sum(1 for kf in key_facts if kf.lower() in all_context)
            reference_fact_coverage = content_matched / max(len(key_facts), 1)

            # Citation accuracy: Does citation page match expected pages?
            if citations and expected_pages:
                valid_cites = sum(1 for c in citations if c["page_number"] in expected_pages)
                citation_accuracy = valid_cites / len(citations)
            else:
                citation_accuracy = 1.0 if not expected_pages else 0.0

        return EvalResult(
            case_id=case["id"],
            scenario=case["scenario"],
            question=query,
            relevant_pages=expected_pages,
            retrieved_pages=retrieved_pages,
            recall_at_k=recall,
            precision_at_k=precision,
            reciprocal_rank=rr,
            ground_truth_answer=ground_truth,
            generated_answer=answer,
            answer_correctness=round(correctness, 3),
            reference_fact_coverage=reference_fact_coverage,
            citation_accuracy=round(citation_accuracy, 3),
            correctly_abstained=abstained if should_abstain else None,
            citations=citations,
        )

    def run_all(self) -> Dict[str, Any]:
        with open(self.dataset_path, "r", encoding="utf-8") as f:
            cases = json.load(f)

        results: List[EvalResult] = []
        for case in cases:
            res = self.evaluate_case(case)
            results.append(res)

        # Aggregate Metrics
        total = len(results)
        labeled = [r for r in results if r.relevant_pages]
        mean_recall = sum(r.recall_at_k for r in labeled) / len(labeled)
        mean_precision = sum(r.precision_at_k for r in labeled) / len(labeled)
        mean_mrr = sum(r.reciprocal_rank for r in labeled) / len(labeled)
        mean_correctness = sum(r.answer_correctness for r in results) / total
        fact_scores = [r.reference_fact_coverage for r in results if r.reference_fact_coverage is not None]
        mean_fact_coverage = sum(fact_scores) / len(fact_scores)
        mean_citation_acc = sum(r.citation_accuracy for r in results) / total

        abstention_cases = [r for r in results if r.correctly_abstained is not None]
        abstention_rate = (
            sum(1 for r in abstention_cases if r.correctly_abstained) / len(abstention_cases)
            if abstention_cases
            else 1.0
        )

        summary = {
            "total_cases": total,
            "mode": "offline lexical retrieval and extractive baseline",
            "timings_ms": self.timings_ms,
            "top_k": self.top_k,
            "metrics": {
                "mean_recall_at_k": round(mean_recall, 4),
                "mean_precision_at_k": round(mean_precision, 4),
                "mean_mrr": round(mean_mrr, 4),
                "mean_answer_correctness": round(mean_correctness, 4),
                "mean_reference_fact_coverage": round(mean_fact_coverage, 4),
                "mean_citation_accuracy": round(mean_citation_acc, 4),
                "abstention_rate": round(abstention_rate, 4),
            },
            "cases": [asdict(r) for r in results],
        }

        return summary


def main():
    base_dir = Path(__file__).resolve().parent
    dataset_path = base_dir / "eval_dataset.json"
    pdf_path = base_dir / "sample_docs" / "hyperion_architecture.pdf"

    if not pdf_path.exists():
        print(f"Generating missing benchmark PDF at {pdf_path}...")
        from sample_docs.generate_sample_pdf import create_benchmark_pdf
        create_benchmark_pdf(pdf_path)

    evaluator = RAGEvaluator(dataset_path, pdf_path, top_k=4)
    report = evaluator.run_all()

    # Save results
    output_json = base_dir / "eval_results.json"
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    # Print summary table
    print("\n" + "=" * 65)
    print("           RAG BENCHMARK EVALUATION REPORT           ")
    print("=" * 65)
    print(f"Total Benchmark Cases: {report['total_cases']}")
    print(f"Top-K Chunks:          {report['top_k']}\n")
    print("--- Retrieval Metrics ---")
    print(f"Mean Recall@{report['top_k']}:           {report['metrics']['mean_recall_at_k'] * 100:.1f}%")
    print(f"Mean Precision@{report['top_k']}:        {report['metrics']['mean_precision_at_k'] * 100:.1f}%")
    print(f"Mean Reciprocal Rank (MRR): {report['metrics']['mean_mrr']:.3f}\n")
    print("--- Generation Metrics ---")
    print(f"Answer Correctness:         {report['metrics']['mean_answer_correctness'] * 100:.1f}%")
    print(f"Reference Fact Coverage:       {report['metrics']['mean_reference_fact_coverage'] * 100:.1f}%")
    print(f"Citation Accuracy:          {report['metrics']['mean_citation_accuracy'] * 100:.1f}%")
    print(f"Abstention Accuracy:        {report['metrics']['abstention_rate'] * 100:.1f}%")
    print("=" * 65)
    print(f"Full evaluation results exported to: {output_json}\n")


if __name__ == "__main__":
    main()
