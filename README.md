# DevGym AI

<div align="center">

![Version](https://img.shields.io/badge/version-1.5.5-6c63ff?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10+-3776ab?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-CLI-06d6a0?style=for-the-badge)
![Platform](https://img.shields.io/badge/Platform-Windows-0078d4?style=for-the-badge&logo=windows)
![License](https://img.shields.io/badge/License-MIT-a78bfa?style=for-the-badge)

**AI-powered terminal coding dojo and timed exam simulator across multiple programming languages.**

</div>

---

## Overview

DevGym AI is an adaptive terminal training environment for practicing C, C++, Python, JavaScript/TypeScript, Go, Rust, and Web development. It generates exercises, grades solutions with automated checks and AI feedback, tracks weak points in SQLite, and runs timed exam sessions.

---

## Features

- **Adaptive Training Loop:** Infinite level-based progression (0–99) with XP tracking and targeted drills.
- **Timed Exam Simulator:** Strict exam sessions with hidden test suites and pass/fail validation.
- **Multi-Provider AI Support:** Supports Local AI (LM Studio, Ollama, or bundled `AI-API.exe` sidecar), OpenAI/Groq/Compatible APIs, and Google Gemini API via `ai_config.json`.
- **Automatic First-Run Setup:** Prompts for an API provider when no local AI service is detected, or launches `AI-API.exe` silently if placed alongside `DevGym-AI.exe`.
- **SQLite Progress Tracking:** Stores student profiles, weak points, and session history in `data/trainer.db`.

---

## Requirements

- Python 3.10+
- `fastapi`, `uvicorn`, `pydantic`, `httpx`, `python-multipart`, `aiofiles`

---

## Installation & Usage

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the terminal dojo:
   ```bash
   python main.py
   ```
3. Or build the standalone executable with auto-version bump:
   ```bash
   build.bat
   ```

---

## License

This project is open source and available under the [MIT License](LICENSE).
