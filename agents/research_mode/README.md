# research_mode

Ask a question; it reads several sites and/or local files and notes, checks which statements more than one source makes, and tags each: CONFIRMED (3+ sources), two sites, single source, DISAGREE, topic only. Its own notes from earlier runs never count as a source; a claim only they hold is tagged that way. No model needed.

Online:   kosika run main.kos --workflow main --input ask.json --memory notes --allow-site www.bing.com --allow-site en.wikipedia.org --allow-site export.arxiv.org --allow-site news.google.com --max-function-calls 1000000
Offline:  kosika run main.kos --workflow main --input ask.json --memory notes --allow-folder MY_FILES --max-function-calls 1000000
Both:     give both sets of flags.

ask.json: {"msg": {"text": "your question"}}
Output (Report): text, lines[], read, kept, svg, mode ("online" | "offline" | "nothing"), written ("" unless write_up.kos is run).
Optional paragraph: write_up.kos takes {"said": {"question": ..., "lines": ...}} and needs a model; it refuses a paragraph with a number the lines do not hold.
Benchmark: benchmarks/research/bench.py (20 questions with answer keys; usage in the file).
