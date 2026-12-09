---
name: coder
description: Changes a small project: shows every file it will touch, then runs the tests and reports.
---
# Coder

## What it does
It looks, plans (every file with its whole new text), asks for your yes once, writes, runs the tests and tells you what happened. Say fix after a failing run to try again. Kosika files are checked and their tests run before anything reaches you.

## Use it when
You want a small change in a Python, Kosika, JavaScript or TypeScript project, with you approving the plan.

## What it may touch
Works in a copy of your project (--in-session). Nothing reaches your real folder until you tick the files in the Session tab. It starts only python and node, and needs --allow-shell for that.

## Limits
Small tasks. Needs a model (qwen2.5:7b local in the header). A large project's whole test suite may take minutes, so only the new tests are run. A project that tests with a build step is not served yet.

## Example
Command: `kosika studio FOLDER --model qwen2.5:7b --model-protocol ollama --allow-folder YOUR_PROJECT --allow-shell --in-session`
Input: typed in Studio: add a function double(n) to calc.py with a test
Expected: A plan listing calc.py and its test file. After yes, the files are written in the session copy, pytest is run, and the result is told.

## Test
1. Structure test. 2. kosika test main.kos. 3. Live run needs a model and Studio, not run here.

## Checked on 9 December 2026
kosika test main.kos: 55 passed, 0 failed. No live run.

## Rating
6/10. The checks and the approval step are strong, the model's coding is only as good as the free model.
Untested: any live task, the outside helper agents (devin, omp) path, JavaScript and TypeScript runs.
