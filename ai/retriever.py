from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
import numpy as np

_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None
_tips_embeddings = None
_tips_texts = None
_problem_embeddings = None
_problem_ids = None


def ensure_models_ready():
    global _model
    if _model is None:
        _model = SentenceTransformer(_MODEL_NAME)


def _embed_texts(texts: List[str]) -> np.ndarray:
    global _model
    ensure_models_ready()
    emb = _model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
    return emb


class AICoach:
    def __init__(self, tips: List[Dict[str, Any]], problems: List[Dict[str, Any]]):
        global _tips_embeddings, _tips_texts, _problem_embeddings, _problem_ids
        self.tips = tips
        self.problems = problems

        _tips_texts = [f"{t['title']}. {t['tip']}" for t in tips]
        _tips_embeddings = _embed_texts(_tips_texts)

        problem_corpus = [
            f"{p['title']} :: {', '.join(p['tags'])} :: {p['difficulty']}"
            for p in problems
        ]
        _problem_embeddings = _embed_texts(problem_corpus)
        _problem_ids = [p["id"] for p in problems]

    def get_tips(self, query: str, k: int = 3) -> List[Dict[str, Any]]:
        if not query.strip():
            # Fallback: return generic top tips
            return self.tips[:k]
        q_emb = _embed_texts([query])[0]
        sims = _tips_embeddings @ q_emb
        idx = np.argsort(-sims)[:k]
        return [self.tips[int(i)] for i in idx]

    def recommend_next(
        self, problems: List[Dict[str, Any]], current_problem_id: int, k: int = 3
    ) -> List[Dict[str, Any]]:
        # Recommend semantically similar but not the same problem; prefer different tags to diversify practice.
        cur_idx = (
            _problem_ids.index(current_problem_id)
            if current_problem_id in _problem_ids
            else 0
        )
        cur_emb = _problem_embeddings[cur_idx]
        sims = _problem_embeddings @ cur_emb
        order = np.argsort(-sims)

        current_tags = set(self._get_problem(current_problem_id).get("tags", []))
        recs = []
        for i in order:
            pid = _problem_ids[int(i)]
            if pid == current_problem_id:
                continue
            cand = self._get_problem(pid)
            # Small diversification: prefer at least one different tag
            if len(set(cand["tags"]) - current_tags) == 0:
                continue
            recs.append(cand)
            if len(recs) >= k:
                break
        if len(recs) < k:
            # Fill if needed
            for i in order:
                pid = _problem_ids[int(i)]
                if pid != current_problem_id and self._get_problem(pid) not in recs:
                    recs.append(self._get_problem(pid))
                if len(recs) >= k:
                    break
        return recs[:k]

    def _get_problem(self, pid: int) -> Dict[str, Any]:
        for p in self.problems:
            if p["id"] == pid:
                return p
        return self.problems[0]
