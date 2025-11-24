import ast
from typing import Dict, Any


DEFAULT_FEATURES: Dict[str, Any] = {
    "has_loop": False,
    "loop_type": None,               # "for" or "while"
    "uses_accumulator": False,
    "accumulator_operation": None,   # "add", "mult", etc.
    "returns_accumulator": False,
    "appends_to_list": False,
    "conditional_inside_loop": False,
    "uses_comparison": False,
    "has_swap_pattern": False,
    "iterates_over_indices": False,
    "uses_temp_variable": False,     # For swap detection
    "modifies_dict": False,          # For Counter-like patterns
    "is_reverse_loop": False,        # For reversed() detection
}


class FeatureExtractor(ast.NodeVisitor):
    
    """
    Extracts a coarse, relational feature representation from a Python
    snippet. This is the 'target' representation for analogical mapping.
    """

    def __init__(self):
        self.features: Dict[str, Any] = DEFAULT_FEATURES.copy()
        self._accumulator_names = set()
        self._loop_stack = []  # Track when we are inside a loop
        self._temp_var_names = set()  # Track temporary variables (for swaps)
        self._dict_names = set()  # Track dictionaries

    def visit_For(self, node: ast.For) -> Any:
        self.features["has_loop"] = True
        self.features["loop_type"] = "for"

        # Check if iterating over range(len(...)) -> index iteration
        if isinstance(node.iter, ast.Call) and isinstance(node.iter.func, ast.Name):
            if node.iter.func.id == "range":
                self.features["iterates_over_indices"] = True
                # Check for reverse range: range(start, stop, -1)
                if len(node.iter.args) == 3:
                    step = node.iter.args[2]
                    if isinstance(step, ast.UnaryOp) and isinstance(step.op, ast.USub):
                        if isinstance(step.operand, (ast.Constant, ast.Num)) and step.operand.value == 1:
                            self.features["is_reverse_loop"] = True
                    elif isinstance(step, (ast.Constant, ast.Num)) and step.value == -1:
                        self.features["is_reverse_loop"] = True

        self._loop_stack.append(node)
        self.generic_visit(node)
        self._loop_stack.pop()

    def visit_While(self, node: ast.While) -> Any:
        self.features["has_loop"] = True
        self.features["loop_type"] = "while"
        self._loop_stack.append(node)
        self.generic_visit(node)
        self._loop_stack.pop()

    def visit_If(self, node: ast.If) -> Any:
        # If an If appears inside a loop, consider it a conditional inside loop
        if self._loop_stack:
            self.features["conditional_inside_loop"] = True
        # Any comparison in conditions?
        if isinstance(node.test, (ast.Compare, ast.BoolOp)):
            self.features["uses_comparison"] = True
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> Any:
        self.features["uses_comparison"] = True
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> Any:
        # Look for accumulator initialization like s = 0, product = 1, current_max = nums[0]
        if isinstance(node.value, (ast.Constant, ast.Num)):
            if node.value.value in (0, 1):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self._accumulator_names.add(target.id)
        
        # Also detect accumulators initialized from first element (e.g., max_val = nums[0])
        if isinstance(node.value, ast.Subscript):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self._accumulator_names.add(target.id)
        
        # Detect dictionary initialization
        if isinstance(node.value, ast.Dict):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self._dict_names.add(target.id)
        
        # Detect assignments that update accumulators (e.g., current_max = n)
        # This happens inside loops when we reassign based on comparisons
        if self._loop_stack and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in self._accumulator_names:
                self.features["uses_accumulator"] = True
                
                # Check for explicit add: acc = acc + x
                if isinstance(node.value, ast.BinOp):
                    if isinstance(node.value.op, ast.Add):
                        # Check if one operand is the accumulator
                        left = node.value.left
                        right = node.value.right
                        if (isinstance(left, ast.Name) and left.id == target.id) or \
                           (isinstance(right, ast.Name) and right.id == target.id):
                            self.features["accumulator_operation"] = "add"
                
                # Try to infer operation from context if not set
                if not self.features["accumulator_operation"]:
                    self.features["accumulator_operation"] = "update"
        
        # Detect temp variables (common in swaps: tmp = arr[j])
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            var_name = node.targets[0].id
            if 'tmp' in var_name.lower() or 'temp' in var_name.lower() or 'swap' in var_name.lower():
                self._temp_var_names.add(var_name)
                self.features["uses_temp_variable"] = True
        
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> Any:
        # Handle patterns like s += x
        if isinstance(node.target, ast.Name):
            name = node.target.id
            if name in self._accumulator_names:
                self.features["uses_accumulator"] = True
                # What operation?
                if isinstance(node.op, ast.Add):
                    self.features["accumulator_operation"] = "add"
                elif isinstance(node.op, ast.Mult):
                    self.features["accumulator_operation"] = "mult"
        self.generic_visit(node)

    def visit_Return(self, node: ast.Return) -> Any:
        # If returning an accumulator, mark that fact
        if isinstance(node.value, ast.Name) and node.value.id in self._accumulator_names:
            self.features["returns_accumulator"] = True
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> Any:
        # Look for list.append(...) pattern inside a loop -> filter/map
        if isinstance(node.func, ast.Attribute):
            if node.func.attr == "append":
                self.features["appends_to_list"] = True

        self.generic_visit(node)
    
    def visit_Subscript(self, node: ast.Subscript) -> Any:
        # Detect dictionary subscript assignments (dict[key] = value)
        # This is handled in visit_Assign when we see Subscript as target
        self.generic_visit(node)

    def visit_Assign_swap_like(self, node: ast.Assign) -> None:
        """
        Not a real AST method; we manually call this from visit_Assign
        to detect patterns like a[i], a[j] = a[j], a[i].
        """
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple) and isinstance(node.value, ast.Tuple):
            self.features["has_swap_pattern"] = True

    def generic_visit(self, node: ast.AST) -> Any:
        # Detect swap-like assigns and dict modifications
        if isinstance(node, ast.Assign):
            self._detect_swap(node)
            self._detect_dict_modification(node)
        return super().generic_visit(node)

    def _detect_swap(self, node: ast.Assign) -> None:
        # Tuple assignment swap: a[i], a[j] = a[j], a[i]
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple) and isinstance(node.value, ast.Tuple):
            self.features["has_swap_pattern"] = True
        
        # Three-line swap using temp variable
        # We detect if temp variables are used with array subscripts
        if self.features["uses_temp_variable"] and self.features["iterates_over_indices"]:
            self.features["has_swap_pattern"] = True
    
    def _detect_dict_modification(self, node: ast.Assign) -> None:
        # Detect dict[key] = value patterns
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Subscript):
            if isinstance(node.targets[0].value, ast.Name):
                dict_name = node.targets[0].value.id
                if dict_name in self._dict_names or 'dict' in dict_name.lower() or 'count' in dict_name.lower():
                    self.features["modifies_dict"] = True


def extract_features_from_code(code: str) -> Dict[str, Any]:
    """
    Convenience wrapper: parse code, run FeatureExtractor, return feature dict.
    """
    tree = ast.parse(code)
    extractor = FeatureExtractor()
    extractor.visit(tree)
    return extractor.features
