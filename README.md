# Password Studio

[![tests](https://github.com/mohamednabel91/password-studio/actions/workflows/tests.yml/badge.svg)](https://github.com/mohamednabel91/password-studio/actions/workflows/tests.yml)

## Desktop Password Generator | v1.2.2

I built Password Studio to generate passwords locally and control which
characters they contain. It shows a strength estimate as I change the options.

![Password Studio in Light mode](docs/screenshots/password-studio-light.png)

![Password Studio in Dark mode](docs/screenshots/password-studio-dark.png)

## Features

- Generate passwords from 8 to 64 characters with configurable character sets.
- Switch to Passphrase mode for 4 to 10 random words that are easier to type.
- Hide or reveal the current password and see an estimated strength in bits.
- Copy on demand and keep up to five distinct copied values in session memory.
- Follow the system's Light or Dark theme.
- Open a compact About window with the version, features and developer card.

See the About window in [Light mode](docs/screenshots/password-studio-about-light.png)
and [Dark mode](docs/screenshots/password-studio-about-dark.png).

## About Wording Update (v1.2.2)

The **About** window now describes the clipboard cleanup more precisely.
The clipboard clears 30 seconds after copying if Password Studio still owns
the copied content. Recent is kept in memory, cleared after five minutes of
inactivity or normal exit, and never saved to disk. The strength figure is
described as an estimate in bits.

The README includes Light and Dark screenshots of the About window and
updated Windows download and build instructions.

## About Brand Update (v1.2.1)

The developer card in the About window now shows the new mn logo from brand
kit v1.2. The files are exact copies of the kit's `mn-mark.svg` (Light) and
`mn-mark-inverse.svg` (Dark), shown at 40 x 40 px, and they still switch with
the theme. A LinkedIn link sits between GitHub and the website. Nothing else
in the app changed.

## Passphrase Mode (v1.2.0)

The **Password | Passphrase** switch at the top of the window changes what the
generator makes. A passphrase is a row of random words, such as
`river-candle-orbit-quiet-57`, which is easier to type and remember than a
random string. The words come from the bundled EFF large wordlist, so it
works offline.

Choose 4 to 10 words with the **Words** slider (default 5). In **Options**,
pick the **Separator** (`-`, `.`, `_` or Space), turn on **Capitalize words**,
or **Add a number** from 0 to 99 at the end. Each mode keeps its own settings
while the app is open, and Copy, Recent and clipboard cleanup work the same.

Each word is picked at random from 7,776 words, so it adds log2(7776), about
12.9 bits. Five words give about 65 bits, and the number adds log2(100),
about 6.6 bits. Capitalize and the separator add nothing, because they are
fixed choices rather than random ones.

## About Window (v1.1.0)

**About**, at the top right of the window, opens a compact About window. It
shows the version, the key features, the latest updates, and a developer card
with the author's MN logo and links to GitHub and the website. The logo
follows the Light or Dark theme together with the rest of the window.

## Password Studio (v1.0.0)

Choose a length and character options, then use **Generate** to get a fresh
password. **Copy** puts the current value on the clipboard and starts a
30-second cleanup timer. Recent values stay in memory during the session.
See [Clipboard and Recent](#clipboard-and-recent) for cleanup limits.

## Version History

### v1.2.2

- Clarified the clipboard and Recent cleanup and strength estimate in About.
- Added Light and Dark About screenshots and updated the About tests.
- Updated the Windows download, build and code quality instructions.

### v1.2.1

- Replaced the developer logo in the About window with the mn mark from brand
  kit v1.2, Light and Dark.
- Added a LinkedIn link to the About window: GitHub, LinkedIn, Website.
- Updated the About tests for the new logo, its size and the three links.

### v1.2.0

- Added Passphrase mode with a **Password | Passphrase** switch: 4 to 10
  words from the EFF large wordlist, a choice of separator, capitalized words
  and an optional number.
- The strength estimate covers passphrases too, 5 words is about 65 bits.
- Added passphrase, word list and mode switch tests.

### v1.1.0

- Added an About window, opened from **About** at the top right.
- Added the developer logo to the About window. It follows the Light and Dark
  themes.
- Added About and logo tests.

### v1.0.0 (release preparation)

- Prepared Windows x64 standalone release instructions for the desktop
  generator with Light and Dark themes, clipboard cleanup, and session-only Recent.
- Added the MIT license and separate third-party notices for the release.

### v0.1.0 (local validation)

- Validated the Windows x64 standalone build and its bundled runtime, Qt
  resources, and Keyhole Shield icon.

## Download and Run on Windows

Check the project's [GitHub Releases](https://github.com/mohamednabel91/password-studio/releases)
page for Windows downloads.

1. If a Windows x64 standalone ZIP is available, download it.
2. Extract the complete ZIP. Keep the EXE alongside the bundled DLLs and
   resource folders.
3. Open `PasswordStudio.dist\PasswordStudio.exe`. The standalone build
   includes the Python runtime.

You can also use PowerShell to extract the downloaded ZIP.

```powershell
Expand-Archive -LiteralPath (Read-Host 'Path to the downloaded ZIP') -DestinationPath .\PasswordStudio
& .\PasswordStudio\PasswordStudio.dist\PasswordStudio.exe
```

The Windows build script produces an unsigned EXE. Microsoft Defender SmartScreen may warn
about an unrecognized download. Verify the source and respect any warning or
organization policy. [How SmartScreen evaluates downloads](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation)

### Microsoft Visual C++ runtime terms

The bundled Microsoft Distributable Code remains the property of Microsoft
Corporation and is outside the Password Studio MIT license. It is supplied
only with this application. You may not modify or reverse engineer those
files except as permitted by the applicable Microsoft license terms or law.
By using or redistributing this application, you accept those terms for the
Microsoft files. These terms apply only to the Microsoft Distributable Code.
The application and the LGPL libraries retain their separate license rights.

See the Microsoft terms and the Windows CPython notice in the ZIP's
`licenses` folder. [Microsoft Visual C++ redistribution](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)

## Tech Stack

| Technology | Purpose |
| --- | --- |
| Python 3.12+ | Password generation and application logic |
| PySide6 and Qt 6 | Desktop interface, themes, and clipboard integration |
| Nuitka and MSVC | Standalone Windows x64 packaging |
| pytest and Ruff | Tests, linting, and formatting |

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
├── docs/screenshots/  (main and About windows, Light and Dark)
├── scripts/
│   └── build_windows.ps1
├── scratch/
│   └── README.md
├── src/
│   └── password_studio/
│       ├── __init__.py
│       ├── __main__.py
│       ├── about.py
│       ├── app.py
│       ├── app_icon/  (SVG, PNG and ICO)
│       ├── assets/
│       │   ├── dark.qss
│       │   ├── icons/
│       │   │   ├── dark/   (SVG icons)
│       │   │   └── light/  (SVG icons)
│       │   ├── light.qss
│       │   └── wordlist/  (EFF large wordlist)
│       ├── brand/  (developer logo, Light and Dark SVG)
│       ├── clipboard.py
│       ├── generator.py
│       ├── main_window.py
│       ├── recent.py
│       └── theme.py
├── tests/
│   ├── test_about.py
│   ├── test_app_icon.py
│   ├── test_copy_session.py
│   ├── test_generator.py
│   ├── test_main_window.py
│   └── test_theme.py
├── .env.example
├── .gitignore
├── LICENSE
├── THIRD-PARTY-NOTICES.txt
├── pyproject.toml
├── setup_env.ps1
├── requirements.txt
├── requirements-build.txt
├── requirements-dev.txt
└── README.md
```

## Getting Started from Source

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

## Run from Source

After the editable install, run either command:

```powershell
password-studio
python -m password_studio
```

Both launch the PySide6 window, which follows the system theme. It starts with
a hidden 16-character password and the Options and Recent sections closed.
You can change the length and character options, reveal the current password,
or use Copy to put it on the clipboard.

## Building from source

The Windows x64 release build uses PowerShell 7.2 or newer, CPython 3.15.2
x64, Visual Studio 2026 Build Tools with the Desktop development with C++
workload, and the Windows SDK. Use the application source from the same
release as the binary ZIP. [Nuitka's build requirements](https://nuitka.net/user-documentation/user-manual.html#requirements)

From the repository root, with the matching CPython on your PATH:

```powershell
$work = Join-Path $env:TEMP 'password-studio-1.2.2'
python -m venv (Join-Path $work 'venv')
$python = Join-Path $work 'venv\Scripts\python.exe'
& $python -m pip install --require-hashes -r .\requirements-build.txt
& $python -m pip install --no-deps .
& $python -m pip check
```

Prepare a folder of license texts (see below), then pass its path to
[the Windows build script](scripts/build_windows.ps1). Use a new output
directory for each run.

```powershell
Copy-Item -LiteralPath .\CPython-incorporated-software.txt -Destination (Join-Path $work 'license-inputs\CPython-incorporated-software.txt')
.\scripts\build_windows.ps1 -Python $python -OutputDir (Join-Path $work 'output') -LicenseDir (Join-Path $work 'license-inputs')
```

The script uses the supplied environment as-is. It produces
`PasswordStudio.dist`, `PasswordStudio-windows-x64.zip` and
`compilation-report.xml`. The ZIP contains the entire standalone folder
with the project license, notices and supplied texts.

### Rebuild with modified PySide6 or shiboken6

1. Use the matching Qt and Qt for Python source assets named in
   [Third-Party Notices](THIRD-PARTY-NOTICES.txt). The Qt for Python archive
   contains the binding and Shiboken sources. Apply your changes and use the
   [Qt for Python Windows build guide](https://doc.qt.io/qtforpython-6/building_from_source/windows.html)
   to build against matching Qt 6.12.1 x64 MSVC release libraries. Add the
   [`--standalone` build option](https://doc.qt.io/qtforpython-6/building_from_source/index.html#building-from-source)
   to the upstream `python setup.py build` command so it copies the Qt
   libraries into the package. Then use the guide's `create_wheels.py` step
   to produce the local PySide6 Essentials and shiboken6 wheels. Keep the
   6.12.1 runtime version for both, use an ABI compatible with CPython
   3.15.2 x64, and keep the required Qt libraries
   and plugins in the wheel layout expected by PySide6.
2. In a **fresh** build environment, install Nuitka and those two exact
   local wheels. Use their full paths when prompted. The wheel install
   uses no index and leaves dependencies alone.

   ```powershell
   $work = Join-Path $env:TEMP 'password-studio-1.2.2-modified'
   python -m venv (Join-Path $work 'venv')
   $python = Join-Path $work 'venv\Scripts\python.exe'
   $essentialsWheel = Read-Host 'Path to the modified PySide6 Essentials wheel'
   $shibokenWheel = Read-Host 'Path to the matching local shiboken6 wheel'
   & $python -m pip install Nuitka==4.4.2
   & $python -m pip install --no-index --no-deps $essentialsWheel $shibokenWheel
   & $python -m pip install --no-deps .
   & $python -m pip check
   & $python -c "import PySide6, shiboken6; print(PySide6.__file__, shiboken6.__file__)"
   ```

3. Run the same build command with this environment and its own output
   directory and license inputs. The script uses your local bindings.
   Skip the stock `requirements-build.txt` install in this environment.

### License texts for the standalone ZIP

Put these plain-text files in `license-inputs` (the directory passed to
`-LicenseDir`). Keep each upstream notice and copyright statement intact.
The script copies all top-level `.txt` files into `PasswordStudio.dist/licenses`.

| Input file | Contents |
| --- | --- |
| `LGPL-3.0.txt` and `GPL-3.0.txt` | Complete GNU license texts from the corresponding Qt or Qt for Python source. |
| `Qt-third-party.txt` | Qt copyright notices and complete license and attribution texts for third-party code in the included Qt libraries and plugins. Use the [Qt notices](https://doc.qt.io/qt-6/licenses-used-in-qt.html) and the [Qt software bill of materials](https://doc.qt.io/qt-6.12/sbom.html) for the shipped configuration. |
| `PySide6-shiboken6-notices.txt` | Copyright and third-party notices from the corresponding binding and Shiboken sources. |
| `CPython.txt` | The complete `LICENSE.txt` from the selected Windows CPython distribution, including the Microsoft, bzip2, Zstandard and libffi sections. |
| `CPython-incorporated-software.txt` | Copy this [checked-in file](CPython-incorporated-software.txt) into `-LicenseDir`. It contains the complete libmpdec, mimalloc and Mersenne Twister notices. |
| `CPython-3.15.2-license-and-acknowledgements.txt` | The full Python 3.15.2 license and acknowledgements text published on python.org (History and License), including the sections on incorporated software. |
| `CPython-HACL.txt` | The HACL* copyright and license notice from the CPython source that the Windows build is compiled from. |
| `CPython-XZ-Utils.txt` | The XZ Utils liblzma notice from the CPython source that the Windows build is compiled from. |
| `zlib-ng.txt` | zlib-ng license and copyright text from the source matching the Windows CPython runtime. |
| `OpenSSL-LICENSE.txt` and `OpenSSL-NOTICE.txt` | The full [OpenSSL license](https://www.openssl-library.org/source/license/) and applicable copyright and attribution notices from the version bundled with CPython. |
| `Microsoft-VC-Redist.txt` | Applicable Microsoft terms for the actual [Visual C++ redistributable files](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files). |
| `Nuitka-LICENSE.txt` and `Nuitka-LICENSE-RUNTIME.txt` | The license and runtime exception from the installed Nuitka distribution. |
| `Nuitka-NOTICE.txt` | The notice published with the installed Nuitka distribution. |
| `Nuitka-python_hacl.txt` | The HACL* notice shipped with Nuitka. |
| `Nuitka-zstd.txt` | The Zstandard notice shipped with Nuitka. |

When distributing a build, match the license texts and corresponding source
to the actual artifact. Include any additional required notices and preserve
the configuration, patches and scripts needed to rebuild the shipped libraries.

## Clipboard and Recent

- Copy is explicit. Each successful copy starts a fresh 30-second timer.
  At expiration or normal exit, the application clears the current clipboard
  item only if it still owns it and the item's private copy marker matches.
  A later copy from another app is left alone, even if it has the same text.
- On Windows, Password Studio marks copies for exclusion from Windows Clipboard
  History and cloud sync. Third-party clipboard managers and remote clipboard
  tools can still retain copies. The ownership check and clear are separate
  operations. Sleep can delay the timer, and a forced exit can prevent cleanup.
- A crash or forced close cannot clear the clipboard, so a copied password can
  stay there until another copy replaces it or you clear it yourself. Only a
  normal exit and the 30-second timer clear it.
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

For passphrases:

```python
from password_studio.generator import generate_passphrase, passphrase_bits

generate_passphrase(words=5, separator="-", capitalize=False, add_number=False)
passphrase_bits(5, add_number=False)  # about 64.6
```

`words` is an integer from 4 to 10. `separator` is one of `"-"`, `"."`, `"_"`
or `" "`. `capitalize=True` upper-cases the first letter of every word, and
`add_number=True` appends the separator and a number from 0 to 99. Other
values raise `TypeError` or `ValueError`. `passphrase_bits` returns
`words * log2(7776)`, plus `log2(100)` with the number.

## Code Quality

```powershell
ruff check .
ruff format --check .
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
| --- | --- | --- |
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

## License

Password Studio is MIT-licensed. See [LICENSE](LICENSE). Qt, PySide6 and
shiboken6 use the GNU LGPL v3 in the Windows standalone build. See
[Third-Party Notices](THIRD-PARTY-NOTICES.txt) for component terms,
corresponding source information, and Qt DLL replacement instructions.
The MN logo is the author's personal mark and is not covered by the MIT licence.
The passphrase word list is the EFF large wordlist by the Electronic Frontier
Foundation, used under CC BY 3.0 US with the dice numbers removed
([source](https://www.eff.org/files/2016/07/18/eff_large_wordlist.txt)).

---

## 👨‍💻 Author

**Mohamed Nabel**  
*Procurement & Operations Professional | Python Automation*

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=flat&logo=linkedin)](https://www.linkedin.com/in/mohamed-nabel-abdeldayem-b80174a5)
[![GitHub](https://img.shields.io/badge/GitHub-mohamednabel91-181717?style=flat&logo=github)](https://github.com/mohamednabel91)
