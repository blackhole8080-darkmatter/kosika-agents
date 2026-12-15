"""Small model first: a Kosika program in a reply must check before it is passed on.

The router asks the models on this computer first for easy steps. A 3B model
often writes a Kosika program that means the right thing but will not check
(a `return` at the end of a workflow, `let` and `for` inside one). Until now
the router passed such a reply on, because it only looked at the reply's form.

This gate looks inside. When a reply carries a whole Kosika program in a
```kosika block (one with a `workflow` or a `fn`), it is checked with Kosika's
own Go engine:

* it checks: the reply passes, as before;
* it does not, but Kosika can mend its shape (kosika/shape_fix.py, in the
  Kosika checkout beside kosika-agents) and the mended program checks: the
  reply passes with the mended program in place of the model's, and says so;
* neither: the reply is a problem, so the router asks the next model on the
  route. Only a failed check moves a request up to a bigger model.

If every model's program fails its check, the router still hands back the
first such reply rather than nothing (learning_router.py), so an asker's own
repair loop can work from it. Edits (FIND/REPLACE pieces) and fragments are
never checked: only a block that is a whole program.

Set KOSIKA_ROUTER_CHECK=0 to turn the gate off.
"""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

_BLOCK = re.compile(r"```kosika[^\n]*\n(.*?)```", re.S)
_WHOLE = re.compile(r"(?m)^\s*(workflow|fn)\s+\w+")
_OPEN = re.compile(r"```kosika[^\n]*\n")


@dataclass(frozen=True)
class Gate:
    ok: bool
    text: str
    why: str = ""
    mended: tuple[str, ...] = ()


def enabled() -> bool:
    return os.environ.get("KOSIKA_ROUTER_CHECK", "1") != "0"


def programs(text: str) -> list[str]:
    """The whole Kosika programs in a reply: fenced kosika blocks with a
    workflow or fn of their own."""
    return [block for block in _BLOCK.findall(text) if _WHOLE.search(block)]


def cut_off(text: str) -> bool:
    """A ```kosika fence opened and never closed: the model ran out of
    tokens partway through its program. Such a reply has no whole program
    to check, so it must not pass as if it had none."""
    rest = _BLOCK.sub("", text)
    return bool(_OPEN.search(rest))


def engine_check(engine: Path) -> Callable[[str], str | None]:
    """A checker running `kosika-native check`: None when the program checks,
    else the engine's first line about what is wrong."""

    def check(source: str) -> str | None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "main.kos"
            path.write_text(source, encoding="utf-8")
            ran = subprocess.run(
                [str(engine), "check", str(path)],
                capture_output=True, text=True, timeout=30, cwd=folder,
            )
        if ran.returncode == 0:
            return None
        said = (ran.stdout + ran.stderr).strip().splitlines()
        return (said[0] if said else f"check exited {ran.returncode}").replace(str(path), "main.kos")

    return check


def load_mend(kosika_home: Path) -> Callable[[str], tuple[str, tuple[str, ...]]] | None:
    """Kosika's shape mender from the Kosika checkout, or None if it has none."""
    path = kosika_home / "kosika" / "shape_fix.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location("kosika_shape_fix", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)

    def mend(source: str) -> tuple[str, tuple[str, ...]]:
        found = module.mend(source)
        return found.source, tuple(found.fixes)

    return mend


def gate(
    text: str,
    check: Callable[[str], str | None],
    mend: Callable[[str], tuple[str, tuple[str, ...]]] | None = None,
) -> Gate:
    """Check every whole program in a reply; mend what can be mended."""
    if cut_off(text):
        return Gate(False, text, "Kosika program is cut off: its ```kosika block never closes (out of tokens?)")
    out = text
    fixes: list[str] = []
    for program in programs(text):
        wrong = check(program)
        if wrong is None:
            continue
        if mend is not None:
            mended, done = mend(program)
            if done and check(mended) is None:
                out = out.replace(program, mended if mended.endswith("\n") else mended + "\n", 1)
                fixes.extend(done)
                continue
        return Gate(False, text, "Kosika program does not check: " + wrong[:300])
    return Gate(True, out, "", tuple(fixes))
