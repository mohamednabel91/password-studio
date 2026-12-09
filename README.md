# Password Studio

A password generator with configurable character sets and a strength estimate.

## Features

- Isolated virtual environment
- VS Code configuration
- Ruff linting and formatting
- Pytest unit testing
- Code coverage reporting
- Debugging configurations
- Git and environment variable management

## Project Structure

```text
password-studio/
├── .vscode/
│   ├── settings.json
│   ├── launch.json
│   ├── tasks.json
│   └── extensions.json
├── scratch/
│   └── README.md
├── src/
│   └── password_studio/
│       ├── __init__.py
│       └── generator.py
├── tests/
│   └── test_generator.py
├── .env.example
├── .gitignore
├── pyproject.toml
├── setup_env.ps1
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Getting Started

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or do all of the above in one step (creates `.venv`, installs requirements
and installs the project in editable mode so imports always work):

```powershell
.\setup_env.ps1
```

Install dependencies:

```powershell
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

## Generator API

Import the generator into Python code:

```python
from password_studio.generator import generate_password, strength_bits
```

Both functions accept a length from 8 to 64 and the same options. Symbols are
enabled by default and use the six characters `-_.+:=`. Set
`avoid_ambiguous=True` to exclude `0O1lI|`. The strength estimate uses the most
likely possible password for the selected length and options.

## Code Quality

```powershell
ruff check .
ruff format .
```

## Testing

```powershell
python -m pytest -v
```

## Code Coverage

```powershell
python -m pytest --cov=password_studio --cov-report=term-missing
```

## VS Code Tasks

Run from **Terminal > Run Task...** (or `Ctrl+Shift+P` > *Tasks: Run Task*).
All tasks use `.venv\Scripts\python.exe` directly, so the environment does not
need to be activated first.

| Task | Shortcut | What it does |
|---|---|---|
| Full Check (format > lint > tests) | `Ctrl+Shift+B` | Ruff format, Ruff lint, then pytest with coverage; stops at the first failure |
| 3. Pytest: all + coverage | Default test task | All tests with missing-lines coverage |
| Pytest: current file | - | Tests in the file open in the editor |
| Pytest: last failed | - | Re-runs only the tests that failed last time |
| Ruff: lint + auto-fix | - | Applies Ruff's safe automatic fixes |
| Coverage: open HTML report | - | Builds `htmlcov/` and opens it in the browser |
| Setup: install dev requirements | - | Installs `requirements-dev.txt` into `.venv` |

`extensions.json` makes VS Code suggest the recommended extensions when the
project is opened on a new machine.

## Scratch Folder

Use `scratch/` for quick experiments and throwaway files. Git ignores
everything in it except its README, so nothing there can be committed or
pushed by mistake. Ruff and pytest skip it too.

## Debugging

Available VS Code debug configurations:

- Python: Current File
- Python: Debug Tests

---

## 👨‍💻 Author

**Mohamed Nabel**  
*Procurement & Operations Professional | Python Automation*

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=flat&logo=linkedin)](https://www.linkedin.com/in/mohamed-abdeldayem-b80174a5)
[![GitHub](https://img.shields.io/badge/GitHub-mohamednabel91-181717?style=flat&logo=github)](https://github.com/mohamednabel91)
