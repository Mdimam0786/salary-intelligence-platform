# File 2 of ~90: `src/etl/utils/validation.py`

This is my second infrastructure file - still no business logic about
salaries specifically, but a real step up in Python complexity from
`logger.py`. This one introduces **dataclasses**, a **property**, and real
**pandas** operations. It's the framework every data-quality check in the
whole pipeline (Phase 1's raw ingestion, Phase 2's staging validation) is
built on top of.

The code I'm walking through:

```python
"""
validation.py
Data quality validation framework.

Interview talking point:
Rather than validating ad-hoc inside notebooks, I centralize data quality
rules here so the SAME rules run in local dev, CI, and (conceptually) in a
scheduled production pipeline. Each check returns a structured result so I
can build a Data Quality Dashboard (Power BI page 14) directly from this
output instead of re-deriving it.
"""

from dataclasses import dataclass, field
from typing import Callable
import pandas as pd


@dataclass
class CheckResult:
    check_name: str
    passed: bool
    detail: str
    severity: str = "warning"  # "warning" | "critical"


@dataclass
class ValidationReport:
    source_name: str
    row_count: int
    results: list = field(default_factory=list)

    def add(self, result: CheckResult):
        self.results.append(result)

    @property
    def critical_failures(self):
        return [r for r in self.results if r.severity == "critical" and not r.passed]

    def to_markdown(self) -> str:
        lines = [f"# Data Quality Report - {self.source_name}",
                 f"Row count: {self.row_count}", ""]
        for r in self.results:
            status = "PASS" if r.passed else "FAIL"
            lines.append(f"- [{status}] ({r.severity}) **{r.check_name}** - {r.detail}")
        return "\n".join(lines)


def check_no_negative_salary(df: pd.DataFrame, col: str) -> CheckResult:
    n_bad = (df[col] < 0).sum()
    return CheckResult(
        "no_negative_salary", n_bad == 0,
        f"{n_bad} rows with negative {col}", severity="critical",
    )


def check_salary_range(df: pd.DataFrame, col: str, low=1000, high=2_000_000) -> CheckResult:
    n_bad = ((df[col] < low) | (df[col] > high)).sum()
    return CheckResult(
        "salary_within_plausible_range", n_bad == 0,
        f"{n_bad} rows outside [{low}, {high}] {col} - flagged as outliers, not dropped",
    )


def check_required_not_null(df: pd.DataFrame, cols: list) -> CheckResult:
    null_counts = {c: int(df[c].isnull().sum()) for c in cols}
    n_bad = sum(null_counts.values())
    return CheckResult(
        "required_fields_not_null", n_bad == 0,
        f"Null counts: {null_counts}", severity="critical" if n_bad > 0 else "warning",
    )


def check_valid_categorical(df: pd.DataFrame, col: str, allowed: set) -> CheckResult:
    bad_values = set(df[col].dropna().unique()) - allowed
    return CheckResult(
        f"valid_categorical_{col}", len(bad_values) == 0,
        f"Unexpected values: {bad_values}" if bad_values else "All values in allowed set",
    )


def check_duplicates(df: pd.DataFrame, subset: list) -> CheckResult:
    n_dupes = df.duplicated(subset=subset).sum()
    return CheckResult(
        "no_exact_duplicates", n_dupes == 0,
        f"{n_dupes} duplicate rows on {subset}",
    )
```

---

## STEP 1 - What is this file?

**What is it?** A small, self-contained framework for running structured data-quality checks against a pandas DataFrame. It defines two data-holding classes (`CheckResult`, `ValidationReport`) and five standalone check functions, each returning a `CheckResult`.

**Why does it exist?** Without it, every script that wants to validate data would either (a) skip validation entirely, or (b) write ad-hoc `assert` statements or `print()` calls scattered through notebooks - which can't be aggregated, can't produce a report, and don't distinguish "this is a minor issue" from "this is a pipeline-breaking issue." This file gives every check a **consistent shape** (pass/fail, severity, human-readable detail) so results can be collected, filtered, and rendered identically everywhere.

**Where is it called / who calls it?** `01_ingest_raw.py` imports `ValidationReport`, `check_required_not_null`, `check_duplicates` to profile the two raw source files. `02_clean_and_reconcile.py` imports `ValidationReport`, `check_no_negative_salary`, `check_salary_range`, `check_required_not_null`, `check_valid_categorical` to validate the cleaned staging table before it's written to disk.

**What happens if this file is deleted?** Both `01_ingest_raw.py` and `02_clean_and_reconcile.py` fail at import time with `ModuleNotFoundError`. More importantly, even if you hand-patched around the import, you'd lose the entire "did the pipeline actually validate itself" story - the project's stated data-quality-first design would become an unverifiable claim instead of something with actual generated evidence (the `.md` reports in `data/quality_reports/`).

**Its purpose in the whole architecture:** It's the **quality gate** layer, sitting between raw/staged data and everything downstream. Conceptually equivalent to what a tool like Great Expectations or dbt tests does in a more heavyweight production stack - this file is a lightweight, hand-rolled version of the same idea, sized appropriately for this project.

**Architecture diagram:**
```
                    ┌───────────────────┐
                    │  validation.py     │
                    │  CheckResult        │
                    │  ValidationReport    │
                    │  check_*() functions  │
                    └─────────┬───────────┘
                              │ imported by
              ┌───────────────┴────────────────┐
              ▼                                 ▼
     01_ingest_raw.py                  02_clean_and_reconcile.py
     (profiles 2 raw CSVs)             (validates staging output)
              │                                 │
              ▼                                 ▼
   data/quality_reports/*.md         data/quality_reports/
   (via .to_markdown())              stg_salary_fact_validation.md
```

---

## STEP 2 - Every import, explained

```python
from dataclasses import dataclass, field
from typing import Callable
import pandas as pd
```

