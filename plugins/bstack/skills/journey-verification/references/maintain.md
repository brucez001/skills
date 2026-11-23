# Maintain a journey verification skill

A feature map rots the moment the app changes. This is the upkeep loop for a skill the create path generated, or any project-local verification skill with a feature map. The unit of rigor is the feature, not every sentence. Cover every feature file from source and exercise every feature live, without checking every bullet in a terminal.

## Outcomes

Pick one, and say which.

- **clean.** Every feature got source and live coverage, and nothing is worth shipping. No branch, no PR.
- **changed.** One change ships proven corrections to the docs, the harness or the map.
- **blocked.** Coverage could not finish, or a proven fix could not ship safely. Say exactly what blocked it.

## Edit scope

Edit only the verification skill's own folder (its SKILL.md, `features/`, and any harness scripts it owns) and its rows in the Verification map of `.agents/bstack/project.md`. Never edit product code during a run. A behavior the map describes that the app no longer does is either doc drift (fix the map) or a product regression (report it, do not paper over it in the docs).

## Pass

1. **Index hygiene.** Read the feature map README and list its sibling files. Fix missing, extra, duplicate or dead entries. Keep it light, with no generated inventory.

2. **Source wave.** Spawn one read-only subagent per feature file, concurrently, on the read-heavy exploration model, briefed per the Subagents section of `../../mode/SKILL.md`. Each explains how the user-facing feature works from source, flags likely doc drift with citations, and returns one concise live-verification recipe. Subagents never drive the app and never edit files. Return shape: feature summary, source entry points, likely drift or none, one recipe. Without subagents, read each feature yourself in the same shape.

3. **Reconcile.** Every feature file has a returned summary. Merge overlapping recipes into as few app states as practical. Spot-check cited drift, and do not re-prove clean claims. Sweep recent churn for user-facing surfaces missing from the map. Require a concrete source path before calling one missing.

4. **Live pass.** Required even when the source looks clean. You own all driving. Follow the verification skill's own launch model, which decides between one long-lived instance driven serially (servers and UIs) and a fresh isolated session per drive (short-lived CLIs). Exercise every feature at least once, and hold three invariants for the whole pass, whatever fails.
   - Never drive an instance you have not health-checked since it last did something surprising. Run doctor before the first drive, on each fresh session where sessions are the unit, and again after any failed drive. Where doctor cannot see the failure (a wedged UI on a healthy process), reset to a known state or relaunch rather than hoping.
   - Evidence captured so far survives every cleanup. Check it at its named location, do not assume it.
   - Nothing a drive started outlives its usefulness. Clean failed-iteration residue whether the session is stuck, exited or shared. For a shared instance, clean the residue, not the instance.

   A doctor failure caused by skill drift is drift. Fix it under the edit scope and retry once, restarting only what the fix invalidated, before calling the pass blocked. A feature that cannot be reached is verified-unreachable only with the concrete prerequisite (auth, entitlement, OS, external state) and the route attempted. If the map omits that prerequisite, that is drift. Re-drive any harness fix from triage live before it ships. Final teardown happens after the last drive of the run, re-proofs included, so nothing outlives the run. Evidence stays, per the skill.

5. **Triage.** A wrong or missing user-POV description is doc drift, so fix it. Working behavior the harness cannot drive is a harness gap, so fix it, keeping scripts executable and their invocation in the skill body. App behavior that is actually broken is a product gap. Record it for the user and keep it out of this change.

6. **Ship or stop.** For changed, ship one change of proven corrections. Reconcile the skill's Verification map rows with the features first. Re-read every changed file, then follow `../../mode/playbooks/opening-a-pr.md`, which commits on a branch and opens a PR only when the request or the Delivery section calls for one. For clean or blocked, open no PR. Report the outcome and the coverage honestly.

Keep concise run notes (features covered, unreachable prerequisites, confirmed drift, outcome) in a scratch location. Do not commit them.
