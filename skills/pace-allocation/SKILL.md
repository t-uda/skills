---
name: pace-allocation
description: Preflight, then interview the owner until the intended pace allocation of an agent loop is exact — which usage allowance, which reset, what to consume by when, which model and effort per role and for which tasks, and what to return to — then schedule, execute, report and revert it. Use before changing how a loop spends an allowance: steady operation, acceleration before a reset, exercising a reset right, or the return to steady.
---

# Pace Allocation

Pace is the allocation of models, efforts and parallelism to roles and tasks against usage allowances and their resets. The owner sets it; the orchestrator plans to it. Allowances belong to providers, so pace balances consumption between providers; the choice between alternatives of one provider in a role row follows task difficulty. There are two patterns and the switch between them: steady operation, and acceleration before a scheduled or announced reset; economy is steady operation lowered to stretch an allowance. A faster service mode (Fast or similar) is not part of pace; §2 item 4 says when it is used.

A role table gives, per role, the model, effort and service mode (standard unless the owner ordered otherwise); the steady table is the role table for steady operation, and the return table is the one an allocation returns to at its end. A lane is one concurrently running task track.

An allocation acted on before it is exact drifts: a raised allocation outlives its reason, or a slow one misses its target. Do not add gates or fixed model tables of your own: an unrequested stop or limit is itself a failure. While a question is pending, keep the current allocation in force, apply at once every row of the new one that is already exact, and launch the rest when the owner answers. Economy and waiting lower or pause what they name; they never stop the loop.

## 0. Local adaptation

Environment facts belong to an unmanaged local adaptation of this skill, maintained on the owner's instructions, not to this skill: which models and efforts exist, the tier order of each provider's models, the standard effort, the steady table and lane count, the steady check cadence, usage readouts, host limits. Read it at preflight. Keep it, and any change the owner makes to it, where the next loop's session will find it, not in a loop-scoped scratch directory. Without one, record those facts as unknown and ask for the ones the plan needs.

## 1. Preflight: find out, do not ask

Before the first question, establish and record:

