# Password Studio

A desktop password generator with configurable character sets and a strength estimate.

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
├── design/
│   ├── build_icons.py
│   └── indigo/
│       ├── build_theme.py
│       ├── check_tokens.py
│       ├── indigo.tokens.json
│       └── theme_template.qss
├── scratch/
│   └── README.md
├── src/
│   └── password_studio/
│       ├── __init__.py
│       ├── __main__.py
│       ├── app.py
│       ├── app_icon/  (SVG, PNG and ICO)
│       ├── assets/
│       │   ├── dark.qss
│       │   ├── icons/
│       │   │   ├── dark/   (SVG icons)
│       │   │   └── light/  (SVG icons)
│       │   └── light.qss
│       ├── clipboard.py
│       ├── generator.py
│       ├── main_window.py
│       ├── recent.py
│       └── theme.py
├── tests/
│   ├── test_app_icon.py
│   ├── test_copy_session.py
│   ├── test_generator.py
│   ├── test_main_window.py
│   └── test_theme.py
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

## Run Password Studio

After the editable install, run either command:

```powershell
password-studio
python -m password_studio
```

Both launch the PySide6 window, which follows the system theme. It starts with
a hidden 16-character password and the Options and Recent sections closed.
You can change the length and character options, reveal the current password,
or use Copy to put it on the clipboard.

## Clipboard and Recent

- Copy is explicit. Each successful copy starts a fresh 30-second timer.
  At expiration or normal exit, the application clears the current clipboard
  item only if it still owns it and the item's private copy marker matches.
  A later copy from another app is left alone, even if it has the same text.
- On Windows, Password Studio marks copies for exclusion from Windows Clipboard
  History and cloud sync. Third-party clipboard managers and remote clipboard
  tools can still retain copies. The ownership check and clear are separate
  operations. Sleep can delay the timer, and a forced exit can prevent cleanup.
- Recent holds up to five different, successfully copied passwords for this
  session. Copying one again leaves its position and time unchanged. Only one
  password is revealed at a time. Clear removes the list and masks the current
  password while its clipboard timer continues. The list clears on normal
  exit or after five minutes without input in the app. The app does not write
  the list to disk, and removing entries does not overwrite process memory.

## Indigo Themes

Regenerate the bundled Light and Dark assets after changing Indigo tokens,
the QSS template, or the icon definitions:

```powershell
.\.venv\Scripts\python.exe -B design/indigo/build_theme.py
```

The build checks contrast before writing the two stylesheets and themed SVGs
to `src/password_studio/assets`. Use `--out` to generate to a separate
directory for comparison.

## Application Icon

The Keyhole Shield assets in `src/password_studio/app_icon/` include the SVG
master, dedicated 16 and 24 px SVGs, seven PNG exports and a multi-size Windows
ICO. The application loads the packaged ICO at startup.

From the repo root, regenerate the exports or verify them without writing:

```powershell
.\.venv\Scripts\python.exe -B design/build_icons.py
.\.venv\Scripts\python.exe -B design/build_icons.py --check
```

Use `--out DIR` to generate or check exports in another directory.
`tests/test_app_icon.py` checks the packaged frames, startup icon setup and
read-only verification.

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
