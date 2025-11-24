import argparse
from pathlib import Path
from typing import Optional

from engine import AnalogyEngine


def load_code_from_source(file: Optional[str], code_str: Optional[str]) -> str:
    """
    Load code from a file path or a direct string argument.
    Raises ValueError if neither is provided.
    """
    if file:
        path = Path(file)
        return path.read_text(encoding="utf-8")
    if code_str:
        return code_str
    raise ValueError("Either --file or --code must be provided.")


def print_suggestions(code: str, engine: AnalogyEngine, top_k: int = 5) -> None:
    """
    Run the engine on the given code and pretty-print suggestions.
    """
    suggestions = engine.suggest_from_code(code, top_k=top_k)

    if not suggestions:
        print("No analogies found. The snippet may not match any known pattern.\n")
        return

    print("Detected analogies (rule-based):")
    for i, s in enumerate(suggestions, start=1):
        print(f"\n{i}. {s.name}  (module: {s.module}, pattern: {s.pattern})")
        print(f"   Why: {s.explanation}")
        if s.example_usage:
            print("   Example usage:")
            for line in s.example_usage.splitlines():
                print(f"      {line}")
        print(f"   Score: {s.score:.2f}")
    print()


def interactive_loop(engine: AnalogyEngine, top_k: int = 5) -> None:
    """
    Simple interactive mode:
    - Prompts the user to paste a Python snippet (multi-line).
    - Terminates input with a line containing only 'END'.
    - Prints suggestions.
    - Asks if the user wants to analyze another snippet.
    """
    print("Analogical Code Tool - Interactive Mode")
    print("Paste your Python code snippet below.")
    print("When you are done, enter a line containing only 'END' and press Enter.\n")

    while True:
        lines = []
        print("Enter snippet (type 'END' on its own line to finish):")
        while True:
            try:
                line = input()
            except EOFError:
                # End of input (e.g., Ctrl-D)
                line = "END"
            if line.strip() == "END":
                break
            lines.append(line)

        code = "\n".join(lines).strip()
        if not code:
            print("No code entered. Exiting interactive mode.")
            break

        print("\nAnalyzing snippet...\n")
        print_suggestions(code, engine, top_k=top_k)

        again = input("Analyze another snippet? [y/N]: ").strip().lower()
        if again not in ("y", "yes"):
            print("Goodbye!")
            break
        print()  # blank line between sessions


def main():
    parser = argparse.ArgumentParser(
        description="Rule-based analogical reasoning tool for code reuse."
    )
    parser.add_argument(
        "--file",
        type=str,
        help="Path to a Python file containing a function/snippet.",
    )
    parser.add_argument(
        "--code",
        type=str,
        help="Python code snippet provided directly as a string.",
    )
    parser.add_argument(
        "--db",
        type=str,
        help="Optional path to analogy_db.json.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of suggestions to return.",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Start in interactive mode (paste snippets manually).",
    )

    args = parser.parse_args()
    engine = AnalogyEngine(db_path=args.db) if args.db else AnalogyEngine()

    if args.interactive or (not args.file and not args.code):
        # If interactive flag is set OR no input is provided, enter interactive mode.
        interactive_loop(engine, top_k=args.top_k)
        return

    # Non-interactive: use file/code input once
    try:
        code = load_code_from_source(args.file, args.code)
    except ValueError as e:
        print(e)
        return

    print_suggestions(code, engine, top_k=args.top_k)


if __name__ == "__main__":
    main()
