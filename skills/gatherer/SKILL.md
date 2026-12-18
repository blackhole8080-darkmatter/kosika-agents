---
name: gatherer
description: Looks a question up on the web and answers in a few sentences, naming the sources it really read.
---
# Gatherer

## What it does
Code, not the model, picks what to read: Google News headlines for the question, one Wikipedia search and the first Wikipedia article. The model answers from those pages only. Code keeps only the sources that were really read.

## Use it when
You want a short answer with sources about something recent or well known.

## What it may touch
Reads, one GET per page, only from sites you allow with --allow-site. Posts nothing, signs in nowhere, keeps no memory. The question's words go to Google News and Wikipedia and, with the pages, to the model's company.

## Limits
Narrow: about three pages, no memory, no papers. A web page can steer a model, so the sources are shown for you to read. Needs a model: a free Groq key in KOSIKA_MODEL_API_KEY (never paste it into chat) or a local Ollama model.

## Example
Command: `kosika run main.kos --input ask.json --allow-site news.google.com --allow-site en.wikipedia.org --model qwen/qwen3.8-27b --model-url https://api.groq.com/openai/v1`
Input: {"msg": {"text": "what is the latest ollama release"}}
Expected: A few sentences plus the sources used, each one among the pages read.

## Test
1. Structure test. 2. kosika test main.kos. 3. Live run needs a free model, not run here.

## Checked on 9 December 2026
kosika test main.kos: 5 passed, 0 failed. No live run: no free model key or Ollama here.

## Rating
5/10. Safe by design, shallow by design.
Untested: the whole live path, the model's answer quality, how it copes with a page that tries to steer it.