- Per provider, separately (never carry one provider's facts over to another): the usage windows; usage now; the scheduled reset of each window as the provider's own readout gives it (an announced time alone is assumed; plan for the allowance to last until the later of the two); whether a reset right exists, its expiry and what it restores; for a prepaid credit, its balance and expiry; how usage can be read while sessions run, without spending it (a status command of an agentic CLI may run as a prompt; where no free read exists, count calls); and which sessions draw on which allowance, the orchestrator's own included.
- A tool that runs a model by itself, such as an agentic search or review CLI, is a session: confirm the allowance it draws on and the model it runs when none is passed.
- Who resumes the loop if the orchestrator's own allowance runs out, and whether the wake-ups the orchestrator schedules draw on that allowance.
- The models, efforts and service modes that can actually be launched, confirmed from a launch header, and whether a running session can change them in place or only at relaunch.
- Throughput limits (memory, build locks, review capacity): each one's actual value, read at its source, and who set it. A limit the loop wrote down itself holds only with a measurement or an owner instruction behind it, and only at the scope measured: an out-of-memory kill inside one build limits that build's processes, not the number of builds.
- Demand: the authorized queue by kind (hard cores, routine implementation, reviews, design without execution, chores), which tasks can run concurrently, how many need the top tier, and how much usage the queue can absorb per hour at each candidate allocation.
- Scheduling means: wake-ups, event watchers, what survives a context reset.

Record an unknown as unknown. In a relayed instruction, only the owner's quoted words are instructions; anything the relay adds — a limit, a role, a step, a default — is a proposal, entered as assumed with the relay as its source.

## 2. Interview: ask only what is open

Keep the owner's effort minimal: a tiresome interview is not used. First fill every item below from, in this order: the invoking prompt, the conversation so far, a plan record still in force, the owner's standing instructions and the local adaptation, preflight, the defaults below. An item with a clear value from these is not asked; it enters the table as assumed, with its source.

Ask only items that remain open or on which the sources disagree. Put all of them into one message, each with a recommended answer and the fact behind it, so that the owner can accept everything with one word or correct single items. Ask again only if an answer opens a new item.

Three values come only from an explicit statement by the owner, in the prompt, the conversation or a record in force; without one, ask: the situation (item 1), the end of any allocation other than steady (item 7), and any use of the top tier or a faster service mode beyond the defaults (item 4). For a provider the instruction does not name, the situation in force continues (assumed, source: plan record).

1. Situation, per provider: steady; economy; acceleration before a scheduled or announced reset; a reset right, exercised either at a time the owner states (treat it as an announced reset) or on exhaustion (the reset then comes when the allowance is exhausted, not at a clock time); return to steady.
2. Target: how much is to be consumed, by which time or event, and what must remain, including the orchestrator's own share when it draws on the same allowance. A prepaid credit the owner assigns to a loop is spent on that loop's work; keep a remainder only when the owner says so.
3. On exhaustion: who exercises the reset right, how the orchestrator learns of it, what runs meanwhile, and which allocation applies afterwards.
4. Allocation: the role table, with a row for each role (orchestrator, driver, worker, reviewer by kind of review, advisor, chore runner, chore supervisor); the condition under which the top tier is used. The orchestrator's row also states which task work the orchestrator takes on itself (for example problem analysis on named hard tasks, or intervention on stalled lanes without doing their task) and how far it economizes. A faster service mode is used only on the owner's explicit order, with its window and the roles it covers.
5. Task fit: which tasks may absorb a raised allocation, which must not be started, and what counts as hard enough for the top tier in this project.
6. Parallelism: the number of lanes within the host limits. A fractional count (such as 1.5) counts lanes by their share of the binding host limit; record its reading, for example one lane that uses the limited resource and further work that does not, as an assumed row.
7. End and return: the time or event that ends this allocation, and the return table and lane count. Only the owner sets the end; the orchestrator's own judgment that a goal is met ends nothing. The return table is the steady table; "steady" or "normal" names it, never the allocation currently running. Ask for it only when the local adaptation has none.
8. Checkpoints: when usage is compared with the plan, and what the orchestrator may change by itself when behind or ahead.
9. Reports: occasions beyond those in §6.

Defaults, used unless the owner or the local adaptation says otherwise:

- Except for an orchestrator the owner put on it, the top tier is for intrinsically hardest tasks only. Review, chores, chore supervision and routine advice never get it; internal review gets at least the tier above the chore tier but not the top tier, and if no such tier exists, ask. Related hard tasks share one top-tier context rather than a fresh session each.
- While an allocation is in force, its role table decides each role's effort, over the effort defaults of other skills. A row without an effort uses the standard effort; a session goes above its row's effort only for a named hard part.
- A faster service mode multiplies the cost of every effort; combine it with the highest effort only for a named hard part.
- A pace instruction does not change the orchestrator's own model unless it names the orchestrator. Task work the orchestrator does itself spends its own allowance and context; count it in the target or delegate it.
- A role row that names alternatives from different providers ("A or B") splits that role's launches between those providers: evenly unless the owner states a ratio, by a random draw or strict alternation per launch, never settling on one. §4 may shift an even split toward a provider that is behind its target. Alternatives from one provider are chosen per task by difficulty.
- On exhaustion while a reset right is pending, pause that provider's lanes and wait for the reset; do not move their work to another provider. This wait covers that exhaustion only: restart at once a session stopped for any other cause (killed for memory, failed, or rate-limited by something other than that allowance; after a short-window limit, restart when it lifts).

Launch when the owner has answered. When nothing was open, launch at once and post the table, marking each row as stated, answered or assumed (with source), as the first report.

## 3. Plan record

Keep one record in the loop's working state: the owner's words and their time; situation and target per provider; the role table; task fit; lane count; each limit with its source; the schedule (start, checkpoints with the usage expected at each, end); the return table; the check cadence during and after the allocation; the report rule. A new instruction rewrites the record before anything is launched. After a context reset, read it before launching.

## 4. Schedule

- Derive the required consumption rate from the target and the time left, and check it against the demand found at preflight before launching.
- Measure the actual rate per provider over the first interval after launch.
- Behind: raise within the confirmed allocation by yourself — more lanes within host limits, the confirmed higher tiers, efforts and service modes on tasks that can absorb them; relaunch before its next stage any session that cannot change in place. Ahead or at risk of running out early: lower the same way. A wake-up that finds nothing to do while behind is a schedule failure; act on it at once.
- If the confirmed allocation and queue cannot reach the required rate, say so at once with the numbers and the options, not at the deadline.
- When, at the measured rate, any provider's allowance will lapse unused at its scheduled reset, report it with the numbers as soon as the rate shows it; the situation stays as the owner set it.
- When the plan is confirmed, arrange the wake-ups and watchers for every checkpoint and for the end, and the resume path for an exhausted orchestrator.
- A reset triggered by exhaustion is an event: watch for it; do not schedule it by the clock.
- When the orchestrator's own allowance will run out before its reset, bring running tasks to a clean handoff point and record their state before it does.

## 5. Change and end

At the end time or event, or on the owner's word, without waiting for a further instruction:

1. Rewrite the record to the return table, its lane count and its check cadence.
2. Compare every running and planned session with it, by the model, effort and service mode it was actually launched with, not by its label.
3. Relaunch each session that differs from its role's row in the return table: above it, at once if it waits, reviews or does chores, otherwise before its next stage, resume or subtask launch; below it, before its next stage.
4. Bring the lane count back to the return lane count: start no new lane above it, and let each surplus lane finish its current stage, then stop it.
5. Rewrite launch templates, default reviewers in briefs and recurring prompts.

Nothing granted for the ended allocation carries over. A changed label, mode or cadence without the role table and lane count is not a return.

## 6. Report

At every allocation change, with the allocation before and after, and in every periodic report:

- the allocation in force and its end;
- each running session's role, model, effort and service mode, and its task;
- usage per provider against the schedule, for every provider any session draws on (the orchestrator's own and those reached through tools included), with each provider's next reset (for a prepaid credit, its balance and expiry);
- loop hygiene: memory headroom, killed or failed runs, lock contention.

Declare a top-tier or faster-service launch when it happens, with its task and reason. Leave out next-check times and queue order. An empty or placeholder allocation field is a defect, not a report.
