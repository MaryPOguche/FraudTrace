# How CRISP-DM Kept a Million-Row Fraud Project From Going Off the Rails

Last month I set out to build a fraud-analytics portfolio project: generate one million synthetic banking transactions, load them into SQL Server, analyze the fraud patterns, and drop the whole thing into a Power BI dashboard. Eight African countries, thousands of customers, a star schema, and about a year of "what if I tried this" piled onto a single weekend project.

The process that actually got me across the finish line wasn't a fancy new tool. It was CRISP-DM, a methodology older than most of the tech I was using. It's survived since the 1990s for a reason: it treats projects as *loops*, not lines.

## What CRISP-DM Actually Is

Six phases: Business Understanding, Data Understanding, Data Preparation, Modeling, Evaluation, and Deployment. The critical design decision is that the arrows between them point *both* ways. When evaluation fails you go back to preparation. When deployment exposes a data problem, you don't patch it at the surface — you return to the phase where the issue was born.

That doesn't sound revolutionary. Until you live it.

## Phase 1 - Business Understanding: Decide What "Done" Looks Like

I wrote down three numbers before touching a single line of code: one million transactions, a fraud rate around three percent, zero duplicate transaction IDs, zero null foreign keys.

This turned out to be the most valuable hour of the whole project. Every later phase — generator, load script, validation queries, dashboard — had a target to hit. When something felt wrong, I could ask "does this violate the definition of done?" and get a yes or no instead of an opinion.

## Phase 2 - Data Understanding: Learn What You Actually Have

I sketched the star schema: five dimension tables (customers, accounts, devices, locations, time) feeding one fact table of transactions. The interesting part of this phase is that I *knew* the data was synthetic, which meant I also knew the exact fraud patterns hiding inside it: off-hours transactions, unusual amounts, shared devices, salary-cycle bursts, rapid transfers, impossible travel.

That's a gift most analysts never get — ground truth. The generator's rules were my evaluation lab. I could check the analysis against what I'd deliberately injected and learn whether my pipeline had destroyed information somewhere along the way.

## Phase 3 - Data Preparation: Where the Chaos Lives

This is where CRISP-DM earned its keep, because preparation is where the project openly tried to kill me. Three separate times.

First, my load script failed with a duplicate primary key on a date. SQL Server's `TRUNCATE TABLE` cannot run against a table that a foreign key points at — there's no cascade option, and the engine refuses rather than guessing. My clearing step used TRUNCATE for the fact table and DELETE for the dimensions, and when a dimension line silently stopped running, the second load tripped over rows that were already there. The fix was to make the clear step explicit and verify each table's row count was actually zero before loading. The methodology instinct — "verify the preparation step before moving on" — caught it, but only after it hurt.

Second, a query that should have taken seconds was taking minutes. The culprit wasn't the query. It was me skipping the indexing phase. Scanning a million unindexed rows doesn't slow down — it falls over, politely. Building the right index brought it from minutes to seconds. That's Data Preparation showing up in Evaluation's clothes.

Third, the environment itself. The SQL instance I configured didn't match the one actually running, SSL encryption refused my self-signed certificate, and my 8 GB laptop ran out of breathing room mid-load. None of these were analytics problems. All of them were Data Preparation problems wearing disguises.

## Phase 4 - Modeling: Honesty About What a Model Is

FraudTrace doesn't train a machine-learning model. Its labels come from injected rules, and its "scoring" is window functions and aggregation in SQL. If I'd been dogmatic, I'd have said "this isn't modeling, I'm done."

CRISP-DM doesn't care. The Modeling phase is about turning prepared data into predictions or profiles for evaluation. My SQL queries were the model. The window function that finds five transfers within ten minutes is the same logic an ML model would learn — I just wrote it by hand. Understanding that *my model is the rules* let me evaluate it properly instead of pretending the notebook was the whole story.

## Phase 5 - Evaluation: Let the Numbers Be the Judge

The evaluation confirmed the design. The patterns I injected resurfaced exactly where they should: fraud spiked to roughly 48 percent at 2 AM and 47 percent at 3 AM, salary days carried a 6 percent fraud rate versus 2.5 percent on ordinary days, and the average fraudulent transaction was about fourteen times the average legitimate one. Zero duplicates. Zero null keys. A 2.99 percent fraud rate across the full million.

If the dashboard had shown anything else, Evaluation would have pointed me back to Preparation — and that loop, not the outcomes themselves, is what made the project feel alive instead of finished.

## Phase 6 - Deployment: Ship It, Then Loop Back

Deployment meant creating views for Power BI, exporting the data, and building a five-page dashboard with KPIs, heatmaps, and country fraud maps. But deployment wasn't the end. It was where the project told me what it needed next: re-exporting after rework, adding slices, fixing the slow query, tightening the load script.

The two-way arrows did their job. Every "it's done" turned out to be "it's done for now."

## The Lessons I'm Keeping

- **Define done before you start.** A million transactions sounds impressive; three immutable success criteria make it verifiable.
- **Preparation is 80 percent of the pain.** The database, the indexes, the environment, the permissions — that's where projects die, not in the analysis.
- **The loop is the point.** CRISP-DM's diagram looks like a circle for a reason. New data, new questions, and live feedback all pull you backward through the phases — and that backward motion is how a project gets better.

CRISP-DM didn't make my fraud project magical. It made it repeatable, diagnosable, and — when the load script broke for the third time — survivable. For anyone building a data project that you intend to actually finish, that's worth more than any dashboard.

---

*FraudTrace: a synthetic banking fraud-detection portfolio project — 1M transactions, SQL Server, Python, and Power BI. All data is simulated for learning purposes.*