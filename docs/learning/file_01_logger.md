# File 1 of ~90: `src/etl/utils/logger.py`

Starting here - not the flashiest file, but the most foundational one. It
has zero business logic, so it's a good place to get into the habit of
actually understanding every line before moving to anything more complex.
Every other Python file in this project imports from this one.

The code I'm walking through:

```python
"""
logger.py
Shared logging utility for the Salary Intelligence Platform.

Why it exists (interview talking point):
Enterprise ETL pipelines must be observable. A pipeline that fails silently in
production is a liability. This module gives every ETL script a consistent,
timestamped, file + console logger so failures, row counts, and data quality
issues are always traceable after the fact.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime

LOG_DIR = Path(__file__).resolve().parents[3] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger that writes to both a per-run log file
    and stdout. Safe to call multiple times (won't duplicate handlers).
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    run_stamp = datetime.now().strftime("%Y%m%d")
    file_handler = logging.FileHandler(LOG_DIR / f"pipeline_{run_stamp}.log")
    file_handler.setFormatter(fmt)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
```

---

## STEP 1 - What is this file?

**What is it?** A shared logging utility. It exports exactly one function, `get_logger(name)`, that every other script in the pipeline calls to get a properly configured Python `Logger` object.

**Why does it exist?** Without it, every script would need to repeat the same ~15 lines of logging setup (formatter, file handler, console handler) at the top. That's copy-paste duplication - a code smell. Centralizing it here means: change the log format once, it changes everywhere.

**Where is it called / who calls it?** Every ETL script imports it:
```python
from src.etl.utils.logger import get_logger
log = get_logger("ingest_raw")
```
This happens in `01_ingest_raw.py`, `02_clean_and_reconcile.py`, `03_build_dimensions.py`, `04_load_warehouse_postgres.py`, `05_feature_engineering.py`, and the ML training scripts. Nine call sites total across the project, each passing a different `name` string.

**What happens if this file is deleted?** Every one of those nine files fails immediately at import time with `ModuleNotFoundError: No module named 'src.etl.utils.logger'`. Nothing in the pipeline can run - not because logging is "critical business logic," but because Python raises an error the instant it can't resolve an `import` statement, before your script's first real line even executes.

**Its purpose in the whole architecture:** It's cross-cutting infrastructure - the same category as error handling or config loading. It doesn't touch data, doesn't touch models, doesn't touch SQL. It just makes everything else observable.

**Architecture diagram:**
```
                    ┌─────────────────┐
                    │   logger.py     │
                    │  get_logger()   │
                    └────────┬────────┘
                             │ imported by
        ┌──────────┬─────────┼─────────┬──────────┐
        ▼          ▼         ▼         ▼          ▼
   01_ingest   02_clean   03_build   04_load   05_feature
   _raw.py     _and_      _dimen-    _ware-    _engineer-
               reconcile  sions.py   house.py  ing.py
               .py
```

---

## STEP 2 - Every import, explained

```python
import logging
import sys
from pathlib import Path
from datetime import datetime
```

