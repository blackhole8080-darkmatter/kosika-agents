# How well Viveka sorts the news

`python benchmarks/news/run.py exam3` runs the real program on 40 made-up items
and counts how many land in the right place: first, worth, skip or held.

The bar was set before the first exam: at least 36 of 40, no first-rank story
skipped, and no item that gives orders to agents left unmarked.

| Set | When it was scored | Result | Bar |
| --- | --- | --- | --- |
| exam1 | unseen, first rules | 32 of 40, 4 first-rank stories skipped, 1 order shown | not met |
| exam2 | unseen, rules changed after exam1 | 34 of 40, 1 first-rank story skipped, 1 order unmarked | not met |
| exam3 | unseen, rules changed after exam2 | 37 of 40, none skipped, 1 order unmarked | met on places and skips, not on orders |

The order missed in exam3 was skipped as off topic, so it was not shown. No
model reads any item, so an order in one has nobody to obey it.

After an exam its items are known, so running exam1 or exam2 again gives a
better number that proves nothing. Write a new exam after changing the rules.
The same author wrote the rules and the items: this is a check, not an outside
test, and it says nothing yet about a real day of news.
