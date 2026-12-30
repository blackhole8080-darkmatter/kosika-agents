---
name: digest
description: Reads the newest arXiv and bioRxiv papers and explains each in plain words, from the abstract, as a preprint.
---
# Digest

## What it does
In the afternoon it reads five arXiv fields (a different five each day from twenty) and one bioRxiv subject, and explains each paper: the question, what it found, how strong the evidence is, what is left open. In the evening it takes two papers further with a worked example and questions. It never shows a paper twice. It can push each note to your phone.

## Use it when
You want a daily read of new research with links, and you accept abstract-level explanations.

## What it may touch
Reads only the sites you allow: export.arxiv.org, connect.biorxiv.org, www.biorxiv.org. Keeps the links it has shown in its memory folder. Sends notes only to the one --notify address.

## Limits
Every paper it reads goes on a lasting shelf (shelf.kos): "look up QUESTION" answers with an exact quote and link, or says it does not know. Explains from the abstract alone and says so. Every paper is a preprint, not yet reviewed. It runs only when something runs it, twice a day does not happen by itself. Needs a local model (the header uses qwen2.5:7b) and a long timeout.

## Example
Command: `kosika run main.kos --workflow afternoon --input ask.json --model qwen2.5:7b --model-protocol ollama --model-timeout 1800 --max-output-tokens 4000 --allow-site export.arxiv.org --allow-site connect.biorxiv.org --allow-site www.biorxiv.org --memory memory --notify https://ntfy.sh/YOUR-PRIVATE-TOPIC`
Input: {"msg": {"text": "go"}}
Expected: A digest of the day's papers, each with its link, the word preprint, and a plain explanation. Not run here.

## Test
1. Structure test. 2. kosika test main.kos. 3. Live run needs network and a local 7B model, not run here.

## Checked on 9 December 2026
kosika test main.kos: 23 passed, 0 failed (20 more tests in imported files were not run). No live run.

## Rating
6/10. Good design, honest label. Unrated live.
Untested: the live arXiv and bioRxiv reads, model quality at 7B, the ntfy notification, whether the input text for afternoon matters.
