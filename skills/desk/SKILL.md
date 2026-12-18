---
name: desk
description: Answers questions about the folders you share by looking around itself, naming the files it read.
---
# Desk

## What it does
The model chooses what to look at, at most eight looks per question: list a folder, read a file, or search every file for words. Every look is in the run's trace.

## Use it when
You ask where something is or what a file says, in a folder you chose to share.

## What it may touch
Only the one folder given with --allow-folder, and only to look. It has no tool that writes, moves, deletes or starts anything. What it reads goes with the question to the model's company.

## Limits
Share only folders you are happy to have read that way. Needs a model and a free Groq key in KOSIKA_MODEL_API_KEY (never paste it into chat). Only one own test.

## Example
Command: `kosika run main.kos --input ask.json --allow-folder FOLDER --model qwen/qwen3.8-27b --model-url https://api.groq.com/openai/v1`
Input: {"msg": {"text": "where did I write about my exams?"}}
Expected: An answer naming the files it read.

## Test
1. Structure test. 2. kosika test main.kos. 3. Live run needs a free model, not run here.

## Checked on 9 December 2026
kosika test main.kos: 1 passed, 0 failed. No live run.

## Rating
5/10 until a live run is seen. The read-only design is the strong part.
Untested: the whole live path, the eight-look limit in practice, answer quality.
