---
name: study
description: A study companion: keeps what you are studying and answers in plain words with a picture and a quiz.
---
# Study

## What it does
Tell it what you are studying and it keeps it. Ask it anything and it answers from your notes where they help, and Kosika Designs draws the picture beside the answer. It can quiz you or work maths line by line.

## Use it when
You study for a course or a project and want explanations with a picture.

## What it may touch
Keeps notes in its memory folder on this computer. With a local embedding model it recalls notes by meaning, otherwise by shared words. It has no write access to your other files.

## Limits
Needs a model. Explanations are only as good as the free model. Only 3 tests in its own file, most of its logic is in imported files.

## Example
Command: `kosika run main.kos --workflow main --input said.json --memory FOLDER --model qwen2.5:3b --model-protocol ollama --max-output-tokens 8000`
Input: {"msg": {"text": "remember: Physics 2 exam on 12 December covers waves and optics"}}
Expected: A short confirmation that the note is kept. Asking explain how a transistor works then gives a plain answer and a canvas.

## Test
1. Structure test. 2. kosika test main.kos. 3. Live run needs a model, not run here.

## Checked on 9 December 2026
kosika test main.kos: 3 passed, 0 failed (266 more tests in imported files were not run). No live run.

## Rating
5/10 until a live run is seen.
Untested: the whole live path, picture quality, the quiz, recall by meaning.
