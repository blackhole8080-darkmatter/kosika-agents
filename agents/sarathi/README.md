# Sarathi, the charioteer

A Kosika agent that uses the computer beside you. It can show you where a
thing is, press it, or write in it, and afterwards it says only what it can
prove. No model, no picture of your screen, and your mouse is never moved.

    kosika run main.kos --input ask.json --allow-shell --allow-folder . --approve

`ask.json` is `{"a": {"text": "press Save in practice so that I see Saved"}}`.
It understands three asks:

    show Save in practice
    press Save in practice so that I see Saved
    write "buy milk" in Note in practice

The programs it may work in are Notepad, Calculator and `practice`, a small
window with nothing of yours in it: `powershell -STA -File practice.ps1`.

## A whole job, under an agent's own pointer

Any agent can borrow these hands. It gets a pointer with its own name and
colour, and a job of up to 12 steps:

    python job.py run job.json

    {"who": "Anu", "colour": "pink", "title": "Shopping note",
     "steps": ["write \"milk\" in Note in practice",
               "press Save in practice so that I see Saved",
               "show Send in practice"]}

You are asked once, with every step word for word, and answer with
`python job.py answer ID yes`. Then it works by itself. It stops at the first
step it cannot prove, when you hold Escape, or at `python job.py stop ID`, and
says how far it came. Job files are in `~/.kosika/hands/jobs`; a screen such as
Maya OS can show them and pass on your click (the files are described at the
top of [job.py](job.py)). When Kosika has an agents' room, the report goes
there too.

A yes is tied to those exact steps and counts once, but it does not prove who
said it: any program running as you could write the answer file. So the hands
never act in a window with such a file open, and a job with a step that cannot
be undone is refused before you are asked. A screen that starts the hands
itself can use `python job.py run -`: the card and the yes then go through its
own pipe, and an answer file is ignored. [job.kos](job.kos) holds the rules.

## In your own words, with a small model

    python plan.py practice "write milk in my note and save it" --do

A model on this computer (through Ollama) reads your words and the
names on the window, and proposes steps. It can choose only things that are
really there. [plan.kos](plan.kos) writes the exact steps, the rules above
check them, and the job asks for your yes as always. A press can be planned
only when an earlier press was proved to show something, because a model must
not guess what comes next. Without `--do` it only prints the steps.

## What keeps it honest

Each rule is Kosika code in [main.kos](main.kos), not a request to a model.

| | |
|---|---|
| One look, one action | You say yes to one press on one named thing in one window, not to a plan. |
| Tied to what was seen | The window, the thing's name, kind and words are checked again just before acting. If anything changed, nothing is done. |
| No guessing | Two things with the same name, or two windows of the program: it stops and says so. |
| Yours alone | Sending, buying, deleting, installing, signing in and password fields. It can still show you where they are. |
| Never twice | If it cannot tell whether a press happened, it says so and does not try again. |
| Proof | It says "proved" only when what you asked to see is there now and was not before. |

The risky names are a list of English words, so a risky button with an
unusual name would get past it. That is why the list of programs is short and
every action still needs your yes.

[desk.py](desk.py) and [view.ps1](view.ps1) only look and act, through Windows'
accessibility. [pretend.py](pretend.py) is a pretend desktop for the tests.
The pointer is the hands' own ([../hands/pointer.py](../hands/pointer.py)).

The ideas of showing before doing and of rules outside the model come from
OpenAI's Skydive and NVIDIA's NOCA. No code of theirs is used.
