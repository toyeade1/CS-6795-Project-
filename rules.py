from dataclasses import dataclass
from typing import Callable, Dict, Any, List


@dataclass
class Rule:
    name: str
    pattern_label: str
    condition_fn: Callable[[Dict[str, Any]], bool]


def make_rules() -> List[Rule]:
    """
    Returns a list of rules that map feature patterns to high-level analogy patterns.
    These embed the 'IF-THEN' logic for analogical reasoning.
    
    Rules are ordered from most specific to most general.
    """

    rules: List[Rule] = []

    # MOST SPECIFIC RULES FIRST
    
    rules.append(
        Rule(
            name="sorting_rule",
            pattern_label="sorting",
            condition_fn=lambda f: (
                f.get("has_loop")
                and f.get("has_swap_pattern")
                and f.get("uses_comparison")
            ),
        )
    )

    # Reverse sorting/iteration
    rules.append(
        Rule(
            name="reverse_rule",
            pattern_label="sorting",
            condition_fn=lambda f: (
                f.get("has_loop")
                and f.get("is_reverse_loop")
            ),
        )
    )

    # Filter: appending to a list inside a conditional loop
    rules.append(
        Rule(
            name="filter_rule",
            pattern_label="filter",
            condition_fn=lambda f: (
                f.get("has_loop")
                and f.get("appends_to_list")
                and f.get("conditional_inside_loop")
            ),
        )
    )

    # Map: appending transformed elements without conditions
    rules.append(
        Rule(
            name="map_rule",
            pattern_label="map",
            condition_fn=lambda f: (
                f.get("has_loop")
                and f.get("appends_to_list")
                and not f.get("conditional_inside_loop")
            ),
        )
    )

    # Counter pattern: modifying dictionary inside a loop
    rules.append(
        Rule(
            name="counter_aggregation_rule",
            pattern_label="aggregation",
            condition_fn=lambda f: (
                f.get("has_loop")
                and f.get("modifies_dict")
            ),
        )
    )

    # Product-like aggregation (specific operation)
    rules.append(
        Rule(
            name="product_aggregation_rule",
            pattern_label="aggregation",
            condition_fn=lambda f: (
                f.get("has_loop")
                and f.get("uses_accumulator")
                and f.get("accumulator_operation") == "mult"
                and f.get("returns_accumulator")
            ),
        )
    )

    # Aggregation: uses an accumulator, adding inside a loop, returns it
    rules.append(
        Rule(
            name="aggregation_rule",
            pattern_label="aggregation",
            condition_fn=lambda f: (
                f.get("has_loop")
                and f.get("uses_accumulator")
                and f.get("accumulator_operation") == "add"
                and f.get("returns_accumulator")
            ),
        )
    )

    # Searching / max-min: comparisons and accumulator OR just comparison with conditional
    # This is broader, so it comes after more specific patterns
    rules.append(
        Rule(
            name="search_rule",
            pattern_label="search",
            condition_fn=lambda f: (
                f.get("has_loop")
                and f.get("uses_comparison")
                and (f.get("uses_accumulator") or f.get("conditional_inside_loop"))
                and not f.get("has_swap_pattern")  # Don't match sorting patterns
                and not f.get("appends_to_list")   # Don't match filter patterns
                and not f.get("modifies_dict")     # Don't match Counter patterns
            ),
        )
    )

    # MOST GENERAL RULE LAST
    # Fallback: generic iteration
    rules.append(
        Rule(
            name="generic_iteration_rule",
            pattern_label="iteration",
            condition_fn=lambda f: f.get("has_loop"),
        )
    )

    return rules
