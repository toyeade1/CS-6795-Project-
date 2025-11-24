import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Optional

from parser_features import extract_features_from_code
from rules import make_rules, Rule


@dataclass
class AnalogyCandidate:
    name: str
    module: str
    pattern: str
    features: Dict[str, Any]
    example_usage: str
    explanation: str
    score: float


class AnalogyEngine:
    """
    Core rule-based analogical reasoning engine.
    """

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = Path(__file__).parent / "analogy_db.json"
        self.db_path = Path(db_path)
        self._analogy_db = self._load_db(self.db_path)
        self.rules: List[Rule] = make_rules()

    @staticmethod
    def _load_db(path: Path) -> List[Dict[str, Any]]:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _active_patterns(self, features: Dict[str, Any]) -> List[str]:
        patterns = []
        for rule in self.rules:
            if rule.condition_fn(features):
                patterns.append(rule.pattern_label)
        seen = set()
        unique_patterns = []
        for p in patterns:
            if p not in seen:
                seen.add(p)
                unique_patterns.append(p)
        return unique_patterns

    def _score_candidate(
        self, candidate: Dict[str, Any], features: Dict[str, Any]
    ) -> float:
        """
        Feature-overlap scoring with weights for specificity:
        - Base score: +1 for pattern match
        - Common features (has_loop): +0.5
        - Specific features (modifies_dict, has_swap_pattern, etc.): +2.0
        """
        score = 1.0  # base
        cand_features = candidate.get("features", {})
        
        # Weight different features by specificity
        feature_weights = {
            "has_loop": 0.5,  # Very common, low weight
            "modifies_dict": 2.0,  # Specific pattern
            "has_swap_pattern": 2.0,  # Specific pattern
            "is_reverse_loop": 2.0,  # Specific pattern
            "appends_to_list": 1.5,  # Moderately specific
            "conditional_inside_loop": 1.5,
            "uses_comparison": 1.0,
            "uses_accumulator": 1.0,
            "accumulator_operation": 1.5,
            "returns_accumulator": 1.0,
        }
        
        for key, value in cand_features.items():
            if key in features and features[key] == value and value is not None and value is not False:
                weight = feature_weights.get(key, 1.0)
                score += weight
        
        return score

    def suggest_from_features(
        self, features: Dict[str, Any], top_k: int = 5
    ) -> List[AnalogyCandidate]:
        patterns = self._active_patterns(features)
        if not patterns:
            if features.get("has_loop"):
                patterns = ["iteration"]

        candidates: List[AnalogyCandidate] = []

        for entry in self._analogy_db:
            if entry["pattern"] not in patterns:
                continue
            score = self._score_candidate(entry, features)
            candidates.append(
                AnalogyCandidate(
                    name=entry["name"],
                    module=entry["module"],
                    pattern=entry["pattern"],
                    features=entry.get("features", {}),
                    example_usage=entry.get("example_usage", ""),
                    explanation=entry.get("explanation", ""),
                    score=score,
                )
            )

        candidates.sort(key=lambda c: c.score, reverse=True)
        return candidates[:top_k]

    def suggest_from_code(self, code: str, top_k: int = 5) -> List[AnalogyCandidate]:
        features = extract_features_from_code(code)
        return self.suggest_from_features(features, top_k=top_k)
