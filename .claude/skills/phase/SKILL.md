---
name: phase
description: Build one phase of the project plan from start to finish.
argument-hint: "[phase number]"
disable-model-invocation: true
---

Build phase $ARGUMENTS of PROJECT_PLAN.md. If no number was given, use the current phase in PROGRESS.md.

1. Read that phase in section 10, the sections it points to, and section 14 for who does what.
2. Check the phase before it is marked done. If not, say so and stop.
3. Check `git status`. Commit or ask about loose changes first, because worktrees start from the last commit.
4. Tell the user in two or three plain sentences what you will build.
5. Give the work to the agents named in section 14. Start agents together only where the table says so.
6. When an agent is done, look at its diff, merge its branch into the current branch, then run the checks. Fix merge problems yourself in the main session.
7. Run the reviewer agent. Fix what it finds.
8. Update PROGRESS.md and commit.
9. Show the user the result, how to see it on their own computer, and what is not perfect yet. Then stop. Do not start the next phase.
