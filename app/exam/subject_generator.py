"""
DevGym AI - Subject Generator (AI-Powered Dynamic Challenge Creation)

Uses the AI-API bridge to generate coding challenges from scratch.
The AI creates the entire subject: title, description, requirements,
starter code, test scenarios, and expected behavior — then saves
everything to disk for the student to solve in VS Code / Vim.
"""

import re
import json
import uuid
import logging
from typing import Optional, Dict, Any, List
from .subjects_catalog import (
    SubjectSchema, TestScenario, SubjectStore,
    AVAILABLE_TRACKS, DIFFICULTY_LEVELS,
    clean_escape_sequences_in_text, format_inline_escape,
    strip_hint_prefix
)
from ..ai_client import ai_client
from ..workspace_manager import workspace_manager

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────
# Extension mapping
# ─────────────────────────────────────────────────────────────────

EXT_MAP = {
    "c": "c", "cpp": "cpp", "python": "py", "javascript": "js",
    "typescript": "ts", "html": "html", "css": "css", "web": "html",
    "php": "php", "laravel": "php", "jquery": "js", "react": "jsx",
    "mysql": "sql", "java": "java", "algo": "algo"
}


# ─────────────────────────────────────────────────────────────────
# Universal Pedagogical Ladder (Level 00 - Level 99)
# ─────────────────────────────────────────────────────────────────

