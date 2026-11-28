# Lessons

Rules learned from corrections. Read these at the start of every session.

## Carried over from Tandem Heist

1. **Test moments.** Only ask Jayme to playtest after a big, visible step. Cover small parts with
   automated tests and bundle them into one delivery.
2. **Be honest about the level of quality.** Say explicitly what is placeholder and what is release
   quality. Never present grey boxes as a playable game.
3. **Design from the real world.** Research real buildings and floor plans before laying out a level:
   real dimensions, public versus staff zones, circulation, stairs, services.
4. **Playable is not the same as structurally correct.** Test every transition (stairs, ladders,
   hatches, windows) with simulated player input and measure that it is smooth.
5. **Check it yourself before delivering.** After a big build step: look at a snapshot of every room,
   run the audit, and run the input-driven tests. Only then hand it over.
6. **A still image hides what a player sees at once.** Never put two faces in the same plane facing
   the same way (flicker). Things stand against a wall or hang from a ceiling, never loose in space.
7. **An audit that fails everything is measuring something else.** When a check rejects nearly all
   cases, suspect the check (target point, agent radius, reused component) before the level.

## Dry Run

9. **Never ask for a test when there is nothing to do (25-11-2026).** Jayme was asked to walk around
   an empty greybox and rightly asked what there was to test. Rule: only hand something over at a
   roadmap test gate, where there is a goal, opposition and a way to win or lose. "Does walking feel
   right" is not a gate; fold it into the first gate that has a game around it.
10. **Plan the whole game before building further (25-11-2026).** Jayme stopped the build to get a
    full visual roadmap first. Rule: work from the roadmap in `README.md`, one phase at a time, and
    let Jayme steer by phase id. The plan lives on the repo front page, not in a separate file.

8. **English only (25-11-2026).** Jayme corrected that the previous project was built in Dutch.
   Rule: all code, comments, UI text, docs, task files and commit messages are English. Only the
   conversation with Jayme is Dutch.
11. **Work as a professional game developer (25-11-2026).** Jayme rejected a plan written to be easy
    to read. Rule: use real production practice and vocabulary throughout; never simplify for his
    sake; add detail as structure (tables, figures, tickets), not as text.
12. **Tests must not depend on the global clock (25-11-2026).** A camera test passed alone and failed
    after integration because the sweep phase reads `Time.time`, which carries over between tests.
    Rule: a test sets the state it depends on itself; anything phase- or order-dependent is a defect.
13. **Integration invalidates per-branch green (25-11-2026).** Three branches were green in isolation;
    the merged build failed one test. Rule: a work package is done only after the full suite passes
    on the integration branch.
14. **The README is the status board (25-11-2026).** Jayme asked to keep the repo README current every
    time. Rule: regenerate and push it on `main` at every state change, including when work starts,
    not only when a milestone ends.
15. **A scene-borne screen is part of every test's start state (25-11-2026).** The loadout screen froze
    the player before the tests swapped their input in: 30 of 78 failed on the integration branch
    while every package was green. Rule: anything that gates input at scene start gets a test of its
    own and yields to scripted input at any time, not only in `Start`.
16. **Background tooling must not touch the user's desktop (25-11-2026).** Each batch-mode test run
    took the foreground from Jayme's game; measured with a foreground-window log. Rule: Unity runs
    only through `Tools/ci/unity.ps1` (hidden desktop); verify a new background tool against a
    foreground log before using it in a loop.
17. **Design defaults follow the fiction (25-11-2026).** Jayme overruled three of my lock defaults in
    one message: a cut pane is visible damage, a mechanical lock opens from inside, the office takes
    a card. Rule: when a rule is undecided, pick what a real building and a real guard would do, not
    what is cheapest to implement, and list the choice for sign-off before building on it.
18. **A pillar needs a test that can fail (26-11-2026).** Jayme named the two things that make the game
    good: many real ways in, and a building that beats an unprepared player. At v0.2.0 neither was
    measured, and a blind crowbar run took everything. Rule: every pillar gets an automated check
    (approach classes per target, blind-run cap) and a gate that fails without it.
19. **No questions about look or feel before the art and UI pass (26-11-2026).** Asked whether the plan
    board felt pleasant, Jayme answered that it looked like AI slop, that making things pretty is for
    later, and not to ask yet. Rule: until the UI and art milestones, ask him only what blocks the
    work or what only he can do; placeholder screens are judged on function, and their look goes on
    the debt list, not into a question.
20. **Greybox proves rules, not a game (26-11-2026).** Shown the M4 state in the editor, Jayme saw "a few
    figures and some text" and nothing to test: four milestones of systems had no visible layer.
    He moved the vertical slice ahead of the meta loop and made L1 the tutorial level. Rule: once the
    core loop exists, the next milestone makes one level look and sound like the game; no builds go
    to him for a look before that.
21. **A build step is proved by its output, not by the call's return value (28-11-2026).** The probe bake reported
    success and the build said 0 problems while the engine had swallowed the exception of its write; twelve tests found it
    at run time, three times. Rule: every generated artifact the player needs is checked by the builder through the
    player's own load path, and a failure there fails the build. An intermittent fault gets a forced reproduction of its
    mechanism before a fix is accepted.