**`from dataclasses import dataclass, field`**
- **What is it?** `dataclasses` is a standard-library module (since Python 3.7) providing a decorator, `@dataclass`, that auto-generates boilerplate for classes whose main job is to hold data - specifically `__init__`, `__repr__`, and `__eq__` methods, which you'd otherwise have to write by hand.
- **Why used here?** `CheckResult` and `ValidationReport` are both pure data containers - they hold a handful of named fields and (in `ValidationReport`'s case) a couple of small helper methods, but no complex internal state machine. This is exactly the use case `@dataclass` was designed for.
- **`field`** specifically is a helper function needed whenever a dataclass field's default value would be a *mutable* object (like a list) - I'll dig into exactly why when I hit `results: list = field(default_factory=list)`.
- **Alternatives:** Plain classes with a hand-written `__init__` (much more boilerplate for the same result); `NamedTuple` from `typing` (immutable, lighter-weight, but can't have you-add-to-it mutable state or methods as naturally); Pydantic's `BaseModel` (adds runtime type *validation*, not just type *hints* - heavier, third-party, but very popular in production APIs).
- **Advantages of `@dataclass` here:** Zero extra dependencies (stdlib), auto-generates a readable `__repr__` (so `print(check_result)` gives you something useful instead of `<CheckResult object at 0x7f...>`), auto-generates `__eq__` (so two `CheckResult` objects with the same field values compare as equal - useful for testing).
- **Interview question:** *"What three things does `@dataclass` generate for you automatically, and why does that matter here?"* - `__init__`, `__repr__`, `__eq__`; it matters because these two classes exist purely to hold and report data, and hand-writing that boilerplate for two classes would be pure repetition with no added value.

**`from typing import Callable`**
- **What is it?** A generic type hint from the `typing` module representing "a function (or anything callable)."
- **Why used here?** Important to flag: **this import is unused**. Nowhere in the file is `Callable` referenced. This is a real, if minor, code-quality issue - a leftover from an earlier draft (perhaps a plan to support custom check functions as parameters) that was never cleaned up.
- **What happens if you remove it?** Nothing - the file behaves identically, since it was never used. This is exactly the kind of thing a linter (like `flake8` or `ruff`) would flag as `F401: 'typing.Callable' imported but unused`.
- **Interview question:** *"If you ran a linter on this file, what would it flag, and why does an unused import matter even though it doesn't cause a bug?"* - Good answer: it's not a functional bug, but unused imports add noise, slightly slow down import time, and can mislead a reader into thinking `Callable` is used somewhere they need to find - cleanliness/maintainability, not correctness.

**`import pandas as pd`**
- **What is it?** The de facto standard third-party library for tabular data manipulation in Python - provides the `DataFrame` and `Series` classes this whole project is built around.
- **Why used here?** Every check function takes a `pd.DataFrame` as input and needs to inspect its columns (checking for nulls, negative values, duplicates, unexpected categories).
- **Alternatives:** `polars` (a newer, often faster DataFrame library with a stricter API), raw Python with `csv.DictReader` (would work but lose all of pandas' vectorized operations, making every check dramatically slower and more verbose to write).
- **The `as pd` alias:** Universal community convention - virtually every pandas codebase in existence uses `pd` as the alias, to the point that deviating from it (e.g., `import pandas as pandas`) would itself be flagged as unconventional in a code review.

---

## STEP 3 - Every line of code, explained

### Lines 18-23 - the `CheckResult` dataclass

```python
@dataclass
class CheckResult:
    check_name: str
    passed: bool
    detail: str
    severity: str = "warning"  # "warning" | "critical"
```

1. **Original code:** as above.

2. **What this line does:** Declares a class named `CheckResult` with four fields: `check_name` (a string identifying which check this is), `passed` (a boolean - did the check succeed?), `detail` (a human-readable string explaining the result), and `severity` (a string defaulting to `"warning"` if not specified, distinguishing minor issues from pipeline-breaking ones).

3. **Why I wrote it:** Every validation check in this project needs to produce the *same shape* of result, so results from different checks can be collected into one list, filtered (e.g., "show me only the critical failures"), and rendered uniformly as markdown. Without a shared structure, each check might return a different ad-hoc tuple or dict shape, making downstream code fragile and full of `if isinstance(...)` branching.

4. **What happens internally:**
   - `@dataclass` is a **decorator** - syntactically, `@dataclass\nclass CheckResult: ...` is equivalent to writing `class CheckResult: ...` and then, immediately after, doing `CheckResult = dataclass(CheckResult)`. The decorator takes the class you wrote (with just field declarations, no `__init__`) and returns a *new* version of that class with `__init__`, `__repr__`, and `__eq__` methods injected, generated by inspecting the field annotations.
   - `check_name: str` - this is a **class-level annotation**, not a normal variable assignment. `dataclass` reads these annotations (via Python's `__annotations__` mechanism) to know which fields to include in the generated `__init__`. There's no default value here, so this becomes a *required* positional/keyword argument in the generated constructor.
   - `passed: bool`, `detail: str` - same pattern, also required.
   - `severity: str = "warning"` - this one *does* have a default value, so in the generated `__init__`, it becomes `severity: str = "warning"` as a parameter with a default - meaning callers can omit it and get `"warning"` automatically. Crucially: **since `str` is immutable**, using a plain default value like this is safe (more on why that matters in the very next class, where a *list* default requires special handling).
   - The comment `# "warning" | "critical"` is **not enforced by Python at all** - it's a human-readable note about the two intended string values, but nothing stops you from passing `severity="banana"`; there's no validation here (this is a real, worth-noting limitation - a stricter version would use an `Enum` or `Literal["warning", "critical"]` type hint, discussed below).

5. **Output after execution:** After this class definition runs, `CheckResult` becomes a usable class. Calling `CheckResult("no_negative_salary", True, "0 rows with negative salary", severity="critical")` produces an object with those four attributes set, and `print()`-ing it automatically shows something like `CheckResult(check_name='no_negative_salary', passed=True, detail='0 rows...', severity='critical')` - for free, from the auto-generated `__repr__`.

6. **What if I remove `@dataclass`:** The class body (`check_name: str`, `passed: bool`, etc.) would just be bare annotations with no effect on instances - `CheckResult()` would fail with `TypeError: CheckResult() takes no arguments`, since there'd be no generated `__init__` at all. The annotations alone don't create attributes; you'd have to hand-write `__init__` yourself.

7. **Common interview questions:**
   - *"What's the difference between a class-level annotation like `check_name: str` inside a `@dataclass` versus inside a regular class?"* - Inside a regular (non-dataclass) class, `check_name: str` alone does *nothing* at runtime except register a type hint - it does NOT create an instance attribute; you'd still need `self.check_name = check_name` in `__init__`. Inside a `@dataclass`, the decorator specifically scans these annotations to *generate* that `__init__` assignment for you.
   - *"Why is it safe for `severity` to default to the string `\"warning\"` but (as I'll see next) NOT safe for a field to default to `[]`?"* - Strings are immutable; every instance that doesn't override the default shares the same immutable string object, and since strings can't be mutated in place, there's no way for one instance's `severity` to "leak" into another's. Lists ARE mutable, which creates the exact bug I handle in the next class.
   - *"How would you make `severity` only accept `\"warning\"` or `\"critical\"`, enforced at the type level?"* - Great advanced question: `from typing import Literal` then `severity: Literal["warning", "critical"] = "warning"`. Note this still isn't *enforced at runtime* by plain Python - it only helps static type checkers like `mypy` catch mistakes before running the code, unless combined with a validation library like Pydantic.

8. **Alternative code (stricter, using `Enum` for real runtime safety):**
   ```python
   from enum import Enum

   class Severity(str, Enum):
       WARNING = "warning"
       CRITICAL = "critical"

   @dataclass
   class CheckResult:
       check_name: str
       passed: bool
       detail: str
       severity: Severity = Severity.WARNING
   ```
   This makes invalid severities structurally impossible (you can't accidentally typo `"critcal"`), at the cost of slightly more code and one more import. The tradeoff - simplicity vs. strictness - is a legitimate thing to discuss if an interviewer asks "how would you improve this?"

9. **Best practices:** Using `@dataclass` for pure data-holding classes (as opposed to classes with complex behavior/state machines) is widely considered idiomatic modern Python - it's a very safe, standard choice to defend in an interview.

10. **Beginner explanation:** Think of `@dataclass` as a form-generator. You write down what fields a "check result" needs to have (name, pass/fail, detail, severity), and Python automatically builds you the machinery to fill out that form (the constructor) and print it back out nicely - you don't have to hand-write that plumbing yourself.

---

### Lines 26-30 - the `ValidationReport` dataclass, and the mutable-default-value fix

```python
@dataclass
class ValidationReport:
    source_name: str
    row_count: int
    results: list = field(default_factory=list)
```

1. **Original code:** as above.

2. **What this line does:** Declares a second dataclass, `ValidationReport`, which bundles together a source's name, its row count, and a growing list of `CheckResult` objects.

3. **Why I wrote it:** A single `CheckResult` describes one check's outcome. A `ValidationReport` is the *container* that groups all the checks run against one data source (e.g., "everything I checked about `fact_salary_unified.csv`") into one object I can add to, query, and render as a whole.

4. **What happens internally:**
   - `source_name: str`, `row_count: int` - required fields, same mechanism as before.
   - `results: list = field(default_factory=list)` - this is the important, subtle one. You might expect you could just write `results: list = []` (a plain default value, mirroring how `severity: str = "warning"` worked above). **This would be a real, classic Python bug** if you did. Here's why: default *argument* values (and dataclass field defaults work the same way under the hood) are evaluated **once**, at class/function definition time - not once per instance. If the default were `[]`, then *every single `ValidationReport` instance that doesn't explicitly pass `results=`* would share the exact same underlying list object in memory. Appending to one report's `.results` would silently also affect every other report's `.results`, since they're all pointing at the same list.
   - `field(default_factory=list)` is `dataclasses`' specific fix for this: instead of a shared default *value*, you give it a **default factory function** - here, the built-in `list` type itself, which when *called* (`list()`) produces a brand-new, empty list. The dataclass machinery calls `default_factory()` fresh, once per instance, inside the generated `__init__`, guaranteeing every `ValidationReport` gets its own independent list.

5. **Output after execution:** `ValidationReport("fact_salary_unified", 77746)` creates an object with `results` set to a brand-new empty list - a *different* list object than any other `ValidationReport` instance's `results`, even if constructed identically.

6. **What if I wrote `results: list = []` instead:** This is exactly the mutable-default-argument trap. `dataclasses` would actually **refuse to let you do this** - it raises `ValueError: mutable default <class 'list'> for field results is not allowed: use default_factory` at class-definition time, specifically to protect you from this bug. This is worth knowing: dataclasses proactively catches this particular mistake for lists/dicts/sets, unlike plain function default arguments, where Python happily lets you write `def f(x=[]):` and silently hands you the shared-list bug with no warning at all.

7. **Common interview questions:**
   - *"What's the classic 'mutable default argument' bug in Python, and how does `field(default_factory=...)` solve it for dataclasses?"* - This is one of the most commonly asked "gotcha" Python interview questions across the entire industry; being able to explain it precisely (shared object across instances/calls, evaluated once at definition time) is a strong signal.
   - *"What would happen if you tried `results: list = []` directly in this dataclass?"* - `ValueError` at class-definition time (not even at instantiation time) - dataclasses specifically detects and blocks this for known-mutable built-in types.
   - *"Why doesn't this same protection exist for regular function default arguments, like `def f(x=[]):`?"* - Because `dataclass` was specifically designed after this well-known footgun was already a known problem in the language, and added deliberate protection; plain function defaults predate `dataclasses` by decades and Python can't retroactively change that core language behavior without breaking backward compatibility.

8. **Alternative code:**
   ```python
   from dataclasses import dataclass
   from typing import List

   @dataclass
   class ValidationReport:
       source_name: str
       row_count: int
       results: List["CheckResult"] = field(default_factory=list)
   ```
   Using `List["CheckResult"]` (a more precise type hint, with a *forward reference* string since `CheckResult` needs to already be defined - which it is, in this file, since it comes first) instead of the bare `list` used in the actual code. This is a stricter, more IDE/type-checker-friendly version; the project's actual choice of the plain `list` hint is simpler and perfectly functional, just slightly less precise for tooling.

9. **Best practices:** Always use `field(default_factory=...)` for any dataclass field whose default is a mutable type (`list`, `dict`, `set`, or any custom mutable object) - never a bare mutable literal. This is one of the most important dataclass rules to internalize.

10. **Beginner explanation:** Imagine handing out "blank forms" to a group of people, but accidentally handing everyone the *same physical piece of paper* instead of individual copies - if one person writes on it, everyone's "copy" changes, because there was only ever one paper. `field(default_factory=list)` is like saying "photocopy a new blank list for every single person," guaranteeing no one's changes bleed into anyone else's.

---

### Lines 32-33 - the `.add()` method

```python
    def add(self, result: CheckResult):
        self.results.append(result)
```

1. **Original code:** as above.

2. **What this line does:** Defines an *instance method* (a function that lives inside the class and operates on a specific object) that takes one `CheckResult` and appends it to this report's `results` list.

3. **Why I wrote it:** This gives calling code a clean, readable verb - `report.add(check_result)` - instead of reaching directly into the internal list with `report.results.append(check_result)` everywhere it's used. It's a thin wrapper, but it's a meaningful one: if I ever wanted to add logging, deduplication, or validation logic every time a result is added, there's exactly one place to change it.

4. **What happens internally:**
   - `def add(self, result: CheckResult):` - `self` is the conventional first parameter of every instance method in Python, automatically bound to the specific object the method is called on (e.g., in `report.add(x)`, Python internally translates this to `ValidationReport.add(report, x)` - `self` becomes `report`).
   - `self.results.append(result)` - `self.results` accesses this particular instance's list (the one uniquely created via `default_factory=list`, as discussed above). `.append(result)` is the standard Python list method that mutates the list in place, adding `result` as its new last element. No new list is created; the existing list object is modified.

5. **Output after execution:** The `results` list attached to this specific `ValidationReport` instance grows by one element. No return value (`add` returns `None` implicitly, since there's no `return` statement - this is a common, correct pattern for methods whose whole purpose is a side effect, i.e. mutating state, not computing a value).

6. **What if I remove this method:** Calling code (in `01_ingest_raw.py`, e.g., `report.add(check_required_not_null(...))`) would break with `AttributeError: 'ValidationReport' object has no attribute 'add'`. You could work around it by having callers do `report.results.append(...)` directly everywhere, but that leaks the internal implementation detail (that results are stored in a `list` specifically) to every call site.

7. **Common interview questions:**
   - *"What is `self`, and why is it the first parameter of every instance method?"* - A reference to the specific object the method was called on; Python passes it automatically, it's not something the caller supplies explicitly.
   - *"Does `.append()` create a new list or mutate the existing one?"* - Mutates in place; this is a fundamental distinction from operations like `+` concatenation (`old_list + [x]`), which *does* create a new list.
   - *"Why wrap `self.results.append(result)` in a method instead of letting callers mutate `.results` directly?"* - Encapsulation: it hides the internal storage detail, gives you one central place to add future logic (logging, validation, deduplication), and produces more readable call-site code.

8. **Alternative code:**
   ```python
   def add(self, result: CheckResult) -> "ValidationReport":
       self.results.append(result)
       return self   # enables method chaining: report.add(x).add(y).add(z)
   ```
   A "fluent interface" variant that returns `self`, letting callers chain multiple `.add()` calls in one expression. The actual code doesn't do this - a legitimate, simple enhancement to mention if asked "how would you improve this?"

9. **Best practices:** Small, single-purpose wrapper methods like this are a good, idiomatic pattern - they cost almost nothing and pay off the moment you need to add cross-cutting behavior later.

10. **Beginner explanation:** This is like a librarian's "add this book to the shelf" instruction - instead of every visitor reaching behind the desk and shelving their own book (which risks mistakes), everyone hands the book to the librarian, who always shelves it the same correct way.

---

### Lines 35-37 - the `critical_failures` property

```python
    @property
    def critical_failures(self):
        return [r for r in self.results if r.severity == "critical" and not r.passed]
```

1. **Original code:** as above.

2. **What this line does:** Defines a computed attribute - accessed like `report.critical_failures` (no parentheses, even though it's implemented as a method) - that filters `self.results` down to only the checks that are BOTH marked `"critical"` severity AND failed (`passed` is `False`).

3. **Why I wrote it:** Downstream code (e.g., in `02_clean_and_reconcile.py`) needs to answer one specific question: "did any critical check fail? If so, stop the pipeline." Rather than making every caller re-write that filter logic (`[r for r in report.results if ...]`) themselves, I compute it once, here, as a clearly-named, reusable piece of the report's own interface.

4. **What happens internally:**
   - `@property` is a built-in Python decorator that changes how a method is *accessed*. Normally, calling a method requires parentheses: `report.some_method()`. `@property` makes it so the method is accessed like a plain attribute instead: `report.critical_failures`, no parentheses - even though under the hood it's still running a function every time you access it.
   - `[r for r in self.results if r.severity == "critical" and not r.passed]` - a **list comprehension**, Python's compact syntax for "build a new list by iterating over an existing iterable and optionally filtering." Read left to right in words: "give me `r`, for each `r` in `self.results`, but only if `r.severity == \"critical\"` AND `not r.passed`."
   - `r.severity == "critical"` - accesses the `severity` attribute of each individual `CheckResult` object in the list, comparing it to the literal string `"critical"`.
   - `not r.passed` - `r.passed` is a boolean (`True`/`False`); `not` flips it, so this is `True` exactly when the check *failed*.
   - `and` - both conditions must be true for a given `r` to be included in the output list - this is short-circuit evaluation: if `r.severity == "critical"` is `False`, Python doesn't even bother evaluating `not r.passed` for that item, since the `and` can't become `True` either way.

5. **Output after execution:** Accessing `report.critical_failures` returns a brand-new list every single time it's accessed (this is worth noting: it's re-computed on every access, not cached - more on that tradeoff below), containing only the `CheckResult` objects that are both critical and failing. If none exist, it returns an empty list `[]`.

6. **What if I remove `@property` but kept the rest identically indented as a method:** Callers would need to call it as `report.critical_failures()` (with parentheses) instead of `report.critical_failures` - this is purely a *calling convention* difference, not a functional one; both would compute the same filtered list. The actual code in this project calls it without parentheses (e.g., in `02_clean_and_reconcile.py`: `if report.critical_failures:`), so removing `@property` would break every one of those call sites with a `TypeError` (since you'd be treating a bound method object as a boolean, which is always truthy, rather than calling it) - actually more precisely, `if report.critical_failures:` without `@property` would check "is this method object truthy" - and a method object is *always* truthy, so the `if` would ALWAYS execute regardless of whether there are real critical failures - a serious, silent logic bug, not just a syntax error. This is a great, concrete illustration of why the decorator matters here, not just stylistically.

7. **Common interview questions:**
   - *"What does `@property` change about how a method is called?"* - Removes the need for parentheses at the call site; it's accessed like a plain attribute.
   - *"Is `critical_failures` cached, or recomputed every time it's accessed?"* - Recomputed every time (a plain `@property`, unlike `@functools.cached_property`, does not cache); if `self.results` changes between two accesses, `critical_failures` reflects the new state both times, correctly.
   - *"Trace through, precisely, what would break if `@property` were removed but the code that CALLS `report.critical_failures` (without parentheses) stayed the same."* - As explained above: a silent logic bug where the `if` condition is always truthy, since you'd be checking the truthiness of a bound method object rather than the actual filtered list - this is a subtle, dangerous bug precisely because it doesn't raise an error; it just silently always evaluates as "yes, there are critical failures," even when there aren't any.

8. **Alternative code (using `functools.cached_property` for a report that won't change after construction):**
   ```python
   from functools import cached_property

   @cached_property
   def critical_failures(self):
       return [r for r in self.results if r.severity == "critical" and not r.passed]
   ```
   This computes the filtered list once, on first access, and caches it - subsequent accesses return the cached list without re-filtering. This would be a **behavior change**, not just an optimization, if `self.results` is still being mutated via `.add()` after the first access to `critical_failures` - the cached version would go stale and miss newly-added critical failures. Given this project calls `.add()` in a loop and only checks `critical_failures` *after* all checks are added, `cached_property` would actually be safe and slightly more efficient here - a legitimate "how would you optimize this?" answer, with the important caveat correctly stated.

9. **Best practices:** Use `@property` for computed values that are cheap to calculate and conceptually feel like attributes (not actions) - `report.critical_failures` reads naturally as "a thing the report *has*," not "a thing the report *does*," which is exactly the signal `@property` is meant to convey to readers.

10. **Beginner explanation:** Normally, "doing something" in Python means calling a function with parentheses, like `pushButton()`. `@property` lets you make something *look* like a simple fact you're reading off the object (`report.critical_failures`, no parentheses, like reading `report.row_count`), even though behind the scenes Python is still quietly running a small calculation every time you ask for it.

---

### Lines 39-45 - the `to_markdown()` method

```python
    def to_markdown(self) -> str:
        lines = [f"# Data Quality Report - {self.source_name}",
                 f"Row count: {self.row_count}", ""]
        for r in self.results:
            status = "PASS" if r.passed else "FAIL"
            lines.append(f"- [{status}] ({r.severity}) **{r.check_name}** - {r.detail}")
        return "\n".join(lines)
```

1. **Original code:** as above.

2. **What this line does:** Builds and returns a complete, human-readable Markdown-formatted string summarizing this entire validation report - a title, the row count, and one bullet point per check result.

3. **Why I wrote it:** The project needs an actual, persistable artifact - a `.md` file written to `data/quality_reports/` - that a human (or a hiring manager reviewing the GitHub repo) can open and read directly, without running any code. This method is what produces that artifact's exact text content.

4. **What happens internally:**
   - `def to_markdown(self) -> str:` - an instance method, type-hinted to return a `str`.
   - `lines = [f"# Data Quality Report - {self.source_name}", f"Row count: {self.row_count}", ""]` - initializes a Python list of 3 strings: an f-string producing a Markdown H1 header (`#` at the start of a line is Markdown's heading syntax) with the source name interpolated in, a second line showing the row count, and a third element that's just an empty string `""` - this becomes a blank line once everything is joined, giving visual spacing between the header block and the checklist that follows.
   - `for r in self.results:` - a standard `for` loop iterating over every `CheckResult` object currently stored in this report.
   - `status = "PASS" if r.passed else "FAIL"` - a **conditional expression** (sometimes called a "ternary operator," though Python doesn't use that exact term officially). Read as: "evaluate `r.passed`; if it's truthy, `status` becomes the string `"PASS"`, otherwise it becomes `"FAIL"`." This is a one-line equivalent of a 4-line `if/else` block.
   - `lines.append(f"- [{status}] ({r.severity}) **{r.check_name}** - {r.detail}")` - builds one Markdown bullet line per check, using `- ` (Markdown's unordered-list bullet syntax), `**check_name**` (Markdown's bold syntax, double-asterisks), and interpolates all 4 fields of the `CheckResult` into a single formatted line. This new line is appended to the growing `lines` list.
   - `return "\n".join(lines)` - `"\n".join(iterable)` is a string method (called on the *separator* string, `"\n"` here, meaning "newline character") that concatenates every element of `lines` together, inserting a newline between each pair. The result is one single large string, correctly line-broken, ready to be written directly to a `.md` file or printed to the console.

5. **Output after execution:** Given a report with `source_name="fact_salary_unified"`, `row_count=77746`, and 2 results (one passing, one failing critical), the returned string looks like:
   ```
   # Data Quality Report - fact_salary_unified
   Row count: 77746

   - [PASS] (warning) **no_exact_duplicates** - 0 duplicate rows on ['record_id']
   - [FAIL] (critical) **required_fields_not_null** - Null counts: {'job_title_raw': 34}
   ```

6. **What if I remove this method:** The calling scripts (which do `(QUALITY_DIR / f"{name}_profile.md").write_text(report.to_markdown())`) would crash with `AttributeError`. More broadly, the project would lose its entire mechanism for persisting human-readable quality reports to disk - the `data/quality_reports/` folder's `.md` files simply wouldn't be generatable.

7. **Common interview questions:**
   - *"What does `\"\\n\".join(lines)` do, and why is it generally preferred over building a string with repeated `+=` concatenation in a loop?"* - `.join()` builds the final string in one efficient pass; repeated `+=` string concatenation inside a loop is a well-known Python anti-pattern because strings are immutable, so `+=` on a string actually creates a brand-new string object on *every* iteration, copying all the previous content each time - this becomes O(n²) for `n` concatenations, whereas `.join()` on a pre-built list is O(n).
   - *"What's a conditional expression (`x if cond else y`), and when would you prefer it over a full `if/else` block?"* - It's a compact, single-line way to pick between two values based on a condition; prefer it for simple value selection (like `status` here), but an interviewer might push back and ask when you'd AVOID it - answer: when either branch involves more than a simple expression, or when using it would hurt readability by cramming too much logic onto one line.
   - *"Why does the method return a string instead of writing directly to a file itself?"* - Separation of concerns: `to_markdown()`'s only job is to *produce* the text; deciding *where* that text goes (which file, or the console, or a test assertion) is left to the caller. This makes the method more reusable and easier to unit-test (you can assert on the returned string without touching the filesystem at all).

8. **Alternative code (using an f-string with embedded newlines instead of a list + join):**
   ```python
   def to_markdown(self) -> str:
       header = f"# Data Quality Report - {self.source_name}\nRow count: {self.row_count}\n\n"
       body = "\n".join(
           f"- [{'PASS' if r.passed else 'FAIL'}] ({r.severity}) **{r.check_name}** - {r.detail}"
           for r in self.results
       )
       return header + body
   ```
   Functionally equivalent, using a generator expression instead of a `for` loop with `.append()`. More compact, arguably less readable to a beginner - a legitimate stylistic alternative, not a functional improvement.

9. **Best practices:** Building strings via a list + single `.join()` at the end (rather than repeated concatenation) is the standard, correct idiom in Python for anything beyond a couple of pieces - this file follows that practice correctly.

10. **Beginner explanation:** This method is like a report-writing assistant: it takes all the individual check results you've collected and neatly types them up into one readable document, formatted with headers and bullet points, ready to hand to someone (or save to a file) - instead of leaving you to manually format every line yourself.

---

### Lines 48-53 - `check_no_negative_salary()`

```python
def check_no_negative_salary(df: pd.DataFrame, col: str) -> CheckResult:
    n_bad = (df[col] < 0).sum()
    return CheckResult(
        "no_negative_salary", n_bad == 0,
        f"{n_bad} rows with negative {col}", severity="critical",
    )
```

1. **Original code:** as above.

2. **What this line does:** A standalone (module-level, not inside any class) function that checks whether any row in the given DataFrame column has a negative value, and packages the answer into a `CheckResult`.

3. **Why I wrote it:** A negative salary is logically impossible - it would indicate a serious upstream data corruption issue (e.g., a sign error during currency conversion), not a normal edge case. This is exactly why it's marked `severity="critical"` - unlike most other checks in this file, a negative salary should halt the pipeline, not just be noted.

4. **What happens internally (this is where pandas specifically comes in - see Step 5 below for deeper pandas concepts):**
   - `df[col]` - selects a single column from the DataFrame by name, returning a `pandas.Series` (a 1-dimensional labeled array - think of it as one column's worth of values, each tagged with the DataFrame's row index).
   - `df[col] < 0` - a **vectorized comparison**. This does NOT loop through each value in Python; pandas (built on NumPy) performs this comparison across the entire column in one fast, compiled operation, producing a new `Series` of the same length, filled with `True`/`False` values - one per row, `True` wherever that row's value is less than 0.
   - `.sum()` - called on a boolean Series, `.sum()` takes advantage of the fact that in Python (and pandas), `True` behaves as `1` and `False` as `0` when summed numerically. So `.sum()` on a boolean Series effectively **counts how many `True` values there are** - i.e., counts how many rows have a negative value in this column.
   - `n_bad` ends up holding a NumPy integer (e.g., `numpy.int64`) representing that count - NOT a plain Python `int` (a subtlety worth knowing, discussed more below).
   - `CheckResult("no_negative_salary", n_bad == 0, f"{n_bad} rows with negative {col}", severity="critical")` - constructs and returns a `CheckResult`. `n_bad == 0` evaluates to a Python/NumPy boolean - `True` if zero rows were negative (check passes), `False` otherwise. The f-string interpolates the count and column name into a readable detail message.

5. **Output after execution:** If, say, 0 rows have negative salaries, this returns `CheckResult(check_name='no_negative_salary', passed=True, detail='0 rows with negative salary_usd', severity='critical')`.

6. **What if I remove this function:** `02_clean_and_reconcile.py`'s `validate_staging()` function (which calls `check_no_negative_salary(df, "salary_usd")`) would crash with `NameError`. More importantly, the pipeline would lose its one explicit guard against a a serious class of data corruption.

7. **Common interview questions:**
   - *"Why does `.sum()` work to count `True` values in a boolean Series - what's actually happening under the hood?"* - Booleans are a subtype of integers in Python (and NumPy mirrors this): `True == 1` and `False == 0` evaluate to `True`. Summing a sequence of booleans is therefore equivalent to counting how many are `True`.
   - *"Is `df[col] < 0` a Python-level loop, or something faster?"* - It's vectorized: implemented in NumPy's compiled C code under the hood, operating on the whole column in one call rather than iterating row-by-row in Python - this is *the* core reason pandas is fast for this kind of operation, and a important performance concept to be able to explain.
   - *"What type is `n_bad`, exactly - a plain Python `int`?"* - No - it's typically a `numpy.int64` (or similar NumPy scalar type), not a builtin Python `int`. This usually doesn't matter for everyday code (it behaves like an int in almost all contexts, including the `f"{n_bad} rows..."` formatting and the `== 0` comparison used here), but it's a real, sometimes-surprising detail - e.g., `type(n_bad)` would NOT be `<class 'int'>`.

8. **Alternative code:**
   ```python
   def check_no_negative_salary(df: pd.DataFrame, col: str) -> CheckResult:
       n_bad = int((df[col] < 0).sum())  # explicit cast to plain Python int
       ...
   ```
   Wrapping in `int(...)` explicitly converts the NumPy scalar to a plain Python int - slightly more "correct" for code that might later serialize this value to JSON (some JSON encoders choke on raw NumPy types without a custom encoder) - a legitimate, minor robustness improvement.

9. **Best practices:** Prefer vectorized boolean-mask-plus-`.sum()` patterns over explicit Python loops (`for row in df.itertuples(): if row.salary_usd < 0: ...`) whenever working with pandas - this is the single most important pandas performance habit to demonstrate fluency in.

10. **Beginner explanation:** Imagine handing pandas a whole spreadsheet column and asking "mark every cell that's below zero with a checkmark, all at once" (not one cell at a time) - then counting the checkmarks. That's what `(df[col] < 0).sum()` does, in one very fast step.

---

### Lines 56-61 - `check_salary_range()`

```python
def check_salary_range(df: pd.DataFrame, col: str, low=1000, high=2_000_000) -> CheckResult:
    n_bad = ((df[col] < low) | (df[col] > high)).sum()
    return CheckResult(
        "salary_within_plausible_range", n_bad == 0,
        f"{n_bad} rows outside [{low}, {high}] {col} - flagged as outliers, not dropped",
    )
```

This function follows the exact same core pattern as the one above - vectorized boolean comparison, `.sum()` to count, package into a `CheckResult` - so rather than re-explaining that mechanism, here's what's specifically **different and new** in this one:

1. **Default parameter values:** `low=1000, high=2_000_000` - these are ordinary Python default arguments (not dataclass fields this time - this is a plain function, so the earlier mutable-default-value concern doesn't apply here, since `1000` and `2_000_000` are immutable integers, perfectly safe as defaults). Callers can override them (`check_salary_range(df, "salary_usd", low=500, high=5_000_000)`) or accept the defaults by just calling `check_salary_range(df, "salary_usd")`.

2. **The underscore in `2_000_000`:** This is Python's **numeric literal underscore syntax** (since Python 3.6), purely a readability aid for humans - `2_000_000` and `2000000` are the exact same integer value at runtime; the underscores are stripped during parsing and have zero effect on the program's behavior. This is worth knowing cold, since it can look unfamiliar if you haven't seen it before.

3. **The `|` operator (bitwise OR, used here as logical OR on boolean Series):** `(df[col] < low) | (df[col] > high)` - note this uses `|` (a single pipe, bitwise OR), **not** the Python keyword `or`. This is a critical, very commonly-tested pandas gotcha: Python's `and`/`or` keywords don't work element-wise on pandas Series (attempting `(df[col] < low) or (df[col] > high)` raises `ValueError: The truth value of a Series is ambiguous`, since Python's `or` expects a single boolean, not an entire column of them). Pandas overloads the bitwise operators (`&` for AND, `|` for OR, `~` for NOT) specifically to provide element-wise boolean logic instead. **The parentheses around each comparison are mandatory** here too - due to Python's operator precedence rules, `|` binds tighter than `<`/`>`, so without the parentheses, `df[col] < low | df[col] > high` would be parsed incorrectly and either raise an error or silently produce wrong results.

4. **No explicit `severity=` argument:** Unlike `check_no_negative_salary`, this call to `CheckResult(...)` omits `severity=` entirely - meaning it falls back to the dataclass's default, `"warning"`. This is a deliberate business decision, not an oversight: an out-of-plausible-range salary is worth flagging for review, but (per the project's stated "flag outliers, never delete them" philosophy, echoed right in this check's own detail message) it should NOT halt the pipeline the way a structurally-impossible negative salary should.

**Interview questions specific to this function:**
- *"Why must you use `|` instead of `or` when combining two pandas boolean Series conditions?"* - `or`/`and` are Python keywords requiring a single unambiguous boolean value; a Series of many booleans can't collapse to one truth value implicitly, so pandas overloads `|`/`&`/`~` (borrowed from bitwise operators) to work element-wise instead.
- *"Why are the parentheses around `(df[col] < low)` and `(df[col] > high)` required here?"* - Operator precedence: `|` binds more tightly than comparison operators in Python, so omitting parentheses would misparse the expression.
- *"Why does this check default to `\"warning\"` severity while `check_no_negative_salary` explicitly sets `\"critical\"`?"* - A deliberate, defensible business judgment: negative salaries are impossible and indicate corruption; unusually high/low-but-technically-possible salaries are legitimate data worth flagging but not blocking on - a good example of encoding a *business decision*, not just a technical one, directly into code.

---

### Lines 64-70 - `check_required_not_null()`

```python
def check_required_not_null(df: pd.DataFrame, cols: list) -> CheckResult:
    null_counts = {c: int(df[c].isnull().sum()) for c in cols}
    n_bad = sum(null_counts.values())
    return CheckResult(
        "required_fields_not_null", n_bad == 0,
        f"Null counts: {null_counts}", severity="critical" if n_bad > 0 else "warning",
    )
```

Here's what's new in this one:

1. **A dictionary comprehension:** `{c: int(df[c].isnull().sum()) for c in cols}` - similar in spirit to the list comprehensions I've seen, but building a *dictionary* instead of a list: for each column name `c` in the input `cols` list, compute a key-value pair where the key is the column name and the value is its null count. `{key_expr: value_expr for item in iterable}` is the general dict comprehension syntax.

2. **`.isnull()`:** A pandas Series method that returns a new boolean Series - `True` wherever the original value is missing (`NaN`, `None`, or pandas' `NaT` for missing dates), `False` elsewhere. Chained with `.sum()` (same "count the Trues" trick as before), `df[c].isnull().sum()` counts how many missing values exist in column `c`.

3. **The nested `int(...)` cast:** Unlike the earlier two functions, this one explicitly wraps each count in `int(...)`, converting from NumPy's `int64` to a plain Python `int`. This matters here specifically because `null_counts` (a *dictionary*) later gets embedded directly into an f-string (`f"Null counts: {null_counts}"`) - and while both `numpy.int64` and plain `int` render identically when printed inside an f-string, having plain Python ints in the dict makes it safely JSON-serializable later if anyone wanted to persist this structured data (e.g., feed it into the Power BI Data Quality dashboard programmatically) - NumPy types can cause `TypeError: Object of type int64 is not JSON serializable` in `json.dumps()` without this cast.

4. **`sum(null_counts.values())`:** This is the **built-in Python `sum()`** function (not a pandas method) applied to `.values()` - a view of just the dictionary's values (discarding the keys). This adds up all the individual per-column null counts into one grand total across all required columns.

5. **Dynamic severity based on a computed condition:** `severity="critical" if n_bad > 0 else "warning"` - unlike the previous two functions (which hardcoded a fixed severity), this one computes severity *conditionally*: if ANY required field has ANY missing value, treat the whole check as critical; otherwise mark it (uselessly, since it passed) as warning. This reflects a real business rule: a a required field being null (as opposed to a known-optional one) is bad enough to block the pipeline.

**Interview questions specific to this function:**
- *"What's the difference between `.isnull()` and `.isna()` in pandas?"* - They're exact aliases for each other - functionally identical, `isnull()` exists for historical/compatibility reasons (mirroring R's terminology), `isna()` is the more consistently-named modern alternative; either is correct.
- *"Walk through what a dictionary comprehension does, using `null_counts` as the example."* - Iterates `cols`, and for each column name builds a `{column_name: null_count}` entry, assembling one dictionary covering every column in one expression.
- *"Why is severity computed dynamically here, but hardcoded in the two functions before it?"* - Because "is this bad" depends on the check's *outcome* here (any nulls in a required field = bad), whereas negative-salary and range checks have a severity that's a fixed property of the *rule itself*, independent of what the data happens to show.

---

### Lines 73-78 - `check_valid_categorical()`

```python
def check_valid_categorical(df: pd.DataFrame, col: str, allowed: set) -> CheckResult:
    bad_values = set(df[col].dropna().unique()) - allowed
    return CheckResult(
        f"valid_categorical_{col}", len(bad_values) == 0,
        f"Unexpected values: {bad_values}" if bad_values else "All values in allowed set",
    )
```

What's new here:

1. **`.dropna()`:** A pandas Series method that returns a new Series with all missing (`NaN`/`None`) values removed. I call this *before* `.unique()` specifically because I don't want a `NaN` showing up as a spurious "unexpected value" in the comparison that follows - missing values are handled by a *different* check (`check_required_not_null`), so this check's job is narrowly scoped to "of the values that ARE present, are they all from the allowed set?"

2. **`.unique()`:** Returns a NumPy array containing each distinct value in the Series exactly once (order of first appearance, not sorted).

3. **`set(...)`:** Wraps that NumPy array in a Python `set` - an unordered collection with no duplicates (which `.unique()` already guarantees, so this conversion is really about gaining access to *set arithmetic operations* next, not about further deduplication).

4. **Set subtraction: `set(...) - allowed`:** This is Python's set-difference operator. `A - B` produces a new set containing every element that's in `A` but NOT in `B`. Here: "every value actually observed in this column, that is NOT in the caller-provided `allowed` set." If every observed value is allowed, this difference is the empty set `set()`.

5. **Dynamic-name check:** `f"valid_categorical_{col}"` - unlike every previous function (which used a fixed, hardcoded string for `check_name`), this one builds the check's name dynamically from the column being checked - so calling this function against `remote_status` produces a check named `"valid_categorical_remote_status"`, and against `company_size` produces `"valid_categorical_company_size"`. This matters because this single function might be called multiple times (once per categorical column), and each call needs a distinguishable name in the resulting report - otherwise every call would produce a result named identically, making the report ambiguous about which column failed.

6. **Conditional expression choosing between two DIFFERENT detail message shapes:** `f"Unexpected values: {bad_values}" if bad_values else "All values in allowed set"` - note this isn't just plugging different values into the same template; it's choosing between two entirely different sentences depending on whether `bad_values` is empty. `if bad_values` here relies on Python's **truthiness** rules for sets: a non-empty set is truthy, an empty set (`set()`) is falsy - so this reads as "if there are any bad values, report them explicitly; otherwise, say everything's fine."

**Interview questions specific to this function:**
- *"Why call `.dropna()` before `.unique()` here, rather than after?"* - To exclude `NaN` from being treated as an 'unexpected categorical value' - missing-value handling is a separate, dedicated check elsewhere; this check should only judge the values that are actually present.
- *"What does `set_a - set_b` compute in Python?"* - Every element in `set_a` that is NOT also in `set_b` - set difference, one of several set operations Python supports natively (also `|` union, `&` intersection, `^` symmetric difference).
- *"Why is `check_name` built dynamically here (`f\"valid_categorical_{col}\"`) instead of hardcoded like the earlier checks?"* - Because this function is designed to be called multiple times against different columns, and each invocation needs a distinguishable name in the aggregated report - a hardcoded name would make every call indistinguishable in the output.

---

### Lines 81-86 - `check_duplicates()`

```python
def check_duplicates(df: pd.DataFrame, subset: list) -> CheckResult:
    n_dupes = df.duplicated(subset=subset).sum()
    return CheckResult(
        "no_exact_duplicates", n_dupes == 0,
        f"{n_dupes} duplicate rows on {subset}",
    )
```

The last function, and the simplest to add on top of what I've already covered:

1. **`df.duplicated(subset=subset)`:** A DataFrame-level (not Series-level) method that scans row by row and returns a boolean Series - `True` for every row that is a duplicate of some *earlier* row, considering only the columns listed in `subset`. Critically: **the first occurrence of a repeated combination is marked `False`** (not a duplicate - it's the "original"); only the 2nd, 3rd, etc. occurrences of the same combination are marked `True`. This is exactly why this check correctly counts "how many EXTRA duplicate rows exist" rather than "how many rows are involved in a duplicate group at all" - a subtle but important distinction (e.g., if a business key appears 3 times, `.duplicated()` marks 2 of them `True`, not all 3).

2. **`subset` as a parameter:** Unlike the earlier checks (which typically look at one column), duplication is inherently a *multi-column* concept - two rows are only "duplicates of each other" with respect to some chosen set of columns (the "business key"). This is why `subset` is typed as a `list`, and why the calling code (in `01_ingest_raw.py`) passes something like `subset=["job_title_raw", "country", "city", "experience_level", "work_year", "salary_usd", "data_source"]`.

3. **Same `.sum()` counting trick** as every earlier check - counting `True` values in the boolean output of `.duplicated()`.

**Interview questions specific to this function:**
- *"If a business key appears 3 times in the data, how many rows does `.duplicated()` mark as `True`?"* - 2 (the first occurrence is the "original," not counted as a duplicate; only the subsequent repeats are).
- *"Why does `check_duplicates` take a list of columns (`subset`) while most of the other checks operate on a single column?"* - Duplication is inherently defined relative to a chosen set of columns (the business key) - two rows can be "the same" on some columns and different on others; there's no meaningful single-column notion of "duplicate" the way there is for, say, "negative salary."

---

## STEP 4 - Every function/method, summarized

| Name | Type | Purpose | Time Complexity |
|---|---|---|---|
| `CheckResult` | dataclass | Holds one check's outcome | O(1) construction |
| `ValidationReport` | dataclass | Holds all checks for one data source | O(1) construction |
| `.add()` | instance method | Append a `CheckResult` to the report | O(1) amortized (list append) |
| `.critical_failures` | property | Filter to failed critical checks | O(n) where n = number of results |
| `.to_markdown()` | instance method | Render the whole report as Markdown text | O(n) where n = number of results |
| `check_no_negative_salary()` | function | Flag negative values (critical) | O(n) where n = row count |
| `check_salary_range()` | function | Flag implausible values (warning) | O(n) |
| `check_required_not_null()` | function | Flag missing required fields (dynamic severity) | O(n × m), n=rows, m=len(cols) |
| `check_valid_categorical()` | function | Flag unexpected category values | O(n) for `.unique()`, plus O(k) set difference, k=distinct values |
| `check_duplicates()` | function | Flag duplicate rows on a business key | O(n) |

**Space complexity across the file:** Every check function is O(n) or O(k) space at most (proportional to the DataFrame's row count or the number of distinct categories) - nothing here holds more than one full pass of data in memory at a time, which is appropriate for a dataset this size (tens of thousands of rows, not billions).

---

## STEP 5 - Pandas concepts used in this file, from beginner level

Since this file is a pandas-heavy, here's every pandas concept it touches, explained from the ground up:

- **DataFrame vs. Series:** A `DataFrame` is a 2D table (rows and columns, like a spreadsheet). A `Series` is a single column (or row) of that table - 1-dimensional, with each value tagged by an index. `df[col]` always returns a `Series`.
- **Index:** Every `Series`/`DataFrame` has a row index (by default, `0, 1, 2, ...`), used internally to align operations. Not directly manipulated in this file, but it's what makes `.duplicated()` and boolean masking work correctly under the hood.
- **Vectorization:** Performing an operation across an entire column at once (`df[col] < 0`), rather than looping row-by-row in Python - dramatically faster because the actual work happens in compiled C/NumPy code, not the Python interpreter.
- **Filtering / Boolean masking:** Building a Series of `True`/`False` values (a "mask") via a comparison, then using it - here, primarily by summing it to count matches, though the more common use elsewhere in this project is `df[mask]` to actually select the matching rows.
- **Aggregation:** `.sum()` is the aggregation method used throughout this file - collapsing many values down to one number.
- **Missing values:** Represented as `NaN` (for numeric columns) - `.isnull()`/`.isna()` detect them, `.dropna()` removes them.
- **`.unique()` and `.duplicated()`:** Two different but related tools - `.unique()` tells you *what* distinct values exist; `.duplicated()` tells you *which rows* repeat an earlier combination.
- **Performance note relevant to this file:** All operations here are single-pass, vectorized, and scale linearly with row count - appropriate and efficient for this project's ~71K-77K row datasets; nothing here would need rethinking until you're dealing with data too large to fit in memory (at which point you'd look at chunked processing or a tool like `polars`/Dask/Spark instead).

---

## STEPS 6-9 - not applicable to this file

No SQL, no scikit-learn/ML, no PostgreSQL-specific code, and no Streamlit code appear in this file - explicitly noted rather than silently skipped.

---

## STEP 10 - Summary, diagram, and interview prep

**Summary:** `validation.py` defines a lightweight, reusable data-quality framework: two dataclasses (`CheckResult` for one check's outcome, `ValidationReport` for a collection of them with a `.critical_failures` filter and `.to_markdown()` renderer) plus five standalone check functions covering negative values, plausible ranges, required fields, valid categories, and duplicates - all built on vectorized pandas operations.

**Flow diagram (how a calling script uses this file):**
```
       report = ValidationReport(source_name="stg_salary_fact", row_count=len(df))
                              │
                              ▼
     report.add(check_no_negative_salary(df, "salary_usd"))
     report.add(check_salary_range(df, "salary_usd"))
     report.add(check_required_not_null(df, [...]))
     report.add(check_valid_categorical(df, "remote_status", {...}))
                              │
                              ▼
             if report.critical_failures:
                  raise SystemExit(1)   ← pipeline halts
                              │  else
                              ▼
     (QUALITY_DIR / "....md").write_text(report.to_markdown())
```

**Real industry usage:** This is a simplified, hand-rolled version of what tools like **Great Expectations**, **dbt tests**, or **Soda** do at much larger scale in production data platforms - knowing both "I can build this from scratch with dataclasses and pandas" AND "I know the names of the production-grade tools that do this at scale" is a strong combination to bring to an interview.

**Interview explanation (30-second version):** *"This module centralizes data-quality rules as small, composable functions that each return a structured `CheckResult` - pass/fail, severity, and a human-readable detail. A `ValidationReport` collects these, exposes a `.critical_failures` property so the pipeline can decide whether to halt, and a `.to_markdown()` method so the results become an actual auditable artifact on disk, not just console output that disappears."*

---

## Interview questions - answer these, your mentor will correct you

**Beginner (5):**
1. What three things does `@dataclass` generate automatically?
2. What does `.sum()` do when called on a boolean pandas Series?
3. What's the difference between `.isnull()` and `.isna()`?
4. What does `field(default_factory=list)` do, and why not just write `results: list = []`?
5. What does `set_a - set_b` compute in Python?

**Intermediate (5):**
6. Why must you use `|` instead of `or` when combining two pandas boolean conditions?
7. What would happen, precisely, if `@property` were removed from `critical_failures` but the calling code (`if report.critical_failures:`) stayed the same?
8. Why does `check_valid_categorical` call `.dropna()` before `.unique()`?
9. Why is `check_name` built dynamically (`f"valid_categorical_{col}"`) in one function but hardcoded in the others?
10. What type is the result of `(df[col] < 0).sum()` - a plain Python `int`, or something else?

**Advanced (5):**
11. Explain, precisely, why `results: list = []` is disallowed by `dataclasses` but `def f(x=[]):` is silently allowed by plain Python functions - even though both are the "same" mutable-default bug.
12. What's the time and space complexity of `check_duplicates()`, in terms of the DataFrame's row count?
13. If a business key value appears 4 times in a DataFrame, how many rows does `.duplicated(subset=[...])` mark `True`? Why not 4?
14. Why is `typing.Callable` imported but never used in this file, and what tool would catch that automatically?
15. Explain the tradeoff of converting `@property critical_failures` to `@functools.cached_property` in this specific project's usage pattern.

**Coding question:**
16. Without looking at the file, write a new check function, `check_positive_headcount(df, col)`, that flags any row where a headcount/count column is less than or equal to zero, following the exact same style and severity conventions as the existing checks.

**Scenario-based question:**
17. You're validating a new data source and discover `report.critical_failures` always returns an empty list, even though you can see failing critical checks when you print `report.results` directly. What are 2 different bugs that could cause this, and how would you debug each?

Take your time - answer as many as you'd like, in any order.
