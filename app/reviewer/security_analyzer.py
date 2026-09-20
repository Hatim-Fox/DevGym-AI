import re
from typing import Dict, Any, List

class SecurityAnalyzer:
    """
    Performs static heuristics for Segmentation Fault risks, Memory Leaks,
    and Algorithmic Complexity in C, Python, and other languages.
    """

    @staticmethod
    def analyze_c(code: str) -> Dict[str, Any]:
        lines = code.split("\n")
        segfault_risks = []
        memory_leaks = []
        complexity_time = "O(n)"
        complexity_space = "O(1)"
        
        malloc_matches = []
        free_matches = []
        null_checks = []
        
        # Look for malloc/calloc and frees
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            # Malloc detection
            if re.search(r'\b(malloc|calloc|realloc)\s*\(', stripped):
                var_match = re.search(r'([a-zA-Z0-9_]+)\s*=\s*(?:\([^\)]+\)\s*)?(?:malloc|calloc)', stripped)
                var_name = var_match.group(1) if var_match else "unknown"
                malloc_matches.append((idx, var_name, stripped))
            
            # Free detection
            if re.search(r'\bfree\s*\(\s*([a-zA-Z0-9_]+)\s*\)', stripped):
                free_var = re.search(r'\bfree\s*\(\s*([a-zA-Z0-9_]+)\s*\)', stripped).group(1)
                free_matches.append((idx, free_var, stripped))

            # Null check detection: if (!ptr) or if (ptr == NULL) or if (ptr == 0)
            if re.search(r'if\s*\(\s*!?\s*([a-zA-Z0-9_]+)\s*(?:==|!=)?\s*(?:NULL|0)?\s*\)', stripped):
                null_checks.append(idx)

        # 1. Unchecked malloc detection (Critical Segfault & Leaks)
        for m_line, m_var, _ in malloc_matches:
            # Check if within next 5 lines there is a NULL check for m_var
            checked = False
            for lookahead in range(m_line, min(len(lines), m_line + 6)):
                if f"!{m_var}" in lines[lookahead] or f"{m_var} == NULL" in lines[lookahead] or f"{m_var} == 0" in lines[lookahead]:
                    checked = True
                    break
            if not checked and m_var != "unknown":
                segfault_risks.append({
                    "line": m_line,
                    "risk": "UNCHECKED_MALLOC",
                    "severity": "HIGH",
                    "message": f"Pointer '{m_var}' allocated with malloc without verifying if return value is NULL. Will Segfault if memory is full."
                })

        # 2. Memory leak: malloc count > free count in standalone functions
        if len(malloc_matches) > 0 and len(free_matches) == 0:
            # Check if function returns the allocated pointer
            has_return_alloc = any(re.search(r'return\s*\(\s*' + m_var + r'\s*\)', code) for _, m_var, _ in malloc_matches if m_var != "unknown")
            if not has_return_alloc:
                memory_leaks.append({
                    "line": malloc_matches[0][0],
                    "risk": "DEFINITE_MEMORY_LEAK",
                    "severity": "CRITICAL",
                    "message": f"Memory allocated with malloc on line {malloc_matches[0][0]} is never freed in this scope and not returned."
                })

        # 3. Pointer dereference without parameter NULL guard
        # If function takes char *s or void *ptr, does it check if (!s)?
        func_params = re.findall(r'\b(?:char|int|void|t_[a-z_]+)\s*\*\s*([a-zA-Z0-9_]+)', code)
        for param in set(func_params):
            if param in ["argv", "env"]:
                continue
            # Check if param is dereferenced like *param or param[0]
            deref_pattern = re.compile(rf'(\*{param}\b|{param}\s*\[)')
            has_deref = False
            deref_line = 0
            for idx, line in enumerate(lines, 1):
                if deref_pattern.search(line) and not "if" in line and not line.strip().startswith("/*"):
                    has_deref = True
                    deref_line = idx
                    break
            
            # Check if null check exists before deref
            has_guard = False
            for idx in range(0, deref_line):
                if idx < len(lines):
                    if f"!{param}" in lines[idx] or f"{param} == NULL" in lines[idx]:
                        has_guard = True
                        break
            
            if has_deref and not has_guard and deref_line > 0:
                segfault_risks.append({
                    "line": deref_line,
                    "risk": "MISSING_NULL_GUARD",
                    "severity": "MEDIUM",
                    "message": f"Pointer parameter '{param}' is dereferenced on line {deref_line} without guarding against NULL input."
                })

        # 4. Complexity estimation (Nested loops)
        max_loop_depth = 0
        current_depth = 0
        loop_keywords = ["while", "for"]
        for line in lines:
            stripped = line.strip()
            if any(stripped.startswith(k + " ") or stripped.startswith(k + "(") for k in loop_keywords):
                current_depth += 1
                max_loop_depth = max(max_loop_depth, current_depth)
            if "}" in stripped:
                current_depth = max(0, current_depth - 1)

        if max_loop_depth == 0:
            complexity_time = "O(1)"
        elif max_loop_depth == 1:
            complexity_time = "O(n)"
        elif max_loop_depth == 2:
            complexity_time = "O(n²)"
        elif max_loop_depth >= 3:
            complexity_time = f"O(n^{max_loop_depth})"

        if len(malloc_matches) > 0:
            complexity_space = "O(n)"
        else:
            complexity_space = "O(1)"

        return {
            "segfault_risks": segfault_risks,
            "memory_leaks": memory_leaks,
            "complexity_time": complexity_time,
            "complexity_space": complexity_space,
            "safe_pointers": len(segfault_risks) == 0,
            "safe_memory": len(memory_leaks) == 0
        }

    @staticmethod
    def analyze_python(code: str) -> Dict[str, Any]:
        lines = code.split("\n")
        risks = []
        max_loop_depth = 0
        current_depth = 0
        
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("for ") or stripped.startswith("while "):
                current_depth += 1
                max_loop_depth = max(max_loop_depth, current_depth)
            if stripped and not stripped.startswith("#") and len(line) - len(line.lstrip()) == 0:
                current_depth = 0

        complexity_time = "O(1)" if max_loop_depth == 0 else ("O(n)" if max_loop_depth == 1 else f"O(n^{max_loop_depth})")
        return {
            "segfault_risks": [],
            "memory_leaks": [],
            "complexity_time": complexity_time,
            "complexity_space": "O(n)" if "[" in code else "O(1)",
            "safe_pointers": True,
            "safe_memory": True
        }