def get_curriculum_guidance(language: str, level: int) -> Dict[str, Any]:
    """
    Returns strict pedagogical boundaries for any language based on student level (00-99).
    Prevents the AI from jumping to advanced concepts for beginners.
    """
    norm_lang = workspace_manager.normalize_language(language)

    if level <= 5:
        # Tier 0: Ground Zero (Novice Foundations)
        if norm_lang in ("c", "cpp"):
            return {
                "tier": "Level 00-05: Ground Zero Foundations (Trainee Novice)",
                "focus": "The absolute simplest building blocks: single character output with write(), printing strings, basic arithmetic, simple conditionals (if/else), checking positive/negative.",
                "allowed_functions": "ONLY ['write']. STRICTLY FORBIDDEN: malloc, free, dynamic memory, pointer arithmetic, complex algorithms!",
                "time_limit": 15,
                "archetypes": "Printing a specific character (aff_a), printing the alphabet (ft_print_alphabet), checking if number is negative (ft_is_negative), simple countdown (ft_countdown), simple arithmetic."
            }
        elif norm_lang == "python":
            return {
                "tier": "Level 00-05: Ground Zero Foundations (Python Novice)",
                "focus": "Basic standard output print(), basic variable types (int, str, float), basic math operations, simple if/else branching.",
                "allowed_functions": "Standard basic built-in functions only. STRICTLY FORBIDDEN: classes, advanced data structures, recursion, complex modules!",
                "time_limit": 15,
                "archetypes": "Printing formatted output, simple math calculations, checking even/odd, simple string greetings, basic comparisons."
            }
        elif norm_lang == "typescript":
            return {
                "tier": "Level 00-05: Ground Zero Foundations (TypeScript Novice)",
                "focus": "Primitive type annotations (string, number, boolean), typed variables, typed function parameters and return types, simple if/else.",
                "allowed_functions": "Standard primitives only. FORBIDDEN: generics, utility types, classes, decorators!",
                "time_limit": 15,
                "archetypes": "Typed greeting function, typed arithmetic calculator, typed boolean validator, simple string formatter."
            }
        elif norm_lang in ("javascript", "web"):
            return {
                "tier": "Level 00-05: Ground Zero Foundations (Novice)",
                "focus": "Basic console.log output, primitive types (number, string, boolean), basic operators, simple if/else conditionals.",
                "allowed_functions": "Standard primitives only. STRICTLY FORBIDDEN: async/await, closures, prototypes, event loops, DOM manipulation!",
                "time_limit": 15,
                "archetypes": "Logging messages, simple calculations, checking conditions, basic string concatenation."
            }
        elif norm_lang == "php":
            return {
                "tier": "Level 00-05: Ground Zero Foundations (PHP Novice)",
                "focus": "Basic output with echo / print, scalar variables ($var), string concatenation with dot (.), basic arithmetic, simple if/else branching.",
                "allowed_functions": "Standard basic primitives only. STRICTLY FORBIDDEN: classes, OOP, superglobals, database, complex frameworks!",
                "time_limit": 15,
                "archetypes": "Echoing greetings, simple arithmetic calculator, checking positive/negative, basic string concatenation."
            }
        elif norm_lang == "laravel":
            return {
                "tier": "Level 00-05: Ground Zero Foundations (Laravel Novice)",
                "focus": "Basic web routes (Route::get), returning plain strings or JSON from closures, introductory Blade syntax ({{ $var }}).",
                "allowed_functions": "Basic Route facade and Blade only. FORBIDDEN: Eloquent, migrations, middleware, complex controllers!",
                "time_limit": 15,
                "archetypes": "Route returning a welcome string, route returning JSON status, simple Blade view rendering a variable."
            }
        elif norm_lang == "react":
            return {
                "tier": "Level 00-05: Ground Zero Foundations (React Novice)",
                "focus": "Pure JSX syntax, rendering simple elements, basic stateless functional components returning JSX.",
                "allowed_functions": "React JSX only. STRICTLY FORBIDDEN: useState, useEffect, context, custom hooks, Redux!",
                "time_limit": 15,
                "archetypes": "Greeting component with static text, UserCard component with hardcoded JSX, button component rendering JSX."
            }
        elif norm_lang == "jquery":
            return {
                "tier": "Level 00-05: Ground Zero Foundations (jQuery Novice)",
                "focus": "Document ready $(document).ready(), selecting elements by ID and class ($('#id'), $('.class')), getting/setting text with .text() and .html().",
                "allowed_functions": "Basic jQuery selectors and text/html methods only. FORBIDDEN: AJAX, complex animations, plugins!",
                "time_limit": 15,
                "archetypes": "Setting text of an element, reading text from element, selecting element by ID on ready, updating HTML content."
            }
        elif norm_lang == "mysql":
            return {
                "tier": "Level 00-05: Ground Zero Foundations (SQL Novice)",
                "focus": "Fundamental SELECT queries: SELECT columns FROM table, basic WHERE equality and comparison (=, !=, >, <), ORDER BY, LIMIT.",
                "allowed_functions": "Standard SELECT queries (WHERE, ORDER BY, LIMIT) only.",
                "time_limit": 15,
                "archetypes": "Selecting all rows from a table, filtering rows by category or age, sorting results by name, limiting top 5 records."
            }
        else:
            return {
                "tier": "Level 00-05: Ground Zero Foundations",
                "focus": "Basic output, primitive variables, simple arithmetic, basic if/else branching.",
                "allowed_functions": "Basic standard I/O only. STRICTLY FORBIDDEN: advanced concepts!",
                "time_limit": 15,
                "archetypes": "Hello world variations, basic arithmetic, simple conditionals."
            }

    elif level <= 15:
        # Tier 1: Control Flow & Basic Loops
        if norm_lang in ("c", "cpp"):
            return {
                "tier": "Level 06-15: Control Flow & Basic Loops (Apprentice)",
                "focus": "While / for loops, counters, basic functions with parameters, passing variables by value or reference, basic string inspection (reading string length).",
                "allowed_functions": "ONLY ['write']. STRICTLY FORBIDDEN: malloc, free, dynamic memory, linked lists!",
                "time_limit": 20,
                "archetypes": "String length (ft_strlen), swapping two variables (ft_swap), division and modulo (ft_div_mod), printing numbers loop (ft_putnbr), simple string loop."
            }
        elif norm_lang == "python":
            return {
                "tier": "Level 06-15: Loops & Simple Functions",
                "focus": "for / while loops, defining simple functions with parameters and return values, basic string indexing, lists basics.",
                "allowed_functions": "Standard built-ins only. FORBIDDEN: complex algorithms, classes, generators.",
                "time_limit": 20,
                "archetypes": "Sum of numbers in a loop, string length counter, finding max of three numbers, reversing a string with a loop."
            }
        elif norm_lang == "typescript":
            return {
                "tier": "Level 06-15: Typed Arrays, Functions & Basic Interfaces",
                "focus": "Typed arrays (type[]), tuple types, defining simple interfaces, function signatures with optional parameters (arg?: type), basic enums.",
                "allowed_functions": "Standard TypeScript types. FORBIDDEN: generics, advanced utility types, decorators.",
                "time_limit": 20,
                "archetypes": "Function filtering typed array of numbers, interface for User object, tuple representing coordinate point, enum for status codes."
            }
        elif norm_lang == "php":
            return {
                "tier": "Level 06-15: Control Flow, Functions & Indexed Arrays",
                "focus": "for / foreach / while loops, defining functions with type declarations, indexed arrays ($arr = []), basic string functions (strlen, str_replace).",
                "allowed_functions": "Standard PHP built-in functions. FORBIDDEN: OOP classes, databases, superglobals.",
                "time_limit": 20,
                "archetypes": "Calculating sum of array elements with foreach, finding maximum number, counting vowel occurrences, formatted string helper function."
            }
        elif norm_lang == "laravel":
            return {
                "tier": "Level 06-15: Basic Controllers & Blade Templates",
                "focus": "Artisan Controller creation, routing to controller methods, passing view data with compact(), Blade directives (@if, @foreach, @extends, @yield).",
                "allowed_functions": "Standard Laravel Controllers and Blade engine.",
                "time_limit": 20,
                "archetypes": "UserController listing static users, Blade view displaying list of items with @foreach, master layout with @section and @yield."
            }
        elif norm_lang == "react":
            return {
                "tier": "Level 06-15: Props & Component Composition",
                "focus": "Passing and destructuring props in functional components, rendering lists of elements with map() and unique key prop, conditional rendering with ternary or &&.",
                "allowed_functions": "React props & JSX. FORBIDDEN: useState, useEffect, context.",
                "time_limit": 20,
                "archetypes": "UserBadge component accepting name and avatar props, ProductList component mapping over an array of products with keys, Notification banner showing conditionally."
            }
        elif norm_lang == "jquery":
            return {
                "tier": "Level 06-15: Event Handling & CSS Classes",
                "focus": "Event handling (.click(), .on('input')), toggling and adding classes (.addClass(), .removeClass(), .toggleClass()), manipulating CSS (.css()).",
                "allowed_functions": "jQuery events and DOM styling.",
                "time_limit": 20,
                "archetypes": "Button click event changing paragraph text, toggling active class on click, changing background color on hover, input character counter."
            }
        elif norm_lang == "mysql":
            return {
                "tier": "Level 06-15: Compound Filters & Pattern Matching",
                "focus": "Combining conditions with AND, OR, NOT, value sets with IN (...), range filtering with BETWEEN, pattern matching with LIKE ('%...%'), checking IS NULL.",
                "allowed_functions": "Standard SQL filtering expressions.",
                "time_limit": 20,
                "archetypes": "Finding users with specific email domains (LIKE '%@gmail.com'), querying active items within price range (BETWEEN), filtering status IN ('active', 'pending')."
            }
        else:
            return {
                "tier": "Level 06-15: Loops & Functions",
                "focus": "Loops, function definitions, basic parameters, return values, basic array traversal.",
                "allowed_functions": "Standard built-ins. FORBIDDEN: complex data structures.",
                "time_limit": 20,
                "archetypes": "Loop counters, basic function logic, simple string/array traversal."
            }

    elif level <= 30:
        # Tier 2: In-place Arrays & Intermediate State
        if norm_lang in ("c", "cpp"):
            return {
                "tier": "Level 16-30: Pointers & In-place Transformations (Junior)",
                "focus": "Pointer arithmetic, in-place string and array transformations, string copying, string comparison, ASCII conversion (atoi).",
                "allowed_functions": "ONLY ['write']. STILL NO malloc or free! In-place memory and stack buffers only!",
                "time_limit": 30,
                "archetypes": "String copy (ft_strcpy), string comparison (ft_strcmp), array reversal in-place, string to integer (ft_atoi), rot_13, search in string (ft_strchr)."
            }
        elif norm_lang == "typescript":
            return {
                "tier": "Level 16-30: Advanced Interfaces, Union Types & Aliases",
                "focus": "type vs interface, union types (|), intersection types (&), literal types, readonly properties, optional properties, type narrowing with typeof.",
                "allowed_functions": "Standard TypeScript type system.",
                "time_limit": 30,
                "archetypes": "Discriminated union for API responses (Success | Error), interface extending base interface, readonly config object, type guard function."
            }
        elif norm_lang == "php":
            return {
                "tier": "Level 16-30: Associative Arrays, Array Functions & Forms",
                "focus": "Associative arrays (key => value), array functions (array_map, array_filter, array_merge, in_array), string parsing, form processing ($_POST, $_GET).",
                "allowed_functions": "Standard PHP library and array functions.",
                "time_limit": 30,
                "archetypes": "Filtering list of associative user arrays by age, merging configuration arrays, parsing URL query strings, validating submitted form inputs."
            }
        elif norm_lang == "laravel":
            return {
                "tier": "Level 16-30: Request Handling & Input Validation",
                "focus": "Form Request validation, validation rules (required, email, numeric, unique), flash session messages, route redirects with errors.",
                "allowed_functions": "Laravel Request, Validator, and Redirect responses.",
                "time_limit": 30,
                "archetypes": "Contact form controller validating name/email/message, custom validation rules, redirecting back with error bag, sanitizing request inputs."
            }
        elif norm_lang == "react":
            return {
                "tier": "Level 16-30: State Management with useState",
                "focus": "useState hook, immutable state updates, handling form inputs (controlled components), multi-field forms, counter & toggle state.",
                "allowed_functions": "React.useState, standard DOM events.",
                "time_limit": 30,
                "archetypes": "Interactive counter component with increment/decrement/reset, controlled login form, todo item with completion toggle, accordion component."
            }
        elif norm_lang == "jquery":
            return {
                "tier": "Level 16-30: DOM Traversal & Manipulation",
                "focus": "Traversing the DOM (.parent(), .children(), .find(), .siblings(), .closest()), manipulating DOM (.append(), .prepend(), .remove(), .empty()), attribute data (.attr(), .data()).",
                "allowed_functions": "jQuery DOM traversal & manipulation methods.",
                "time_limit": 30,
                "archetypes": "Dynamic item addition to list with delete button, finding closest table row on click, reading data-* attributes, clearing form inputs."
            }
        elif norm_lang == "mysql":
            return {
                "tier": "Level 16-30: Aggregations & Grouping",
                "focus": "Aggregate functions: COUNT(), SUM(), AVG(), MIN(), MAX(), GROUP BY clause, filtering aggregated groups with HAVING clause.",
                "allowed_functions": "SQL aggregate and grouping clauses.",
                "time_limit": 30,
                "archetypes": "Counting orders per customer, calculating average order value per category, finding departments with total salary > 100k (HAVING), finding min/max product price per brand."
            }
        else:
            return {
                "tier": "Level 16-30: Intermediate String & Array Manipulation",
                "focus": "Array transformations, string parsing, searching, frequency counts, basic sorting.",
                "allowed_functions": "Standard library.",
                "time_limit": 30,
                "archetypes": "Word counting, string transformations, finding duplicates, simple search."
            }

    elif level <= 50:
        # Tier 3: Dynamic Memory, OOP & Core Integrations
        if norm_lang in ("c", "cpp"):
            return {
                "tier": "Level 31-50: Dynamic Memory & Core Algorithms (Autonomous)",
                "focus": "NOW dynamic allocation (malloc, free) is introduced! String duplication, string joining, string splitting into 2D arrays, basic sorting algorithms.",
                "allowed_functions": "['write', 'malloc', 'free'].",
                "time_limit": 45,
                "archetypes": "String duplication (ft_strdup), string join (ft_strjoin), string split (ft_split), matrix allocation, bubble sort, selection sort."
            }
        elif norm_lang == "typescript":
            return {
                "tier": "Level 31-50: Generics & Object-Oriented TypeScript",
                "focus": "Generic functions (<T>), generic interfaces and classes, type constraints (T extends object), access modifiers (public, private, protected, readonly), abstract classes.",
                "allowed_functions": "Standard TypeScript Generics and OOP.",
                "time_limit": 45,
                "archetypes": "Generic Stack or Queue class, generic repository interface, abstract Shape class with typed subclasses, generic data-fetch wrapper function."
            }
        elif norm_lang == "php":
            return {
                "tier": "Level 31-50: Object-Oriented PHP & Exception Handling",
                "focus": "OOP classes, constructor property promotion, access visibility (public, private, protected), inheritance, interfaces, abstract classes, custom exceptions and try/catch blocks.",
                "allowed_functions": "Standard PHP OOP features.",
                "time_limit": 45,
                "archetypes": "BankAccount class with deposit/withdraw and custom InsufficientFundsException, PaymentGateway interface with Stripe/PayPal implementations, abstract Vehicle class."
            }
        elif norm_lang == "laravel":
            return {
                "tier": "Level 31-50: Eloquent ORM, Migrations & CRUD",
                "focus": "Creating database migrations, defining Eloquent models, complete CRUD controllers, query builder (where, orderBy, paginate), model mass assignment ($fillable).",
                "allowed_functions": "Laravel Eloquent, Migrations, Query Builder.",
                "time_limit": 45,
                "archetypes": "PostController with full CRUD operations, Post migration with foreign keys, paginated blog query with search filter, soft-deletes implementation."
            }
        elif norm_lang == "react":
            return {
                "tier": "Level 31-50: Lifecycle & Side Effects with useEffect",
                "focus": "useEffect hook, API data fetching, handling loading and error states, cleanup functions (timers, event listeners), dependency array management.",
                "allowed_functions": "React.useState, React.useEffect, fetch API.",
                "time_limit": 45,
                "archetypes": "Data-fetching component with loading spinner and error message, debounced search bar with timer cleanup, window resize listener component, polling clock."
            }
        elif norm_lang == "jquery":
            return {
                "tier": "Level 31-50: Effects, Animations & AJAX Requests",
                "focus": "Effects & animations (.fadeIn(), .fadeOut(), .slideToggle(), .animate()), AJAX requests ($.ajax(), $.getJSON(), $.post()), form serialization (.serialize()).",
                "allowed_functions": "jQuery effects & AJAX modules.",
                "time_limit": 45,
                "archetypes": "Submitting form via AJAX without page reload, fetching JSON user data and rendering list, animated dropdown menu, notification toast with auto fadeout."
            }
        elif norm_lang == "mysql":
            return {
                "tier": "Level 31-50: Table Relationships & JOINS",
                "focus": "Relational queries using INNER JOIN, LEFT JOIN, RIGHT JOIN, multiple table joins, joining on foreign keys, aliasing tables.",
                "allowed_functions": "SQL JOIN operations and relational queries.",
                "time_limit": 45,
                "archetypes": "Listing all users with their orders (INNER JOIN), listing all customers including those without orders (LEFT JOIN), joining users, orders, and products in a 3-table query, finding orphaned records."
            }
        else:
            return {
                "tier": "Level 31-50: Algorithms & Data Structures",
                "focus": "Hash tables, binary search, sorting algorithms, 2D matrices, object-oriented design.",
                "allowed_functions": "Standard library.",
                "time_limit": 45,
                "archetypes": "Hash map lookups, matrix manipulation, sorting algorithms, structured data classes."
            }

    elif level <= 70:
        # Tier 4: Advanced Systems, Relationships & Architecture
        if norm_lang in ("c", "cpp"):
            return {
                "tier": "Level 51-70: Linked Lists, Structs & Recursion (Craftsman)",
                "focus": "Singly and doubly linked lists, custom structs, bitwise operators, recursion, file descriptors and buffered I/O.",
                "allowed_functions": "['write', 'malloc', 'free', 'read', 'open', 'close'].",
                "time_limit": 60,
                "archetypes": "Linked list operations (ft_list_push_back, ft_list_size, ft_list_remove_if), get_next_line, bitwise flags, recursive flood fill."
            }
        elif norm_lang == "typescript":
            return {
                "tier": "Level 51-70: Utility Types, Type Guards & Declaration Files",
                "focus": "Utility types (Partial<T>, Pick<T, K>, Omit<T, K>, Record<K, T>, ReturnType<T>), custom type guards (is keyword), keyof & typeof operators, ambient declarations (.d.ts).",
                "allowed_functions": "Full TypeScript utility type system.",
                "time_limit": 60,
                "archetypes": "Transforming API payload using Pick/Omit, custom type predicate function (isFish), building typed dictionary with Record, deep partial utility implementation."
            }
        elif norm_lang == "php":
            return {
                "tier": "Level 51-70: Advanced OOP, Traits, Namespaces & PDO",
                "focus": "Namespaces, PSR standards, Traits for code reuse, PDO prepared statements with transactions, anonymous classes, generators (yield), Dependency Injection.",
                "allowed_functions": "Full modern PHP standard library & PDO.",
                "time_limit": 60,
                "archetypes": "Database class using PDO with prepared statements and parameter binding, LoggerTrait used across multiple service classes, generator yielding large file line-by-line."
            }
        elif norm_lang == "laravel":
            return {
                "tier": "Level 51-70: Eloquent Relationships, Middleware & API Resources",
                "focus": "Advanced Eloquent relationships (hasMany, belongsTo, belongsToMany with pivot, polymorphic), custom HTTP Middleware, Authentication & Authorization Gates/Policies, API Resources.",
                "allowed_functions": "Laravel framework services, Eloquent relations, Middleware, Gate/Policy.",
                "time_limit": 60,
                "archetypes": "User-Roles-Permissions system with belongsToMany and pivot data, custom CheckAdminRole middleware, PostPolicy verifying post author, API Resource transforming model data."
            }
        elif norm_lang == "react":
            return {
                "tier": "Level 51-70: Advanced Hooks, Context API & Custom Hooks",
                "focus": "useReducer for complex state machines, Context API for global state management without prop-drilling, custom reusable hooks (useFetch, useDebounce, useLocalStorage), useRef for DOM.",
                "allowed_functions": "React full hooks API (useReducer, useContext, useRef, custom hooks).",
                "time_limit": 60,
                "archetypes": "Theme/Auth Context provider with custom consumer hook, shopping cart managed with useReducer, useLocalStorage custom hook syncing state with browser storage."
            }
        elif norm_lang == "jquery":
            return {
                "tier": "Level 51-70: Custom Plugins, Dynamic Delegation & Architecture",
                "focus": "Writing reusable jQuery plugins ($.fn.myPlugin), dynamic event delegation ($(document).on('click', selector)), managing complex UI widgets (tabs, modals, tooltips).",
                "allowed_functions": "jQuery plugin architecture & event delegation.",
                "time_limit": 60,
                "archetypes": "Writing a reusable modal dialog plugin with options and callbacks, accessible tabbed content widget, dynamic infinite scroll with AJAX."
            }
        elif norm_lang == "mysql":
            return {
                "tier": "Level 51-70: Subqueries, DDL Schema & Data Modification",
                "focus": "Nested subqueries (IN, EXISTS), correlated subqueries, data modification (INSERT INTO ... SELECT, UPDATE with JOIN), table schema creation with constraints (PRIMARY, FOREIGN KEY, UNIQUE).",
                "allowed_functions": "Full SQL DDL and DML statements.",
                "time_limit": 60,
                "archetypes": "Finding employees who earn more than their department average (correlated subquery), inserting bulk records from another table, designing e-commerce schema with foreign key cascades."
            }
        else:
            return {
                "tier": "Level 51-70: Advanced Structures & Recursion",
                "focus": "Trees, graphs, recursion, file I/O, bitwise operations, asynchronous pipelines.",
                "allowed_functions": "Full standard library.",
                "time_limit": 60,
                "archetypes": "Tree traversals, graph BFS/DFS, recursive solvers, file parsing pipelines."
            }

    else:
        # Tier 5: Systems Architecture & High Mastery (Level 71-99)
        if norm_lang == "mysql":
            return {
                "tier": "Level 71-99: Master Database Architecture & High Performance",
                "focus": "Common Table Expressions (WITH RECURSIVE), Window Functions (ROW_NUMBER, RANK, DENSE_RANK, LAG, LEAD), query plan analysis with EXPLAIN, transaction isolation levels & ACID, stored procedures and triggers.",
                "allowed_functions": "All MySQL 8+ features, window functions, CTEs, stored procedures.",
                "time_limit": 90,
                "archetypes": "Recursive CTE generating hierarchical org chart, ranking sales employees per region using DENSE_RANK(), optimizing slow multi-join query using indexing, stored procedure with transaction rollback."
            }
        elif norm_lang == "react":
            return {
                "tier": "Level 71-99: Enterprise React Architecture & Performance",
                "focus": "Performance optimization with useMemo, useCallback, React.memo, code splitting with React.lazy and Suspense, Error Boundaries, state machine architectures.",
                "allowed_functions": "Full React concurrent features, memoization, code-splitting.",
                "time_limit": 90,
                "archetypes": "Highly optimized virtualized data grid, resilient Error Boundary component tree, custom state machine managing multi-step checkout flow."
            }
        elif norm_lang == "laravel":
            return {
                "tier": "Level 71-99: Enterprise Laravel Systems & Architecture",
                "focus": "Service Providers, Repository & Service Layer patterns, queued jobs and event listeners, caching strategies with Redis, custom Artisan commands, integration tests with Pest/PHPUnit.",
                "allowed_functions": "Full Laravel enterprise architecture.",
                "time_limit": 90,
                "archetypes": "Queued notification system with rate limiting, Repository pattern with Redis caching layer, custom Artisan command orchestrating data migration."
            }
        elif norm_lang == "typescript":
            return {
                "tier": "Level 71-99: Advanced Type Metaprogramming",
                "focus": "Mapped types, conditional types with infer keyword, template literal types, recursive type definitions, building typed mini-frameworks or router types.",
                "allowed_functions": "Full TypeScript type-level computation.",
                "time_limit": 90,
                "archetypes": "Type-safe route parameter parser using template literals, DeepReadonly or DeepRequired mapped type, recursive JSON value type, type-safe event emitter."
            }
        elif norm_lang == "php":
            return {
                "tier": "Level 71-99: PHP Engine Internals & High-Performance Architecture",
                "focus": "Custom MVC micro-framework architecture, PSR-11 dependency injection container, fiber concurrency (PHP 8.1+), memory optimization, automated unit testing with PHPUnit.",
                "allowed_functions": "Full PHP 8+ engine capabilities.",
                "time_limit": 90,
                "archetypes": "Building a custom DI container from scratch using reflection, high-throughput asynchronous worker using fibers, clean architecture domain layer."
            }
        else:
            return {
                "tier": "Level 71-99: Master Systems & Architecture (Architect)",
                "focus": "Complex systems-level challenges: custom memory allocators, interpreters/parsers, concurrency/threading, high-performance optimization, unix piping/signals.",
                "allowed_functions": "All necessary system calls and runtime capabilities.",
                "time_limit": 90,
                "archetypes": "Mini-interpreters, custom malloc/free allocator, thread pool, pipe/fork pipelines, optimized algorithms."
            }