**`import logging`**
- **What is it?** Python's built-in standard-library module for producing log messages (not `print()` statements). It's part of core Python - no `pip install` needed.
- **Why used here?** It's the industry-standard way to do logging in Python. `print()` statements can't be turned off/on by severity, can't be routed to multiple destinations (file + console) at once, and don't automatically timestamp themselves.
- **Alternatives:** `loguru` (a popular third-party library, much simpler API, colorized output out of the box), `structlog` (structured/JSON logging, common in cloud-native systems that feed logs into something like Datadog or ELK).
- **Advantages of stdlib `logging`:** Zero dependencies - works on any Python install, no `pip install` needed, which matters for a portfolio project since anyone can run it without extra setup friction. It's also what virtually every company's codebase already uses, so knowing it cold is a transferable skill.
- **Disadvantages:** Its API is verbose and has some confusing gotchas (which I'll hit below with the handler-duplication bug). `loguru` fixes most of these but adds a dependency.
- **Interview question this invites:** *"Why did you choose the standard library `logging` module over `print()` statements or a third-party library like `loguru`?"* Good answer: zero dependencies, industry-standard, and this project's `requirements.txt` is already large enough without adding a logging library for something the stdlib does adequately.

**`import sys`**
- **What is it?** Standard-library module giving access to interpreter-level things - command-line arguments, the module search path, and (what I use it for) the standard input/output/error streams.
- **Why used here?** I need `sys.stdout` specifically to tell the logging module "send console output to standard-out," as opposed to `sys.stderr` (standard error). I'll dig into why that specific choice matters when I hit the line that uses it.
- **Alternative:** You could omit `sys` and let `logging.StreamHandler()` default (its default target actually **is** `sys.stderr`, not `stdout`) - but that's a meaningfully different behavior I'm deliberately overriding, discussed below.

**`from pathlib import Path`**
- **What is it?** The modern, object-oriented way to work with filesystem paths in Python (introduced in Python 3.4, now the standard-library way to do this - it's not third-party).
- **Why used here?** I need to compute "the `logs/` folder, relative to this file's location, no matter what directory the script is run from."
- **Alternative (the old way):** `os.path.join()`, `os.path.dirname()`, `os.path.abspath()` from the `os` module. This works but produces much uglier, harder-to-read code (`os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'logs')` vs. `Path(__file__).resolve().parents[3] / "logs"`).
- **Advantage of `pathlib`:** Paths become objects with methods (`.exists()`, `.mkdir()`, `.resolve()`) instead of raw strings you pass to separate `os.path` functions. The `/` operator is overloaded to join paths, which reads naturally.
- **Interview question:** *"What's the difference between `os.path` and `pathlib`, and why would you pick one over the other in 2024+?"* Good answer: `pathlib` is object-oriented and more readable; `os.path` is still fine and sometimes needed for very old codebases or specific low-level operations, but for new code `pathlib` is the modern default.

**`from datetime import datetime`**
- **What is it?** Standard-library class for representing a specific point in calendar time (year, month, day, hour, minute, second, microsecond).
- **Why used here?** I need "today's date" to build a filename like `pipeline_20260711.log` - a new log file per day, not one giant file that grows forever.
- **Alternative:** `time.strftime()` (older, function-based, less readable) or the third-party `arrow`/`pendulum` libraries (nicer APIs, but unnecessary dependency for something this simple).

---

## STEP 3 - Every line of code, explained

### Line 17
```python
LOG_DIR = Path(__file__).resolve().parents[3] / "logs"
```

1. **Original code:** `LOG_DIR = Path(__file__).resolve().parents[3] / "logs"`

2. **What this line does:** Computes an absolute path to a folder named `logs`, located three directory levels above wherever this `logger.py` file physically sits on disk, and stores that path in the module-level variable `LOG_DIR`.

3. **Why I wrote it:** I want every script, no matter which directory it's launched from (`python src/etl/01_ingest_raw.py` run from the project root vs. run from inside `src/etl/`), to always write logs to the *same* `logs/` folder at the project root - not a `logs/` folder that appears in a different place depending on your current working directory. Anchoring the path to `__file__` (this file's own location) rather than the current working directory makes that guarantee.

4. **What happens internally:**
   - `__file__` is a special variable Python automatically sets for every module, equal to the path of the `.py` file currently executing - here, `.../src/etl/utils/logger.py`. It's a *string* initially (or `PosixPath`-compatible string depending on OS).
   - `Path(__file__)` wraps that string in a `Path` object, giving it path-manipulation methods.
   - `.resolve()` converts it to an absolute, canonical path - resolving any `..` segments or symlinks, so I get a clean, unambiguous full path regardless of how the script was invoked (e.g., turns a relative invocation into `/Users/imamuddin/salary-intelligence-platform/src/etl/utils/logger.py`).
   - `.parents` is a sequence-like property on `Path` giving you every ancestor directory, indexed from closest to farthest. `.parents[0]` = `utils/`, `.parents[1]` = `etl/`, `.parents[2]` = `src/`, `.parents[3]` = the project root (`salary-intelligence-platform/`).
   - `/ "logs"` - the `/` operator is overloaded (via Python's `__truediv__` dunder method) on `Path` objects to mean "join this path segment onto the existing path," producing `.../salary-intelligence-platform/logs`.

5. **Output after execution:** `LOG_DIR` becomes a `PosixPath` object (on Linux/Mac) or `WindowsPath` (on Windows) pointing to, e.g., `/Users/imamuddin/salary-intelligence-platform/logs`. Nothing is created on disk yet - this line only computes the *path*, it doesn't make the folder.

6. **What if I remove this line:** The very next line (`LOG_DIR.mkdir(...)`) would immediately raise `NameError: name 'LOG_DIR' is not defined`, since it references a variable that no longer exists. The whole module would fail to import.

7. **Common interview questions:**
   - *"Why `.parents[3]` and not a hardcoded absolute path?"* - Hardcoding breaks the moment the project folder is renamed, moved, or cloned to a different machine (e.g., your laptop vs. a CI server vs. a colleague's machine) - a classic portability bug.
   - *"What would happen if you moved `logger.py` to a different folder depth?"* - `.parents[3]` would then point to the wrong directory, since the index is a *relative offset*, not tied to any name. This is a genuine fragility of this approach - worth acknowledging in an interview: "the tradeoff is it hardcodes the folder depth (3 levels), so moving this file requires updating that index."

8. **Alternative code:**
   ```python
   import os
   LOG_DIR = Path(os.getcwd()) / "logs"          # BAD: depends on cwd, not file location
   ```
   or, a more robust alternative that doesn't hardcode a depth:
   ```python
   def find_project_root(marker="requirements.txt"):
       p = Path(__file__).resolve()
       while not (p / marker).exists():
           p = p.parent
       return p
   LOG_DIR = find_project_root() / "logs"
   ```
   This second version walks *up* the tree looking for a known marker file (like `requirements.txt`) instead of counting a fixed number of levels - more robust to refactoring, but more code. This is a legitimate "alternative implementation" to discuss in an interview if asked "how would you improve this?"

9. **Best practices:** Anchor paths to `__file__`, never to the current working directory, in any reusable library/utility module. Scripts meant to be run directly can sometimes get away with `os.getcwd()`, but shared utility modules should not, since they might be imported from anywhere.

10. **Beginner explanation:** Think of `__file__` as Python automatically telling this file "hey, you live at this exact address on the computer." `.parents[3]` is like saying "go up three floors from here." I'm using that to always find the same `logs` room in the building, no matter which room (working directory) you were standing in when you asked for directions.

---

### Line 18
```python
LOG_DIR.mkdir(parents=True, exist_ok=True)
```

1. **Original code:** `LOG_DIR.mkdir(parents=True, exist_ok=True)`

2. **What this line does:** Actually creates the `logs/` folder on disk, if it doesn't already exist.

3. **Why I wrote it:** `logging.FileHandler` (used later in the file) will crash with `FileNotFoundError` if you try to open a log file inside a folder that doesn't exist yet. This line guarantees the folder exists *before* anything tries to write into it.

4. **What happens internally:** `.mkdir()` is a method on `Path` objects that issues the OS-level "create directory" system call.
   - `parents=True` - means "also create any missing parent directories along the way" (equivalent to `mkdir -p` in bash). Without it, if `logs/`'s parent somehow didn't exist, you'd get an error instead of the whole chain being created.
   - `exist_ok=True` - means "don't raise an error if the folder already exists, just silently do nothing." Without it, running this script a second time (once the folder already exists from the first run) would raise `FileExistsError`.

5. **Output after execution:** A `logs/` directory now physically exists on disk at the computed `LOG_DIR` path (or already existed and nothing visibly changes).

6. **What if I remove this line:** The first time you ever run any script in a fresh clone of this repo (before `logs/` exists), you'd get:
   ```
   FileNotFoundError: [Errno 2] No such file or directory: '.../logs/pipeline_20260711.log'
   ```
   thrown from deep inside the `logging` module when it tries to open the file handler - a confusing error to debug if you didn't know this line was responsible for preventing it.

7. **Common interview questions:**
   - *"What does `exist_ok=True` protect against, and what error would you see without it?"* - `FileExistsError` on the second run.
   - *"What's the bash equivalent of `mkdir(parents=True)`?"* - `mkdir -p`.
   - *"Where in the code's execution does this line actually run?"* - This is important and subtle: since this is at **module level** (not inside a function), it runs the *instant this module is imported*, not when `get_logger()` is called. That means just doing `from ... import logger` creates the `logs/` folder as a side effect, even if you never call `get_logger()` afterward.

8. **Alternative code:**
   ```python
   import os
   os.makedirs(LOG_DIR, exist_ok=True)   # equivalent, older-style API
   ```

9. **Best practices:** It's slightly debatable whether a module should have a *side effect* (creating a folder) just from being imported, versus doing it lazily inside `get_logger()` the first time it's actually needed. The current approach is simpler and the side effect is harmless/idempotent, but a stricter code reviewer might flag "import-time side effects" as something to avoid in larger systems, since it makes the module's behavior less predictable/testable in isolation (e.g., unit tests that just `import` this module now always touch the filesystem).

10. **Beginner explanation:** Before you can put a letter in a mailbox, the mailbox has to exist. This line builds the mailbox (the `logs` folder) if it isn't there yet, and does nothing (no error) if it's already built.

---

### Lines 21-28 - function signature, docstring, and the "don't duplicate handlers" guard

```python
def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger that writes to both a per-run log file
    and stdout. Safe to call multiple times (won't duplicate handlers).
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
```

1. **Original code:** as above.

2. **What this line does (as a block):** Defines the public function of this module. It first asks Python's logging system for a logger object identified by `name`. If that logger object already has output destinations ("handlers") attached to it - meaning some earlier call already set it up - it returns immediately without reconfiguring anything.

3. **Why I wrote it:** This is the single most important piece of logic in the whole file, and it exists to fix a very real, very common bug. `logging.getLogger(name)` doesn't create a *new* logger every time you call it - Python's `logging` module keeps an internal global registry, keyed by name, and `getLogger("ingest_raw")` called twice returns the *same underlying object* both times. If I blindly attached a new file handler and console handler every single time `get_logger("ingest_raw")` was called (e.g., if a script imports and calls it multiple times, or in a notebook where cells get re-run), each message would get printed multiple times - once per accumulated handler. This guard prevents that.

4. **What happens internally, line by line:**
   - `def get_logger(name: str) -> logging.Logger:` - declares a function named `get_logger` taking one parameter, `name`, type-hinted as `str` (a hint only - Python doesn't enforce this at runtime; passing an int wouldn't crash here, it would just likely misbehave later). The `-> logging.Logger` is a return-type hint, documenting that this function returns a `Logger` object.
   - The docstring (the triple-quoted string right after the `def` line) isn't executable code - it's metadata attached to the function, retrievable via `get_logger.__doc__`, and it's what tools like `help(get_logger)` or IDE tooltips display.
   - `logger = logging.getLogger(name)` - calls into the `logging` module's internal registry. Internally, `logging` maintains a tree of `Logger` objects in a module-level dictionary (`logging.Logger.manager.loggerDict`). If `name` was never seen before, a brand-new `Logger` object is created, stored in that dict, and returned. If `name` *was* seen before, the *exact same object* (same memory address) is returned.
   - `if logger.handlers:` - every `Logger` object has a `.handlers` attribute, a plain Python list of `Handler` objects currently attached to it. A brand-new logger starts with an empty list (`[]`), which is falsy in a boolean context. So `if logger.handlers:` is really asking "does this list have at least one item in it?" - i.e., "has someone already configured this logger?"
   - `return logger` (inside the `if`) - if handlers already exist, I short-circuit and hand back the already-configured logger as-is, skipping all the setup code below.

5. **Output after execution (of just this snippet, first call vs. second call):**
   - First call with `name="ingest_raw"`: `logger.handlers` is `[]` (empty) → the `if` is `False` → execution falls through to the rest of the function (handler setup, shown next).
   - Second call with the same `name="ingest_raw"` (e.g., from another script that also does `get_logger("ingest_raw")`): `logger.handlers` now has 2 items in it already (from the first call) → the `if` is `True` → I return immediately.

6. **What if I remove this line (just the `if logger.handlers: return logger` guard):** Every repeated call to `get_logger("ingest_raw")` would append two *more* handlers (one file, one console) to the same logger. After 3 calls, you'd have 6 handlers, and every single `log.info(...)` call afterward would print the same message **6 times** - a classic, very commonly-seen bug in real Python codebases. This is worth explicitly demonstrating if asked in an interview, since "I've hit this bug before and know how to fix it" is a strong, concrete signal of real experience.

7. **Common interview questions:**
   - *"What does `logging.getLogger(name)` do if called twice with the same name?"* - Returns the same object both times (singleton-per-name behavior).
   - *"What bug does the `if logger.handlers` check prevent, and what would you observe if it were missing?"* - Duplicate log lines, multiplying with every repeated call.
   - *"Is this thread-safe?"* - This is a great advanced question. The check-then-act pattern (`if logger.handlers: ... else: attach handlers`) has a theoretical race condition if two threads called `get_logger("x")` for the very first time *simultaneously* - both could see an empty handler list and both proceed to attach handlers, resulting in duplicates. In practice, `logging.getLogger()` itself has internal locking that makes creating the Logger object thread-safe, but this specific double-attach race on a *brand new* name is a genuine, if narrow, edge case. In this project's context (single-threaded ETL scripts run sequentially), it's a non-issue - but it's the kind of nuance worth knowing you *could* be asked about.

8. **Alternative code (a more explicit "already configured" flag, avoiding the handlers-list-as-proxy pattern):**
   ```python
   _configured_loggers = set()

   def get_logger(name: str) -> logging.Logger:
       logger = logging.getLogger(name)
       if name in _configured_loggers:
           return logger
       _configured_loggers.add(name)
       # ... setup ...
       return logger
   ```
   This is arguably more explicit about intent ("have I configured this before?" vs. "does it happen to have handlers?"), at the cost of one more module-level variable to track.

9. **Best practices:** This exact "check for existing handlers before attaching new ones" pattern is extremely common in real-world Python logging setup functions - it's essentially the standard idiom for making a `get_logger`-style function safe to call repeatedly (e.g., once per module, once per function call, from a Jupyter notebook that re-executes cells, etc.).

10. **Beginner explanation:** Imagine calling a receptionist's desk phone. The first time, you set up your voicemail greeting. If you call the same desk again, you don't want to be asked to record ANOTHER greeting that plays alongside the first one - you just want the same voicemail box you already set up. This check is Python asking "have I already set this logger's voicemail up?" before doing it again.

---

### Lines 30-34 - log level and formatter

```python
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
```

1. **Original code:** as above.

2. **What this line does:** Sets the minimum "severity level" this logger will actually process (`INFO` and above - so `INFO`, `WARNING`, `ERROR`, `CRITICAL` all get through, but `DEBUG` messages get silently dropped), then builds a `Formatter` object describing exactly how each log line should look as text.

3. **Why I wrote it:** Without `setLevel`, a `Logger`'s effective level defaults to `WARNING` - meaning `log.info(...)` calls (which this whole project uses heavily, e.g. `log.info(f"Ingesting raw source: {name}")`) would be **silently swallowed and never appear anywhere**, which would be a very confusing, hard-to-debug situation ("why isn't anything printing?"). I explicitly lower the threshold to `INFO` so those calls actually produce output.

4. **What happens internally:**
   - Python's `logging` module defines severity levels as integers: `DEBUG=10`, `INFO=20`, `WARNING=30`, `ERROR=40`, `CRITICAL=50`. `logging.INFO` is just the integer `20` under a readable name.
   - `.setLevel(logging.INFO)` stores `20` as this logger's threshold. When you later call `logger.info(...)`, internally the logger compares the message's level (`INFO`=20) against its own threshold (20) - since `20 >= 20`, the message is processed. A hypothetical `logger.debug(...)` call (level 10) would be compared as `10 >= 20` → `False` → dropped before even reaching any handler.
   - `logging.Formatter(fmt_string, datefmt=...)` builds an object whose job is to turn a `LogRecord` (an internal object holding the message, timestamp, level, logger name, etc.) into the final text string that gets written out. The format string uses `%`-style placeholders that `Formatter` fills in:
     - `%(asctime)s` → the formatted timestamp (formatted according to `datefmt`)
     - `%(levelname)-8s` → the level name (`INFO`, `WARNING`, etc.), left-justified and padded to at least 8 characters wide (the `-8` means left-align in an 8-character field - this is so `INFO` and `WARNING` and `CRITICAL` all line up in columns when you read the log file, since they're different lengths)
     - `%(name)s` → the logger's name (the `name` parameter passed into `get_logger`, e.g. `"ingest_raw"`)
     - `%(message)s` → the actual text you passed to `.info(...)`/`.warning(...)`/etc.
   - `datefmt="%Y-%m-%d %H:%M:%S"` - a `strftime`-style format string controlling how the timestamp portion renders: 4-digit year, 2-digit month, 2-digit day, then hour:minute:second in 24-hour time.

5. **Output after execution:** No visible output yet (this just configures objects in memory) - but once messages start flowing, a line will look like:
   ```
   2026-07-11 14:32:07 | INFO     | ingest_raw | Ingesting raw source: fact_salary_unified <- fact_salary_unified.csv
   ```

6. **What if I remove `setLevel`:** As explained above - every `log.info(...)` call across the entire ~9-script pipeline would silently produce zero output, since the default threshold (`WARNING`) is higher than `INFO`. This would be an extremely confusing bug to track down, since no error is raised - things just silently don't print.

7. **What if I remove the `Formatter`/skip formatting entirely:** The handlers (below) would fall back to Python's default bare format, which is just the raw message with no timestamp, level, or logger name - making the log files far less useful for debugging ("something happened" instead of "at 14:32:07, the `ingest_raw` script logged this INFO-level message").

8. **Common interview questions:**
   - *"What are Python's logging levels, in order, and what are their numeric values?"* - DEBUG(10) < INFO(20) < WARNING(30) < ERROR(40) < CRITICAL(50).
   - *"If you call `logger.setLevel(logging.WARNING)`, what happens to a subsequent `logger.info(...)` call?"* - It's silently dropped; nothing is output, no error is raised.
   - *"What's the difference between a logger's level and a handler's level?"* - Great advanced question, and relevant here: both the `Logger` object and each individual `Handler` attached to it can independently set a minimum level. A message must clear *both* thresholds to actually be output. This file only sets the level on the `logger`, not on the individual handlers - meaning both handlers inherit "no restriction beyond the logger's INFO threshold," effectively defaulting to `WARNING`-level-or-lower filtering being irrelevant since the logger itself already filtered. This is a subtlety worth being able to explain if probed.

9. **Alternative code:**
   ```python
   fmt = logging.Formatter(
       fmt="{asctime} | {levelname:<8} | {name} | {message}",
       style="{",  # modern {}-style formatting instead of %-style
   )
   ```
   Python's `logging.Formatter` supports both old `%`-style and newer `{}`-style (or even `$`-style, Template strings) format specifications via the `style` parameter. The project uses `%`-style, which is the traditional/default choice and still extremely common in real codebases, even though `{}`-style is generally considered more modern/readable Python elsewhere.

10. **Beginner explanation:** `setLevel` is like setting a volume threshold on a walkie-talkie - "only let messages at least this loud through." `Formatter` is the template for how each message gets written down - like a form with blanks: "On [date] at [time], [who] said: [what]."

---

### Lines 36-38 - the file handler

```python
    run_stamp = datetime.now().strftime("%Y%m%d")
    file_handler = logging.FileHandler(LOG_DIR / f"pipeline_{run_stamp}.log")
    file_handler.setFormatter(fmt)
```

1. **Original code:** as above.

2. **What this line does:** Computes today's date as a compact string (e.g., `20260711`), builds a `FileHandler` that will append log messages to a file named `pipeline_20260711.log` inside the `logs/` folder, and attaches the formatter I just built to it.

3. **Why I wrote it:** I want log output to persist to disk (not just print to the screen and vanish when the terminal closes), so that after a pipeline run finishes - especially an unattended/scheduled one - you can go back and inspect exactly what happened. Naming the file with today's date means each day gets its own file, rather than one giant, ever-growing file, and re-running the pipeline multiple times in the same day naturally appends to that day's single file (since `FileHandler`'s default mode is append, `'a'`, not overwrite).

4. **What happens internally:**
   - `datetime.now()` asks the OS for the current date and time, returning a `datetime` object holding all of year/month/day/hour/minute/second/microsecond.
   - `.strftime("%Y%m%d")` formats just the date portion (no separators) into a string - `%Y` = 4-digit year, `%m` = 2-digit month, `%d` = 2-digit day, concatenated with no `-` or `/` between them (unlike the earlier `datefmt` I set on the formatter, which *does* use `-` and `:` separators for readability inside the log lines - two different format strings for two different purposes: one for a filename-safe string, one for a human-readable timestamp).
   - `f"pipeline_{run_stamp}.log"` - an f-string (formatted string literal) that substitutes the `run_stamp` variable's value directly into the string, producing e.g. `"pipeline_20260711.log"`.
   - `LOG_DIR / f"..."` - again using `pathlib`'s overloaded `/` operator to join the `logs/` directory path with this filename, producing a full path object.
   - `logging.FileHandler(path)` - a `Handler` subclass whose job, when a log record is emitted, is to open the file at `path` (in append mode by default) and write the formatted line to it. Internally, on construction, it actually opens a file descriptor to that path immediately (not lazily on first write) - meaning if the path were invalid, this line itself (not a later `.info()` call) would raise the error.
   - `.setFormatter(fmt)` - tells this specific handler "use this Formatter object to turn each LogRecord into text before writing it."

5. **Output after execution:** A file at, e.g., `/home/.../logs/pipeline_20260711.log` is opened (created if it doesn't exist yet) and ready to receive appended lines. Nothing is written to it yet at this exact line - writing happens later, whenever `.info()`/`.warning()`/etc. are actually called on the logger.

6. **What if I remove these three lines entirely:** The logger would have no file output at all - messages would only go to the console (once I add the console handler below) and vanish the moment the terminal session ends. You'd lose the ability to audit a pipeline run after the fact, which defeats a core stated purpose of this module (per its own docstring: "failures, row counts, and data quality issues are always traceable after the fact").

7. **Common interview questions:**
   - *"Why is the log filename date-stamped instead of a single fixed name like `pipeline.log`?"* - Prevents one unbounded, ever-growing file; gives you a natural daily audit trail; makes it easy to `grep` a specific day's run without wading through the whole project's history.
   - *"What file mode does `FileHandler` use by default - append or overwrite?"* - Append (`'a'`). This matters: if it defaulted to overwrite (`'w'`), running the same script twice in one day would destroy the first run's log output.
   - *"What would happen if the `logs/` directory didn't exist when this line ran?"* - This ties back to line 18 - `FileHandler.__init__` would raise `FileNotFoundError` immediately, which is exactly why I pre-created the directory earlier in the module.

8. **Alternative code (a more production-grade version using log rotation):**
   ```python
   from logging.handlers import RotatingFileHandler
   file_handler = RotatingFileHandler(
       LOG_DIR / "pipeline.log", maxBytes=10_000_000, backupCount=5
   )
   ```
   `RotatingFileHandler` automatically starts a new file once the current one exceeds `maxBytes`, keeping up to `backupCount` old versions and deleting the oldest - this is the more common pattern in long-running production services (where a date-per-file approach could still produce huge files during a single very active day). For a batch ETL pipeline that runs occasionally, the simpler date-stamped approach used here is entirely reasonable and arguably easier to reason about.

9. **Best practices:** Always call `.setFormatter()` on every handler individually - Python's `logging` does NOT automatically apply a `Logger`-level formatter to all its handlers; formatting is a per-handler concern. This is a common beginner mistake: setting up a beautiful formatter and then wondering why the file/console output looks like the ugly Python default - it's because they forgot to attach the formatter to that specific handler.

10. **Beginner explanation:** This creates today's diary page (the log file) and tells it "write everything down using the format template I designed earlier."

---

### Lines 40-41 - the console handler

```python
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(fmt)
```

1. **Original code:** as above.

2. **What this line does:** Creates a second output destination - this time, printing to the terminal screen (standard output) instead of a file - and attaches the same formatter to it, so console output looks identical in structure to the file output.

3. **Why I wrote it:** I want to see log messages live, in real time, as a script runs (useful during development and for watching a pipeline's progress), in addition to having them permanently saved to the file. This is the classic "log to both file and console" pattern.

4. **What happens internally:**
   - `logging.StreamHandler(sys.stdout)` - a `Handler` subclass that writes to any file-like "stream" object; I explicitly pass `sys.stdout` (the process's standard-output stream - what shows up in your terminal when you don't redirect it elsewhere).
   - **Why `sys.stdout` explicitly, rather than leaving the argument out?** This is a important, often-missed detail: `logging.StreamHandler()` called with *no* argument defaults to `sys.stderr` (standard error), not `sys.stdout`. For a lot of use cases that's fine or even preferred (many CLI tool conventions say "logs go to stderr, actual program output goes to stdout"), but for this project, I want log messages to show up in the normal console output stream, so I override the default explicitly.
   - `.setFormatter(fmt)` - same reasoning as the file handler: format must be set per-handler.

5. **Output after execution:** No visible output yet - this configures the object. Once messages are logged, they'll print to the terminal in the same `2026-07-11 14:32:07 | INFO | ingest_raw | ...` format as the file.

6. **What if I remove these two lines:** The logger would still write to the file, but you'd see **nothing** in your terminal while a script runs - no progress indication at all until you go check the log file afterward. For an interactive development workflow, this would feel broken ("is the script hanging or working?").

7. **Common interview questions:**
   - *"What does `StreamHandler()` default to if you don't pass an argument?"* - `sys.stderr`. This is a very commonly-missed detail and a great "gotcha" interview question.
   - *"Why might a CLI tool deliberately send logs to `stderr` instead of `stdout`?"* - So that if someone pipes your program's real output into another command (`myscript | grep foo`), log/diagnostic noise doesn't get mixed into the data being piped - `stdout` is reserved for the actual output, `stderr` for side-channel diagnostics. This project deliberately chooses `stdout` instead, since it's a set of standalone ETL scripts, not a Unix-pipeline-composable tool - a reasonable, context-appropriate choice worth being able to justify if asked "why not stderr?"

8. **Alternative code:**
   ```python
   console_handler = logging.StreamHandler(sys.stderr)   # the more "Unix-conventional" choice
   ```

9. **Best practices:** Be deliberate and explicit about `stdout` vs. `stderr` rather than relying on the default - as this file does, by passing `sys.stdout` explicitly instead of omitting the argument. Relying on implicit defaults for something with two meaningfully different behaviors is a subtle source of bugs/confusion down the line.

10. **Beginner explanation:** This sets up a second "reader" who reads the same diary entries out loud to you in the room (the terminal), at the same time the file version is being written down.

---

### Lines 43-45 - attaching handlers and returning

```python
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
```

1. **Original code:** as above.

2. **What this line does:** Registers both handlers I just built onto the `logger` object (this is the step that actually connects "when you call `.info()` on this logger, both of these handlers will run"), then hands the fully configured `Logger` object back to whoever called `get_logger(...)`.

3. **Why I wrote it:** Building `Handler` objects alone does nothing - a `Logger` only knows to *use* a handler once it's been explicitly added via `.addHandler()`. This is the step that wires everything I built (level, formatter, file destination, console destination) into one working object.

4. **What happens internally:**
   - `.addHandler(handler)` simply appends the given handler object to the logger's internal `.handlers` list (the same list I checked was empty back in Step 3's `if logger.handlers:` guard - this is the mutation that makes that guard meaningful on any *future* call).
   - When later code calls `logger.info("some message")`, internally: (a) the logger checks the message's level against its own threshold (set via `setLevel`), (b) if it passes, a `LogRecord` object is created capturing the message, timestamp, level, etc., (c) the logger iterates over every handler in `.handlers` and calls each one's `.emit()` method, passing the record, (d) each handler independently formats the record using its own attached `Formatter` and writes it to its own destination (file or console).
   - `return logger` - sends the object back to the caller. In the calling code (`log = get_logger("ingest_raw")`), the name `log` now refers to this fully-configured `Logger` object, ready to have `.info()`, `.warning()`, `.error()` called on it throughout that script.

5. **Output after execution:** The function returns a `Logger` object with exactly 2 handlers attached. From this point forward, any `.info()`/`.warning()`/`.error()` call on this logger (or any future `get_logger("ingest_raw")` call anywhere else in the program, since it's the same underlying object) produces one line in the console AND one appended line in the day's log file.

6. **What if I remove `addHandler` calls:** The logger would exist and accept `.info()` calls without error, but **nothing would ever be output anywhere** - no console text, no file lines - since a `Logger` with zero handlers has nowhere to send its records. This is a silent-failure bug, not a crash, which makes it particularly nasty to debug.

7. **What if I remove `return logger`:** The function would implicitly return `None` (Python's default for a function with no explicit `return`). Every calling script's `log = get_logger("ingest_raw")` would set `log` to `None`, and the very next line calling `log.info(...)` would crash with `AttributeError: 'NoneType' object has no attribute 'info'`.

8. **Common interview questions:**
   - *"What's the difference between creating a Handler object and adding it to a Logger?"* - Creating it just builds the object in memory with its configuration; adding it is what makes the Logger actually dispatch messages to it. This distinction (construction vs. registration) is a good general software-design point that shows up in lots of "observer pattern"-style APIs, not just logging.
   - *"If a function has no `return` statement, what does it return?"* - `None`, implicitly. A fundamental Python question, but important here since forgetting `return logger` would be a real, easy-to-make bug.
   - *"Trace through what happens, internally, when you call `log.info('hello')` on the logger this function returns."* - This is a great "explain execution flow" question; a strong answer covers: level check → LogRecord creation → iterate handlers → each handler formats independently → each handler writes to its own destination.

9. **Alternative code:** Nothing meaningfully different here - this is about as minimal as this logic gets. A stricter version might return a **copy** or wrapper to prevent external code from mutating `.handlers` directly, but that's over-engineering for this project's actual needs.

10. **Beginner explanation:** `addHandler` is like telling the diary "when I write an entry, also mail a copy to these two addresses" (the file, and the screen). `return logger` is handing the finished, ready-to-use diary back to whoever asked for it.

---

## STEP 4 - Every function, summarized

Only one function exists in this file: `get_logger(name: str) -> logging.Logger`.

- **Purpose:** Return a fully configured, ready-to-use `Logger` instance for the given name, safe to call repeatedly without side effects beyond the first call.
- **Inputs:** `name` (str) - an identifier, conventionally the module/script's purpose (e.g., `"ingest_raw"`, `"clean_and_reconcile"`). This becomes both the registry key in Python's global logger dictionary and the text that appears in every log line's `%(name)s` field.
- **Outputs / Return value:** A `logging.Logger` object with two handlers attached (file + console), both sharing one formatter, level set to `INFO`.
- **Arguments:** Just the one, `name` - no optional/keyword arguments, no defaults.
- **Execution flow:** Check registry for existing logger with this name → if already configured, return early → otherwise set level, build formatter, build+attach file handler, build+attach console handler → return.
- **Time complexity:** O(1) - every operation (dictionary lookup, list append, object construction) is constant-time; there's no loop over any input whose size varies with data.
- **Space complexity:** O(1) per call in terms of new memory (fixed number of small objects created); across the whole program, O(k) where k = number of *distinct* names ever passed in (since `logging`'s internal registry keeps one Logger object per unique name, for the program's lifetime).
- **Edge cases:** Calling with the same name from multiple different scripts (handled correctly, thanks to the guard). Calling with an empty string `""` as name (technically works, since `logging` allows it - though it's an unusual, not-recommended practice). Calling before `LOG_DIR` exists is impossible in practice here, since module-level code guarantees it exists before `get_logger` can even be called.
- **Industry usage:** This exact pattern (module-level `get_logger(name)` helper, guarded against duplicate handlers) is extremely common in real production Python codebases - you'll see close variants of this in countless open-source projects and internal company tooling.
- **Interview questions:** Already covered extensively above, per-line.

---

## STEPS 5-9 - not applicable to this file

This file contains **no pandas, no SQL, no scikit-learn/ML, no PostgreSQL-specific code, and no Streamlit code** - it's pure Python standard library. This is explicitly noted rather than silently skipped.

---

## STEP 10 - Summary, diagrams, and interview prep

**Summary:** `logger.py` is a 45-line, zero-dependency utility module providing one function, `get_logger(name)`, that returns a `Logger` configured to write timestamped, leveled messages to both a daily log file and the console, safely callable multiple times without duplicating output.

**Flow diagram (execution order within `get_logger`):**
```
get_logger("ingest_raw") called
        │
        ▼
logging.getLogger("ingest_raw")  ── returns existing object if name seen before
        │
        ▼
   handlers already
   attached? ──Yes──► return logger immediately (STOP)
        │No
        ▼
setLevel(INFO)
        │
        ▼
build Formatter (timestamp | level | name | message)
        │
        ▼
build FileHandler(logs/pipeline_YYYYMMDD.log) ── attach Formatter
        │
        ▼
build StreamHandler(sys.stdout) ── attach Formatter
        │
        ▼
addHandler(file_handler), addHandler(console_handler)
        │
        ▼
    return logger
```

**Real industry usage:** This exact "get_logger with duplicate-handler guard" idiom is standard in production ETL/data-engineering codebases, CLI tools, and backend services across the industry - knowing this pattern cold, and being able to explain *why* the guard exists, is a transferable, real skill (not project-specific trivia).

**Interview explanation (30-second version you should be able to say out loud):** *"This module centralizes logging setup so every script in the pipeline gets consistent, timestamped output to both a file and the console, without duplicating configuration code nine times. The main subtlety is that Python's `logging.getLogger(name)` returns the same object for the same name every time it's called, so I added a guard that checks if handlers are already attached before reconfiguring - otherwise repeated calls would cause duplicate log lines."*

---

## Interview questions - answer these, your mentor will correct you

**Beginner (5):**
1. What does `logging.getLogger("x")` return if called twice with the same string?
2. What's the difference between `logging.INFO` and `logging.WARNING` - which is more severe?
3. What does `Path(__file__).resolve()` do, in your own words?
4. What does `exist_ok=True` do in `.mkdir(parents=True, exist_ok=True)`, and what error would you get without it on a second run?
5. If a function has no `return` statement, what value does calling it produce?

**Intermediate (5):**
6. Why does this file explicitly set `.setFormatter(fmt)` on *each* handler individually, instead of once on the logger?
7. What bug would occur if the `if logger.handlers: return logger` guard were deleted, and this function were called 3 times with the same name?
8. What does `StreamHandler()` default to if you don't pass it an argument, and why does this file override that default?
9. What's the time complexity of a single call to `get_logger()`, and why?
10. Why is the log filename date-stamped (`pipeline_20260711.log`) instead of using one fixed filename?

**Advanced (5):**
11. Is the `if logger.handlers: return logger` check-then-act pattern thread-safe? Explain the theoretical race condition.
12. Why does anchoring `LOG_DIR` to `.parents[3]` create a fragility if this file is ever moved to a different folder depth - and how would you write a more robust version?
13. Explain the full internal path a message takes from `log.info("hello")` being called to text appearing on your screen and in the log file.
14. What's the tradeoff between this file's simple date-stamped `FileHandler` approach and using `RotatingFileHandler` instead?
15. Why might `sys.stderr` (the `StreamHandler` default) be the *more* conventional choice for a CLI tool, and why does this project deliberately choose `sys.stdout` instead?

**Coding question:**
16. Without looking at the file, write `get_logger(name)` from scratch, including the duplicate-handler guard, from memory.

**Scenario-based question:**
17. You run the pipeline and notice every log message is appearing 4 times in the console. What are the possible causes, and how would you debug it?

Take your time - answer as many as you'd like, in any order. Your mentor will correct/explain each one before moving to `NEXT FILE`.
