import re
from typing import List, Dict, Any

class CodeStandardsEngine:
    """
    Modern, language-agnostic Clean Code Standards & Engineering Best Practices Engine.
    Designed for real-world elite software engineering (no dogmatic 42 school / Norminette restrictions).
    Supports C, C++, Python, JavaScript/TypeScript, HTML, and CSS.
    """

    @staticmethod
    def check_c(code: str, filename: str = "file.c") -> Dict[str, Any]:
        lines = code.split("\n")
        errors = []
        warnings = []
        
        # 1. Check for excessively long lines (> 120 chars) - standard modern readable width
        for idx, line in enumerate(lines, 1):
            expanded = line.replace("\t", "    ")
            if len(expanded) > 120 and not line.strip().startswith("/*") and not line.strip().startswith("//"):
                warnings.append({
                    "rule": "LINE_TOO_LONG",
                    "line": idx,
                    "message": f"Line length ({len(expanded)} chars) exceeds 120 characters. Consider breaking into multiple lines for readability."
                })

        # 2. Function length & Single Responsibility Principle (flag functions > 65 lines)
        in_function = False
        func_name = ""
        func_start = 0
        func_lines_count = 0
        brace_depth = 0
        func_decl_pattern = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_\*\s]+\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^;]*\)\s*\{?$')

        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            if not in_function:
                match = func_decl_pattern.match(stripped)
                if match and not stripped.startswith("typedef") and not stripped.endswith(";"):
                    in_function = True
                    func_name = match.group(1)
                    func_start = idx
                    func_lines_count = 0
                    brace_depth = stripped.count("{") - stripped.count("}")
            else:
                func_lines_count += 1
                brace_depth += stripped.count("{") - stripped.count("}")
                if brace_depth <= 0 and "}" in stripped:
                    in_function = False
                    if func_lines_count > 65:
                        warnings.append({
                            "rule": "LARGE_FUNCTION",
                            "line": func_start,
                            "message": f"Function '{func_name}' is {func_lines_count} lines long. Consider refactoring into smaller modular helper functions."
                        })

        # 3. Deep Nesting Check (> 4 levels of indentation)
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("//") or stripped.startswith("/*"):
                continue
            indent_level = (len(line) - len(line.lstrip(' '))) // 4 + line.count('\t')
            if indent_level >= 5:
                warnings.append({
                    "rule": "DEEP_NESTING",
                    "line": idx,
                    "message": "Excessive nesting depth (>= 5 levels). Consider early returns (guard clauses) to flatten complexity."
                })

        # 4. Obscure / Vague Variable Naming
        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            # Flag declarations of single letter variables that aren't loop indices (i, j, k, n)
            vague_match = re.search(r'\b(?:int|char|float|double|size_t)\s+([a-zA-Z])\s*[,;=]', stripped)
            if vague_match:
                var_name = vague_match.group(1)
                if var_name not in ['i', 'j', 'k', 'n', 'c', 's']:
                    warnings.append({
                        "rule": "VAGUE_NAMING",
                        "line": idx,
                        "message": f"Single-letter variable name '{var_name}'. Use self-documenting, descriptive identifiers."
                    })

        passed = len(errors) == 0
        score_deduction = len(errors) * 15 + len(warnings) * 4
        clean_score = max(60, 100 - score_deduction)

        return {
            "passed": passed,
            "score": clean_score,
            "errors": errors,
            "warnings": warnings
        }

    @staticmethod
    def check_python(code: str, filename: str = "script.py") -> Dict[str, Any]:
        lines = code.split("\n")
        warnings = []
        errors = []

        for idx, line in enumerate(lines, 1):
            if len(line) > 110:
                warnings.append({
                    "rule": "PEP8_LINE_LENGTH",
                    "line": idx,
                    "message": f"Line exceeds 110 characters ({len(line)} chars)."
                })
            # CamelCase in function definitions
            func_match = re.match(r'^\s*def\s+([a-zA-Z0-9_]+)\s*\(', line)
            if func_match:
                fname = func_match.group(1)
                if any(c.isupper() for c in fname) and not fname.startswith("__"):
                    warnings.append({
                        "rule": "PEP8_NAMING",
                        "line": idx,
                        "message": f"Function '{fname}' should use snake_case for idiomatic Python."
                    })
            # Bare except
            if re.search(r'^\s*except\s*:', line):
                warnings.append({
                    "rule": "BARE_EXCEPT",
                    "line": idx,
                    "message": "Bare 'except:' catches SystemExit and KeyboardInterrupt. Catch specific exceptions instead."
                })

        return {
            "passed": len(errors) == 0,
            "score": max(70, 100 - len(warnings) * 5),
            "errors": errors,
            "warnings": warnings
        }

    @staticmethod
    def check_javascript(code: str, filename: str = "script.js") -> Dict[str, Any]:
        lines = code.split("\n")
        warnings = []
        errors = []

        for idx, line in enumerate(lines, 1):
            stripped = line.strip()
            # 1. var usage
            if re.search(r'\bvar\s+[a-zA-Z0-9_$]+', stripped):
                warnings.append({
                    "rule": "NO_VAR",
                    "line": idx,
                    "message": "Use 'const' or 'let' instead of 'var' to avoid hoisting bugs and scope pollution."
                })
            # 2. Loose equality
            if re.search(r'[^!=]==[^=]', stripped) and "===" not in stripped:
                warnings.append({
                    "rule": "STRICT_EQUALITY",
                    "line": idx,
                    "message": "Use strict equality '===' instead of loose equality '==' to prevent unexpected type coercion."
                })
            if re.search(r'!=[^=]', stripped) and "!==" not in stripped:
                warnings.append({
                    "rule": "STRICT_INEQUALITY",
                    "line": idx,
                    "message": "Use strict inequality '!==' instead of '!=' to prevent unexpected type coercion."
                })
            # 3. console.log
            if "console.log(" in stripped and not stripped.startswith("//"):
                warnings.append({
                    "rule": "NO_CONSOLE",
                    "line": idx,
                    "message": "Debug 'console.log' found. Clean up or use a structured logging utility."
                })

        return {
            "passed": len(errors) == 0,
            "score": max(65, 100 - len(warnings) * 6),
            "errors": errors,
            "warnings": warnings
        }

    @staticmethod
    def check_web(code: str, language: str = "html") -> Dict[str, Any]:
        warnings = []
        errors = []

        if language == "html":
            if "<html" in code.lower() and not re.search(r'<meta[^>]+name=["\']viewport["\']', code, re.IGNORECASE):
                warnings.append({
                    "rule": "VIEWPORT_META",
                    "line": 1,
                    "message": "Missing responsive '<meta name=\"viewport\" content=\"...\">' tag in <head>."
                })
            # Image without alt
            img_matches = re.finditer(r'<img\s+([^>]+)>', code, re.IGNORECASE)
            for m in img_matches:
                if "alt=" not in m.group(1).lower():
                    warnings.append({
                        "rule": "IMG_ALT_MISSING",
                        "line": None,
                        "message": "Accessibility: <img> element is missing an 'alt' attribute."
                    })
            # Inline styles
            if 'style="' in code or "style='" in code:
                warnings.append({
                    "rule": "INLINE_STYLES",
                    "line": None,
                    "message": "Avoid inline style attributes. Use CSS classes and stylesheet separation."
                })
        elif language == "css":
            if "!important" in code:
                warnings.append({
                    "rule": "AVOID_IMPORTANT",
                    "line": None,
                    "message": "Overuse of '!important' damages CSS specificity and maintainability."
                })

        return {
            "passed": len(errors) == 0,
            "score": max(70, 100 - len(warnings) * 8),
            "errors": errors,
            "warnings": warnings
        }

    @staticmethod
    def check_generic(code: str, language: str) -> Dict[str, Any]:
        if language in ["javascript", "js", "typescript", "ts"]:
            return CodeStandardsEngine.check_javascript(code)
        if language in ["html", "css"]:
            return CodeStandardsEngine.check_web(code, language)
        if language in ["python", "py"]:
            return CodeStandardsEngine.check_python(code)
        if language in ["c", "cpp"]:
            return CodeStandardsEngine.check_c(code)

        lines = code.split("\n")
        warnings = []
        for idx, line in enumerate(lines, 1):
            if "TODO" in line or "FIXME" in line:
                warnings.append({
                    "rule": "TODO_FOUND",
                    "line": idx,
                    "message": "Unresolved TODO/FIXME comment found."
                })
        return {
            "passed": True,
            "score": 95,
            "errors": [],
            "warnings": warnings
        }

NorminetteEngine = CodeStandardsEngine  # Backward-compatible alias
