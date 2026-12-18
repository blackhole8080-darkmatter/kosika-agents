---
name: hands
description: Agents with their own cursor that work live on this Windows laptop while you watch, and ask before every action.
---
# Hands

## What it does
Each agent has a kit: pointer colour, typing speed, skills notes and the hands it may use (look press write read move click type keys open:notepad open:calculator browse). Kosika checks the whole job against the kit before anything is done. Each allowed action is shown first and done only on a yes. Holding Escape stops everything.

## Use it when
You want to watch an agent do a small job in a Windows program, such as write a note in Notepad.

## What it may touch
Only what its kit lists: Kosika has look press write read move click type keys open:notepad open:calculator browse; coder-1 has look press write read open:notepad; coder-2 has look press; scout has browse. A skill note is advice and never gives a power.

## Limits
Windows only. It waits until you stopped using keyboard and mouse (patience) before it types or clicks. Every action needs your yes. Typed words are never kept in the diary. It acts only in the programs apps.kos describes.

## Example
Command: `kosika run main.kos --workflow note --input note.json --allow-shell --allow-folder . --approve`
Input: {"n": {"agent": "coder-1", "text": "hello"}}
Expected: A fresh Notepad page with hello, after you say yes, then a read-back check that the words are really in the field.

## Test
1. Structure test, including that the hands named on this page exist in kits.kos. 2. kosika test main.kos. 3. Live run only on the Windows laptop, not possible here.

## Checked on 9 December 2026
kosika test main.kos: 13 passed, 0 failed (40 more tests in imported files were not run). Not run live: no Windows here.

## Rating
6/10 on what the tests show. The live behaviour was not seen by me.
Untested: everything on a real screen: cursor, approval prompt, Escape stop, typing read-back, phone approval.
