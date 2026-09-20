# DevGym AI 🥋🏋️‍♂️

> **The Elite Developer Training Dojo & Engineering Gymnasium across all languages.**
> *No dogmatic restrictions, no artificial rules—pure production-grade engineering mastery.*

**DevGym AI** is your personal training arena built to transform you into the strongest, highest-caliber software engineer across **C, C++, Python, JavaScript/TypeScript, Go, Rust, Systems, and Web**.

It seamlessly connects with your local **[AI-API (Gemini Bridge)](../AI-API)** on `http://127.0.0.1:5050`.

---

## 🏛️ The 4 Core Training Pillars

### 1. 🛡️ AI Engineering Code Reviewer
- **Clean Architecture & Readability**: Enforces high-cohesion, modularity, Single Responsibility, and self-documenting naming (modern idiomatic loops like `for` are 100% welcomed).
- **Defensive Pointer & Memory Protection**: Eliminates Segmentation Faults, unhandled `malloc` returns, and dangling pointers.
- **Heap Lifecycle & Zero Leaks**: Detects allocated buffers that are never freed.
- **Big-O Algorithmic Complexity**: Identifies $O(n^2)$ and $O(n^3)$ bottlenecks and guides you to $O(n)$ or $O(\log n)$ optimal algorithms.
- **Caliber Scorecard (0-100)**: Immediate benchmark rating with line-by-line actionable refactoring guidance.

### 2. ⏱️ Coding Arena & Exam Dojo
- **High-Pressure Challenge Mode**: Timed sessions (1 to 3 hours) testing core systems, data structures, and algorithms.
- **Real-World Specifications**: Focuses on algorithmic problem solving without dogmatic constraints.
- **Automated Test Harness**: Secret test suites covering corner cases, edge cases, boundaries, and high-load inputs with live terminal logs.

### 3. 👥 Socratic Senior Mentor (Staff Architect)
- **Zero Spoon-Feeding**: Never provides lazy copy-paste code. Teaches you how to architect solutions independently.
- **Architectural Defense**: When you ask for code, the mentor pushes you:
  > *"A master engineer doesn't copy solutions—they architect them. Explain your mental model first: What is your data structure? What is your strategy for memory rollback if an allocation fails? Walk me through your Big-O complexity."*
- **Code Walkthrough**: Attach any code snippet to defend your algorithms and memory models under senior peer scrutiny.

### 4. 🧠 Mastery Radar & Smart Workout System
- **Engineering Blind Spot Telemetry**: Logs recurring vulnerabilities and mistakes (e.g. *Missing NULL guards*, *Off-by-one errors*, *Heap memory leaks*) into a local SQLite database (`backend/data/trainer.db`).
- **Caliber Rating**: Tracks your development trajectory toward Principal Engineer level.
- **Targeted Engineering Drills**: Synthesizes custom micro-challenges specifically tailored to eliminate your personal weak points.

---

## ⚡ Quick Launch

### 1. Launch Compiled App
Double click:
```cmd
dist\DevGym-AI.exe
```

### 2. Or via Terminal:
```bash
python main.py
```

### 3. Workflow:
1. Select your target programming language (C, Python, JavaScript, Web, C++).
2. Choose `[1] Generate New Exercise with AI` — AI creates `workspace/<lang>/Exam/<exercise_slug>/subject.txt`.
3. Open `subject.txt` in your editor (VS Code, Vim, etc.) to read the specifications and test scenarios.
4. Create the required file(s) and write your code.
5. In the terminal, choose `[3] Submit Solution for AI Grading` to evaluate your solution with rich colored feedback!

