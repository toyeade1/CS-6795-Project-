import json
from pathlib import Path
from typing import Dict, List

from engine import AnalogyEngine


def load_ground_truth(path: Path) -> List[Dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    base_dir = Path(__file__).parent
    snippets_dir = base_dir / "test_snippets"
    ground_truth_path = base_dir / "ground_truth.json"

    engine = AnalogyEngine()
    ground_truth = load_ground_truth(ground_truth_path)

    top1_correct = 0
    top3_correct = 0
    total = len(ground_truth)

    for item in ground_truth:
        snippet_file = snippets_dir / item["filename"]
        expected = set(item["expected_analogies"])

        code = snippet_file.read_text(encoding="utf-8")
        suggestions = engine.suggest_from_code(code, top_k=3)
        suggested_names = [s.name for s in suggestions]

        if suggested_names and suggested_names[0] in expected:
            top1_correct += 1
        if any(name in expected for name in suggested_names):
            top3_correct += 1

        print(f"Snippet: {item['filename']}")
        print(f"  Expected: {expected}")
        print(f"  Suggested: {suggested_names}")
        print()

    print(f"Total snippets: {total}")
    print(f"Top-1 accuracy: {top1_correct / total:.2f}")
    print(f"Top-3 accuracy: {top3_correct / total:.2f}")


if __name__ == "__main__":
    main()
