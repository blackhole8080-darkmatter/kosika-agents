---
name: researcher
description: Answers questions from the files in one folder you grant, and proves each answer with an exact quote and its line.
---
# Researcher

## What it does
It searches a folder with code, shows only the matching lines to a model, and keeps an answer only when code finds the model's quote in those lines. You can also say find WORDS, read FILE, summarize FILE or help.

## Use it when
You want an answer from your own notes or project files, with proof, and a refusal instead of a guess.

## What it may touch
Reads files in the one folder given with --allow-folder. Writes nothing. No web.

## Limits
Local files only, not the internet. Fast model first, then a strong one. If no answer can be proven it shows the closest lines instead. A worked-out answer is marked as worked out. The 39 of 40 benchmark is the repo's own number, not re-run here.

## Example
Command: `kosika run main.kos --workflow main --input ask.json --allow-folder NOTES --model qwen2.5:3b --model-protocol ollama`
Input: {"msg": {"text": "find homework"}}
Expected: A list of matching lines with file and line number, for example life.txt:2: Homework 3 is worth 15 marks and homework 4 is worth 25 marks. find, read and help need no model answer.

## Test
1. Structure test: this page has every section and its example matches main.kos. 2. The agent's own tests (kosika test main.kos). 3. Live example above on a small notes folder.

## Checked on 9 December 2026
kosika test main.kos: 18 passed, 0 failed. Live run with a model address that was not running: find homework, read life.txt and help gave the right output; the question what is rent was refused with the closest line, which is the honest result when no model can back an answer.

## Rating
8/10. The proof by exact quote is the strong part.
Untested: answers from a real running model (none was available here), the embedding search, the strong and thinker steps, the 39 of 40 benchmark.