class SubjectGenerator:
    """
    Generates complete coding challenges using the AI-API bridge.
    Each generated subject is persisted to disk so the student can:
      1. Read the SUBJECT.md
      2. Code the solution in VS Code / Vim
      3. Submit for AI evaluation
    """

    def __init__(self):
        self.store = SubjectStore(workspace_manager.challenges_dir)

    async def generate(
        self,
        language: str,
        difficulty: str = "Medium",
        track: Optional[str] = None,
        topic: Optional[str] = None,
        open_in_editor: bool = False,
        student_context: Optional[str] = None,
        mode: str = "training",
        student_level: int = 0
    ) -> Dict[str, Any]:
        """
        Ask the AI to generate a brand-new coding challenge.
        Returns the generated SubjectSchema + workspace file paths.
        """

        # Validate inputs
        language = language.lower()
        if difficulty not in DIFFICULTY_LEVELS:
            difficulty = "Medium"

        # Resolve track from language if not specified
        if not track:
            for track_key, info in AVAILABLE_TRACKS.items():
                if language in info["languages"]:
                    track = track_key
                    break
            if not track:
                track = "c_systems"

        # Obtain curriculum guidance for student level
        curriculum = get_curriculum_guidance(language, student_level)

        # Build the generation prompt
        prompt = self._build_generation_prompt(
            language=language,
            difficulty=difficulty,
            track=track,
            topic=topic,
            student_context=student_context,
            mode=mode,
            student_level=student_level,
            curriculum=curriculum
        )

        # Call AI-API
        ai_status = await ai_client.check_status()
        if not ai_status.get("online"):
            raise RuntimeError(
                "API connection failed. Cannot generate challenges. "
                "Please check your internet connection or verify your API status."
            )

        # Call AI-API with retry mechanism for truncated JSON responses
        max_retries = 3
        for attempt in range(max_retries):
            raw_response = await ai_client.send_chat(prompt)
            
            try:
                # Parse the AI response into a SubjectSchema
                subject = self._parse_ai_response(
                    raw_response=raw_response,
                    language=language,
                    track=track,
                    difficulty=difficulty,
                    student_level=student_level,
                    mode=mode
                )
                break  # Success
            except ValueError as e:
                if attempt == max_retries - 1:
                    raise e  # Propagate the error if all retries fail
                print(f"  \033[93mAI response was truncated or invalid. Retrying ({attempt + 1}/{max_retries})...\033[0m")

        # Save to disk in the dedicated folder: workspace/<lang>/<Training|Exam>/<slug>/
        norm_lang = workspace_manager.normalize_language(language)
        folder_path = self.store.save(subject, workspace_dir=workspace_manager.workspace_dir, mode=mode)

        mode_folder = "Exam" if mode.lower() == "exam" else "Training"
        rel_folder = f"{norm_lang}/{mode_folder}/{subject.slug}"
        subject_md_path = f"{rel_folder}/SUBJECT.md"

        # Open in editor if requested
        if open_in_editor:
            workspace_manager.open_editor(folder_path)

        return {
            "subject": subject.model_dump(),
            "folder_path": folder_path,
            "relative_folder": rel_folder,
            "subject_md_path": subject_md_path,
            "required_files": subject.required_files,
            "language": norm_lang,
            "mode": mode
        }

    def _build_generation_prompt(
        self,
        language: str,
        difficulty: str,
        track: str,
        topic: Optional[str] = None,
        student_context: Optional[str] = None,
        mode: str = "training",
        student_level: int = 0,
        curriculum: Optional[Dict[str, Any]] = None
    ) -> str:
        """Build the AI prompt that generates a complete subject strictly calibrated to curriculum level."""
        norm_lang = workspace_manager.normalize_language(language)
        if not curriculum:
            curriculum = get_curriculum_guidance(language, student_level)

        tier_title = curriculum.get("tier", f"Level {student_level:02d}")
        tier_focus = curriculum.get("focus", "")
        tier_archetypes = curriculum.get("archetypes", "")
        tier_allowed = curriculum.get("allowed_functions", "All")
        time_limit_val = curriculum.get("time_limit", 15 if student_level <= 5 else 30 if student_level <= 15 else 45)

        ext = EXT_MAP.get(norm_lang, norm_lang)

        schema_instruction = (
            "12. SETUP ENVIRONMENT / STARTER DATA (IF APPLICABLE):\n"
            "   - RULE A (Needs Existing Environment): If the student's task is to manipulate existing data or structures (e.g., writing SQL SELECTs, writing CSS for an HTML page, parsing a JSON file), you MUST provide the FULL raw setup code (e.g., raw SQL CREATE/INSERT, raw HTML, raw JSON) inside standard markdown code blocks so they can set up their local environment.\n"
            "   - RULE B (Building the Environment): If the task is to build the structure itself (e.g., writing CREATE TABLE, building an HTML layout from scratch), DO NOT give the raw code. Instead, you MUST provide a detailed visual representation to guide them. You can use as many plain Markdown tables or plain text ASCII diagrams as you need. For example, in SQL exercises with multiple tables, provide a separate detailed Markdown table for EACH database table showing its specific columns, data types, and constraints. DO NOT summarize everything into a single tiny table. Be exhaustive and clear. DO NOT use Mermaid diagrams. IF USING MARKDOWN TABLES, YOU MUST PAD THE COLUMNS WITH SPACES SO THE PIPES '|' ALIGN PERFECTLY VERTICALLY.\n"
            "   - RULE C (Not Needed): If the exercise is a standalone function (e.g., C algorithms) or doesn't need starter data, leave 'schema_sql' COMPLETELY EMPTY. Do not write filler text."
        )
        json_schema_field = '  "schema_sql": "```sql\\nraw code here\\n``` OR visual markdown tables OR empty string (NO MERMAID)",'

        if norm_lang == "web":
            req_files_sample = '["index.html", "style.css"]'
        elif norm_lang in ("c", "cpp"):
            req_files_sample = f'["ft_exercise_name.{ext}"]'
        else:
            req_files_sample = f'["exercise_name.{ext}"]'

        if norm_lang in ("c", "cpp"):
            if student_level <= 15:
                sample_allowed = '["write"]'
                strict_level_rule = (
                    "CRITICAL PEDAGOGICAL BOUNDARY (LEVEL 00-15 NOVICE):\n"
                    "- The student is a beginner / novice at Level 00-15.\n"
                    "- YOU MUST ONLY ALLOW ['write']. NEVER ALLOW malloc OR free!\n"
                    "- The exercise MUST NOT require any dynamic memory allocation, structs, or linked lists.\n"
                    "- Stick strictly to character/string output using write(), basic variables, simple math, or basic loops.\n"
                    "- For Level 00-05: Absolute basics only (printing characters/strings, basic if/else, numbers)."
                )
            elif student_level <= 30:
                sample_allowed = '["write"]'
                strict_level_rule = (
                    "PEDAGOGICAL BOUNDARY (LEVEL 16-30 JUNIOR):\n"
                    "- Focus on in-place array/string transformations, pointer basics, or ASCII conversions (ft_strcpy, ft_strcmp, ft_atoi).\n"
                    "- STILL NO malloc or free! In-place memory and stack buffers only!\n"
                    "- Allowed functions: ['write']."
                )
            elif student_level <= 50:
                sample_allowed = '["write", "malloc", "free"]'
                strict_level_rule = (
                    "PEDAGOGICAL BOUNDARY (LEVEL 31-50 AUTONOMOUS):\n"
                    "- Dynamic memory is now unlocked (malloc, free).\n"
                    "- String duplication, join, split, matrices, basic sorting.\n"
                    "- Allowed functions: ['write', 'malloc', 'free']."
                )
            else:
                sample_allowed = '["write", "malloc", "free", "read", "open", "close"]'
                strict_level_rule = "ADVANCED SYSTEMS LEVEL: Structs, linked lists, system calls, recursion."
        elif norm_lang == "php":
            sample_allowed = '["Standard Built-ins", "PHP 8+"]'
            strict_level_rule = (
                f"PHP PEDAGOGICAL BOUNDARY ({tier_title}):\n"
                f"- Concept Focus: {tier_focus}\n"
                f"- For Level 00-05: echo, basic variables, simple math, if/else. No classes or database!"
            )
        elif norm_lang == "laravel":
            sample_allowed = '["Laravel 10/11", "Eloquent"]'
            strict_level_rule = (
                f"LARAVEL PEDAGOGICAL BOUNDARY ({tier_title}):\n"
                f"- Concept Focus: {tier_focus}\n"
                f"- For Level 00-05: Basic Route::get and simple Blade views. No complex ORM yet!"
            )
        elif norm_lang == "react":
            sample_allowed = '["React 18+", "JSX"]'
            strict_level_rule = (
                f"REACT PEDAGOGICAL BOUNDARY ({tier_title}):\n"
                f"- Concept Focus: {tier_focus}\n"
                f"- For Level 00-05: Basic JSX and simple functional components. No hooks or state yet!"
            )
        elif norm_lang == "jquery":
            sample_allowed = '["jQuery 3+", "DOM API"]'
            strict_level_rule = (
                f"JQUERY PEDAGOGICAL BOUNDARY ({tier_title}):\n"
                f"- Concept Focus: {tier_focus}\n"
                f"- For Level 00-05: Basic selectors and text/html manipulation."
            )
        elif norm_lang == "typescript":
            sample_allowed = '["TypeScript Standard", "Node.js"]'
            strict_level_rule = (
                f"TYPESCRIPT PEDAGOGICAL BOUNDARY ({tier_title}):\n"
                f"- Concept Focus: {tier_focus}\n"
                f"- For Level 00-05: Primitive types and simple typed functions. No complex generics!"
            )
        elif norm_lang == "mysql":
            sample_allowed = '["Standard SQL", "MySQL 8+"]'
            strict_level_rule = (
                f"MYSQL PEDAGOGICAL BOUNDARY ({tier_title}):\n"
                f"- Concept Focus: {tier_focus}\n"
                f"- For Level 00-05: Basic SELECT queries with simple WHERE/LIMIT only. Keep it simple and encouraging!"
            )
        else:
            sample_allowed = '["All"]'
            strict_level_rule = f"Pedagogical boundary: Strictly calibrate the challenge complexity to {tier_title}."

        if student_level <= 15 and norm_lang != "mysql":
            strict_level_rule += (
                "\n\nFUNCTION-ONLY EXERCISES (MANDATORY FOR LEVEL 00-15 — ALL LANGUAGES EXCEPT SQL):\n"
                "- The student must write a STANDALONE FUNCTION, NOT a complete program.\n"
                "- STRICTLY FORBIDDEN at this level: command-line argument parsing (argc/argv, sys.argv, process.argv, etc.), CLI input handling, program entry-point logic.\n"
                "- The exercise MUST specify the exact function signature/prototype the student needs to implement.\n"
                "- Examples should show the function being called with inputs and its expected output/return value.\n"
                "- The student writes ONLY the function body — any test harness, main(), or runner is provided separately.\n"
                "- Example format: 'Create a function that takes X as input and returns/prints Y.'"
            )
            examples_rule = """9. EXAMPLES (FUNCTION CALLS ONLY):
   - Under "examples", provide 2-3 snippets showing ONLY the function being called and its output.
   - DO NOT USE "./a.out", "python solution.py", "$>", or any terminal/command-line wrappers.
   - Example 1: "ft_is_negative(-12)\\nN"
   - Example 2: "ft_putchar('q')\\nq\""""
            json_examples_sample = """[
    "ft_is_negative(-12)\\nN",
    "ft_putchar('q')\\nq"
  ]"""
        else:
            if norm_lang in ("c", "cpp"):
                cmd_example = "$> ./a.out"
            elif norm_lang == "python":
                cmd_example = "$> python solution.py"
            elif norm_lang == "typescript":
                cmd_example = "$> ts-node solution.ts"
            elif norm_lang in ("php", "laravel"):
                cmd_example = "$> php solution.php"
            elif norm_lang == "mysql":
                cmd_example = "$> mysql -e 'source solution.sql'"
            elif norm_lang == "react":
                cmd_example = "$> npm test"
            elif norm_lang in ("javascript", "jquery"):
                cmd_example = "$> node solution.js"
            else:
                cmd_example = "$> ./a.out"
            examples_rule = f"""9. EXAMPLES (Exam Style — STRICT RULES):
   - Under "examples", provide 2-3 realistic execution snippets showing terminal usage.
   - Every command line MUST start with "{cmd_example}".
   - The entire command line and its arguments MUST be on a SINGLE line:
     e.g., "{cmd_example} \\"hello, world!\\""
   - NEVER insert newlines inside arguments or split words across lines!
   - NEVER use special unicode characters like ¨ or zero-width spaces.
   - The output of the program must appear on the next line.
   - The last line of the example must be "$>".
   - Example 1: "{cmd_example} \\"hello, world!\\"\\nhello world\\n$>"
   - Example 2: "{cmd_example}\\n$>" """
            json_examples_sample = f"""[
    "{cmd_example} \\"first example\\"\\nexpected output here\\n$>",
    "{cmd_example}\\n$>"
  ]"""

        is_exam = mode.lower() == "exam"
        if is_exam:
            mode_instruction = (
                "OFFICIAL EXAM CHALLENGE — Strict, uncompromising evaluation under exam conditions. "
                "ZERO HINTS! The student must decipher and solve the challenge purely from the specification, constraints, and execution examples."
            )
            mode_rules = (
                "**EXAM AUTHENTICITY & ZERO-HINTS POLICY (MANDATORY):**\n"
                "- ZERO HINTS: Under \"hints\", return an EMPTY JSON array: [].\n"
                "- ZERO METHOD SPOILERS: In \"description\", \"requirements\", and \"constraints\", DO NOT suggest or mention which algorithm, loop types, pointer tricks, or data structures to use (e.g. NEVER write 'Hint: use two pointers' or 'You can solve this with a while loop'). Describe purely WHAT the program must accomplish, its expected inputs/outputs, and operational constraints.\n"
                "- The student must diagnose and solve the problem purely from looking at the problem specification and example terminal outputs.\n"
                "- Test scenarios are confidential and evaluated blindly by Moulinette. Provide comprehensive edge cases in 'test_scenarios' for Moulinette evaluation."
            )
            sample_hints_block = "[]"
        else:
            mode_instruction = (
                "TRAINING DOJO CHALLENGE — Guided pedagogical focus. Build foundational mastery and provide progressive hints."
            )
            mode_rules = (
                "**TRAINING DOJO GUIDED ASSISTANCE RULES (MANDATORY):**\n"
                "- PROGRESSIVE HINTS: Under \"hints\", provide 3 to 4 progressive educational hints (provide pure text, do NOT prefix with 'Hint 1:' as the system numbers them automatically):\n"
                "  * High-level conceptual intuition / mental model.\n"
                "  * Algorithmic direction or step-by-step strategy.\n"
                "  * Common edge cases or gotchas (e.g., null terminators, empty inputs, negative numbers).\n"
                "- PEDAGOGICAL EXPLANATION: In \"description\", clearly explain the concept and mechanics being practiced."
            )
            sample_hints_block = """[
    "Conceptual intuition and mental model (pure text, no 'Hint 1:' prefix)",
    "Algorithmic direction and step-by-step logic",
    "Edge cases to watch out for"
  ]"""

        student_section = ""
        if student_context:
            student_section = f"""
**Student Profile & Learning History (CRITICAL — adapt challenge accordingly):**
{student_context}

PEDAGOGICAL CALIBRATION INSTRUCTIONS:
- Mode Target: {mode_instruction}
- Observe the student's level ({student_level:02d}/99), attempt counts, and identified weaknesses carefully.
- If the student required MULTIPLE ATTEMPTS/RETRIES or failed/skipped, do NOT jump difficulty up. Instead, design a fresh challenge that specifically reinforces their weak spots and solidifies foundational concepts.
- If the student solves challenges quickly in 1 attempt, smoothly advance difficulty within their tier.
- In Training Mode: Guide mastery by targeting demonstrated blind spots.
- In Exam Mode: Provide a strict, unsparing evaluation of competence at this level.
"""

        if topic:
            topic_context = f"**USER EXPLICIT REQUEST / TOPIC**: {topic}"
            curriculum_section = (
                f"**CRITICAL OVERRIDE - USER CUSTOM TOPIC:**\n"
                f"The user has explicitly requested to practice '{topic}'.\n"
                f"You MUST design the challenge entirely around this exact topic/concept. This completely OVERRIDES the default 'Concept Focus', 'Archetypes', and strict pedagogical rules of their current level.\n"
                f"Adapt the *complexity* of '{topic}' to be suitable for {tier_title} if possible, but if '{topic}' inherently requires syntax/functions outside the normally allowed bounds ({tier_allowed}), you MUST allow them."
            )
        else:
            topic_context = f"Pedagogical Tier: {tier_title}"
            curriculum_section = (
                f"**Curriculum & Pedagogical Rules (MANDATORY TO RESPECT):**\n"
                f"{strict_level_rule}\n"
                f"- Concept Focus: {tier_focus}\n"
                f"- Allowed Functions / API: {tier_allowed}\n"
                f"- Archetypes: {tier_archetypes}"
            )

        return f"""You are the DevGym AI Challenge Architect.
Generate a COMPLETE coding challenge for a developer training gym.
{student_section}

**Configuration:**
- Language: {language.upper()}
- Mode: {mode.upper()} ({mode_instruction})
- Difficulty: {difficulty}
- Track: {track}
- Student Level: {student_level:02d}/99 ({tier_title})
- {topic_context}

{curriculum_section}

{mode_rules}

**CRITICAL RULES:**
1. The challenge must be SELF-CONTAINED — solvable in a single file.
2. Create ORIGINAL, creative challenges — perfectly matched to Level {student_level:02d}.
3. Include 5-8 test scenarios with edge cases.
4. The starter_code must compile/run but be INCOMPLETE — the student fills the logic.
5. expected_behavior must describe EXACTLY what the correct solution does (this is used to grade).
6. Make the slug filesystem-safe (lowercase, underscores, no spaces).
7. Time limit: Set realistic time limit for this level: {time_limit_val} minutes.
8. ALLOWED FUNCTIONS (Exam Rule):
   - Under "allowed_functions", specify ONLY the permitted standard library functions for Level {student_level:02d}: {tier_allowed}.
   - If Level <= 15 in C: allowed_functions must ONLY be ["write"]. NEVER include malloc or free!
{examples_rule}
10. CODE ESCAPE CHARACTERS IN REQUIREMENTS & DESCRIPTION:
   - If you write code escape sequences like \\n, \\t, or \\0 in requirements or description, write them as "\\\\n" or "\\\\t" so JSON does not turn them into real line breaks!
   - Each requirement in "requirements" MUST be a single clean sentence on one line.
11. REQUIRED FILES:
   - Provide realistic, specific file names for the exercise (e.g. ft_is_negative.c, calculator.py, index.html) in the "required_files" list. Do NOT use generic names like "solution.c".
{schema_instruction}

**Return ONLY valid JSON in this exact structure:**
{{
  "title": "Challenge Title Here",
  "slug": "challenge_slug_here",
  "language": "{language}",
  "track": "{track}",
  "difficulty": "{difficulty}",
  "time_limit_minutes": {time_limit_val},
  "required_files": {req_files_sample},
  "allowed_functions": {sample_allowed},
  "examples": {json_examples_sample},
  "description": "Full assignment text explaining what the student must build at Level {student_level:02d}. Include expected function signatures or program behavior.",
  "requirements": [
    "Requirement 1: ...",
    "Requirement 2: ...",
    "Requirement 3: ..."
  ],
  "constraints": [
    "Constraint: allowed functions, memory limits, etc."
  ],
  "starter_code": "// The skeleton code the student starts with\\n...",
  "expected_behavior": "Detailed description of what a correct implementation must do. Include how it handles edge cases, expected return values for specific inputs, and performance expectations. This is the grading rubric.",
{json_schema_field}
  "test_scenarios": [
    {{
      "id": 1,
      "description": "Test name",
      "input_description": "What input is given",
      "expected_behavior": "What the correct output/behavior should be",
      "edge_case": false
    }}
  ],
  "hints": {sample_hints_block}
}}

Return ONLY the JSON, nothing else. No markdown fences, no explanations."""

    def _parse_ai_response(
        self,
        raw_response: str,
        language: str,
        track: str,
        difficulty: str,
        student_level: int = 0,
        mode: str = "training"
    ) -> SubjectSchema:
        """Parse the AI's JSON response into a SubjectSchema with resilient escape and quote repair."""
        json_data = None
        cleaned = raw_response.strip()

        # Strip markdown fences
        if "```" in cleaned:
            match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', cleaned, re.DOTALL)
            if match:
                cleaned = match.group(1).strip()
            else:
                cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
                cleaned = re.sub(r"\s*```$", "", cleaned)

        # 1. Try direct parse with strict=False
        try:
            json_data = json.loads(cleaned, strict=False)
        except Exception:
            pass

        # 2. Try regex line-by-line repair for inner unescaped double quotes and escapes
        if not json_data:
            lines = cleaned.splitlines()
            repaired = []
            for line in lines:
                stripped = line.strip()
                # Case: "key": "value with "inner" quotes",
                m = re.match(r'^("[\w_]+"\s*:\s*")(.*)("(?:,\s*)?)$', stripped)
                if m:
                    key_prefix = m.group(1)
                    val = m.group(2)
                    val = re.sub(r'(?<!\\)"', "'", val)
                    suffix = m.group(3)
                    repaired.append(line[:line.index(stripped)] + key_prefix + val + suffix)
                else:
                    # Case: array elements like "value with "inner" quotes",
                    m_arr = re.match(r'^(")(.*)("(?:,\s*)?)$', stripped)
                    if m_arr and not stripped.startswith('{') and not stripped.startswith('['):
                        val = m_arr.group(2)
                        val = re.sub(r'(?<!\\)"', "'", val)
                        suffix = m_arr.group(3)
                        repaired.append(line[:line.index(stripped)] + '"' + val + suffix)
                    else:
                        repaired.append(line)

            fixed = "\n".join(repaired)
            # Fix invalid escape sequences like \0, \a
            fixed = re.sub(r'\\(?!["\\/bfnrtu]|u[0-9a-fA-F]{4})', r'\\\\', fixed)
            # Fix trailing commas
            fixed = re.sub(r',\s*([\}\]])', r'\1', fixed)

            try:
                json_data = json.loads(fixed, strict=False)
            except Exception:
                # Also try finding outermost { ... } in the repaired string
                m_obj = re.search(r'(\{.*\})', fixed, re.DOTALL)
                if m_obj:
                    try:
                        json_data = json.loads(m_obj.group(1), strict=False)
                    except Exception:
                        pass

        if not json_data or not isinstance(json_data, dict):
            raise ValueError(f"AI returned invalid/truncated JSON (Try increasing max_tokens in your LLM server). Could not parse subject from response:\n{raw_response[:300]}")

        # Build TestScenario objects
        test_scenarios = []
        for ts_raw in json_data.get("test_scenarios", []):
            test_scenarios.append(TestScenario(
                id=ts_raw.get("id", len(test_scenarios) + 1),
                description=format_inline_escape(str(ts_raw.get("description", "Test"))),
                input_description=format_inline_escape(str(ts_raw.get("input_description", ""))),
                expected_behavior=format_inline_escape(str(ts_raw.get("expected_behavior", ""))),
                edge_case=ts_raw.get("edge_case", False)
            ))

        # Build required_files
        norm_lang = workspace_manager.normalize_language(language)
        req_files = json_data.get("required_files", [])
        if not req_files or not isinstance(req_files, list):
            if norm_lang == "web":
                req_files = ["index.html", "style.css"]
            elif norm_lang == "c":
                req_files = ["solution.c"]
            elif norm_lang == "cpp":
                req_files = ["solution.cpp"]
            elif norm_lang == "python":
                req_files = ["solution.py"]
            elif norm_lang == "javascript":
                req_files = ["solution.js"]
            elif norm_lang == "typescript":
                req_files = ["solution.ts"]
            elif norm_lang in ("php", "laravel"):
                req_files = ["solution.php"]
            elif norm_lang == "react":
                req_files = ["solution.jsx"]
            elif norm_lang == "jquery":
                req_files = ["solution.js", "index.html"]
            elif norm_lang == "mysql":
                req_files = ["solution.sql"]
            else:
                req_files = [f"solution.{EXT_MAP.get(norm_lang, norm_lang)}"]

        # Extract & sanitize slug from AI response
        raw_slug = json_data.get("slug", "")
        if raw_slug and isinstance(raw_slug, str):
            # Sanitize: lowercase, replace spaces and bad chars with underscore
            slug = re.sub(r'[^a-z0-9_]', '_', raw_slug.lower().strip())
            slug = re.sub(r'_+', '_', slug).strip('_')
        if not slug:
            slug = f"challenge_{uuid.uuid4().hex[:8]}"

        # Build allowed_functions
        raw_allowed = json_data.get("allowed_functions", [])
        if isinstance(raw_allowed, str):
            allowed_funcs = [f.strip() for f in raw_allowed.split(",") if f.strip()]
        elif isinstance(raw_allowed, list):
            allowed_funcs = [str(f).strip() for f in raw_allowed if str(f).strip()]
        else:
            allowed_funcs = ["write"] if (norm_lang in ("c", "cpp") and student_level <= 15) else ["write", "malloc", "free"] if norm_lang == "c" else ["All"]

        # Strictly enforce beginner boundary: NO malloc or free under level 16 in C/C++
        if student_level <= 15 and norm_lang in ("c", "cpp"):
            allowed_funcs = [f for f in allowed_funcs if f.lower() not in ("malloc", "free", "calloc", "realloc")]
            if not allowed_funcs or allowed_funcs == ["None"]:
                allowed_funcs = ["write"]

        if not allowed_funcs:
            allowed_funcs = ["None"]

        # Calibrate time limit
        time_limit = json_data.get("time_limit_minutes", 45)
        if not isinstance(time_limit, int) or time_limit <= 0:
            time_limit = 15 if student_level <= 5 else 25 if student_level <= 15 else 45
        elif student_level <= 5 and time_limit > 25:
            time_limit = 15
        elif student_level <= 15 and time_limit > 45:
            time_limit = 25

        raw_desc = json_data.get("description", "")
        reqs = json_data.get("requirements", [])
        combined_text = (raw_desc + " " + " ".join(reqs)).lower()
        is_function_only = norm_lang != "mysql" and (
            student_level <= 15 or
            "create a function" in combined_text or
            "write a function" in combined_text or
            "exact signature" in combined_text or
            "function named" in combined_text
        )

        # Build and sanitize examples (Exam Style)
        examples = self._sanitize_examples(
            raw_examples=json_data.get("examples", []),
            test_scenarios=test_scenarios,
            language=norm_lang,
            is_function_only=is_function_only
        )

        desc = clean_escape_sequences_in_text(raw_desc)

        is_exam = mode.lower() == "exam"
        if is_exam:
            # Strictly zero hints in Exam mode
            hints = []
            if desc:
                # Strip any accidental LLM hint lines or method spoilers
                cleaned_desc_lines = []
                for line in desc.splitlines():
                    if re.match(r'^\s*(?:Hint|HINT|Tip|TIP|Suggestion|Approach):\s*', line, re.IGNORECASE):
                        continue
                    cleaned_desc_lines.append(line)
                desc = "\n".join(cleaned_desc_lines).strip()
        else:
            raw_hints = json_data.get("hints", [])
            if isinstance(raw_hints, list):
                hints = [strip_hint_prefix(format_inline_escape(str(h).strip())) for h in raw_hints if str(h).strip()]
            elif isinstance(raw_hints, str) and raw_hints.strip():
                hints = [strip_hint_prefix(format_inline_escape(raw_hints.strip()))]
            else:
                hints = []

        raw_reqs = json_data.get("requirements", [])
        clean_reqs = [format_inline_escape(str(r).strip()) for r in raw_reqs if str(r).strip()] if isinstance(raw_reqs, list) else []

        raw_cons = json_data.get("constraints", [])
        clean_cons = [format_inline_escape(str(c).strip()) for c in raw_cons if str(c).strip()] if isinstance(raw_cons, list) else []

        raw_expected = json_data.get("expected_behavior", "")
        clean_expected = clean_escape_sequences_in_text(raw_expected)

        subject = SubjectSchema(
            id=f"ai_{uuid.uuid4().hex[:8]}",
            title=json_data.get("title", "AI Generated Challenge"),
            slug=slug,
            language=json_data.get("language", language),
            track=json_data.get("track", track),
            difficulty=json_data.get("difficulty", difficulty),
            time_limit_minutes=time_limit,
            description=desc,
            required_files=req_files,
            allowed_functions=allowed_funcs,
            examples=examples,
            requirements=clean_reqs,
            constraints=clean_cons,
            starter_code=json_data.get("starter_code", ""),
            expected_behavior=clean_expected,
            schema_sql=json_data.get("schema_sql", ""),
            test_scenarios=test_scenarios,
            hints=hints,
            ai_generated=True
        )

        return subject

    def _sanitize_examples(
        self,
        raw_examples: Any,
        test_scenarios: List[TestScenario],
        language: str,
        is_function_only: bool
    ) -> List[str]:
        """
        Sanitizes AI-generated examples or synthesizes authentic Exam examples from test scenarios.
        Guarantees zero corruptions, no stray characters (like ¨), and strict shell syntax.
        """
        norm_lang = workspace_manager.normalize_language(language)
        if norm_lang in ("c", "cpp"):
            cmd_prefix = "$> ./a.out"
        elif norm_lang == "python":
            cmd_prefix = "$> python solution.py"
        elif norm_lang == "typescript":
            cmd_prefix = "$> ts-node solution.ts"
        elif norm_lang in ("php", "laravel"):
            cmd_prefix = "$> php solution.php"
        elif norm_lang == "mysql":
            cmd_prefix = "$> mysql -e 'source solution.sql'"
        elif norm_lang == "react":
            cmd_prefix = "$> npm test"
        elif norm_lang in ("javascript", "jquery"):
            cmd_prefix = "$> node solution.js"
        else:
            cmd_prefix = "$> ./a.out"

        sanitized: List[str] = []

        if isinstance(raw_examples, str):
            raw_examples = [raw_examples]

        if isinstance(raw_examples, list):
            for raw in raw_examples:
                if not isinstance(raw, str):
                    continue

                # Strip zero-width spaces, diaeresis, and non-printable control characters
                clean = re.sub(r'[\u200b\ufeff\xa0\u200e\u200f¨]', '', raw)
                clean = clean.replace('\r\n', '\n').replace('\r', '\n')
                lines = [line.strip() for line in clean.split('\n') if line.strip()]

                # Check if example is fragmented
                is_fragmented = False
                for line in lines:
                    if not is_function_only and line not in ('>', '$>', '$') and len(line) <= 2 and not line.isdigit():
                        is_fragmented = True
                        break

                if is_fragmented or len(lines) < 2:
                    continue

                if is_function_only:
                    # Format as: func(args) // output
                    if len(lines) >= 2:
                        call = lines[0].replace("$>", "").strip()
                        out = " ".join(l.replace("$>", "").strip() for l in lines[1:])
                        clean_str = f"{call} // {out}"
                    else:
                        clean_str = lines[0].replace("$>", "").strip()
                    
                    if clean_str and clean_str not in sanitized:
                        sanitized.append(clean_str)
                else:
                    # Standardize terminal syntax
                    reconstructed = []
                    for i, line in enumerate(lines):
                        if i == 0:
                            if line.startswith("$>"):
                                reconstructed.append(line)
                            elif line.startswith(">"):
                                reconstructed.append(f"$> {line.lstrip('>').strip()}")
                            elif line.startswith("./a.out") or "solution." in line:
                                reconstructed.append(f"$> {line}")
                            else:
                                reconstructed.append(f"{cmd_prefix} {line}")
                        elif i == len(lines) - 1 and line in (">", "$>", "$"):
                            reconstructed.append("$>")
                        else:
                            reconstructed.append(line)

                    if not reconstructed[-1].endswith("$>"):
                        reconstructed.append("$>")

                    clean_str = "\n".join(reconstructed)
                    if clean_str not in sanitized:
                        sanitized.append(clean_str)

        # Synthesis fallback if examples are missing/corrupted
        if len(sanitized) < 2 and test_scenarios:
            for ts in test_scenarios:
                inp = ts.input_description or ""
                m_inp = re.search(r'[\'"]([^\'"]*)[\'"]', inp)
                input_val = m_inp.group(1) if m_inp else inp.strip()

                out = ts.expected_behavior or ""
                m_out = re.search(r'(?:Returns|returns|output|Output|prints|Prints)\s*[\'"]([^\'"]*)[\'"]', out)
                if m_out:
                    output_val = m_out.group(1)
                else:
                    m_out2 = re.search(r'[\'"]([^\'"]*)[\'"]', out)
                    output_val = m_out2.group(1) if m_out2 else out.strip()

                if any(kw in output_val.lower() for kw in ("safely", "crashes", "null pointer", "undefined")):
                    continue
                if output_val.lower() == "null" or output_val in ("''", '""'):
                    output_val = ""

                if is_function_only:
                    arg_str = input_val if input_val and input_val != "NULL" else ""
                    ex_block = f'Function_Call({arg_str}) // {output_val}' if output_val else f'Function_Call({arg_str})'
                else:
                    if input_val and input_val != "NULL" and input_val != "''":
                        arg_str = f'"{input_val}"'
                        ex_block = f'{cmd_prefix} {arg_str}\n{output_val}\n$>' if output_val else f'{cmd_prefix} {arg_str}\n$>'
                    else:
                        ex_block = f'{cmd_prefix}\n$>'

                clean_lines = [l for l in ex_block.split("\n") if l.strip()]
                clean_ex = "\n".join(clean_lines)
                if clean_ex not in sanitized:
                    sanitized.append(clean_ex)

                if len(sanitized) >= 3:
                    break

        # Final default fallback if empty
        if not sanitized:
            sanitized = ["Function_Call(args) // output"] if is_function_only else [f"{cmd_prefix}\n$>"]

        return sanitized


subject_generator = SubjectGenerator()
