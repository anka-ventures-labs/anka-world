# Atum World · standing rules

For every session, agent and person who works on Atum World or on a place built with it. They hold
without being repeated in a prompt. An explicit instruction from the owner comes first, then these, then a
place's own notes. A place carries a pinned copy in `atum/`.

## What this is for

One set of engines, assets, tools and lessons from which any place, era or season can be made at the same quality or
better, and which gets better with each place that is made. The bar is reality in motion, seen at walking and
driving speed. An older renderer or an earlier place is never the bar.

## 1. Use what is shared

- Before planning a feature read the system table in [PLAYBOOK.md](PLAYBOOK.md), then the README of the module.
  Then look at what the [gap list](PLAYBOOK.md#not-here-yet) says exists in an earlier place.
- Never copy a system into a place to change it. Give it a setting, or change it here.
- A place is data, assets and rules of its own. Its names, coordinates, traffic side, language, currency, plants, cars and story
  never appear in a shared module.
- One definition for each thing. What is drawn, what stops a body, where a hand goes and what is heard come from it.
- Nothing shared fits? Look for a maintained open project, a Godot feature and a free dataset before writing one, and
  note what was considered and why it was not used.

## 2. Start from the real thing

- Every visible thing begins with a photograph, video, scan, survey, dataset or published dimension of the real one.
  **Use the source, do not look at it and then guess.** Solve the camera, trace the edge, sample the colour, read the
  height, time the motion, take the recording.
- Write the source beside the number: measured, stand-in, estimated or reference only. A stand-in is a debt and is listed.
- Prefer, in this order: the place's own open data, a cleared scan or recording of the same kind of thing, a construction
  from photographs and specifications. Making it up comes last and says so.
- Compare the drawn frame with a photograph through the same camera before calling anything finished.
- [SOURCES.md](SOURCES.md) says where real things come from and under which terms.

## 3. Give back, always

- Every improvement ends with one of two lines in the change log: what went into Atum World, or why it stays in the
  place and which second use would move it.
- Something moves here with a test on invented data, a second context unlike the first, its cost, its limits and a README
  entry. Then the place pins that commit. The engine merges first, the place second.
- A lesson that cost more than an hour goes into [LESSONS.md](LESSONS.md) in the same change.
- Cleared assets that another place could use are given back with their credits.

## 4. Working first, then hard

- Make the smallest real path run end to end, then harden what it exposed. No speculative frameworks.
- Quality is not a later pass: a reusable thing is built properly once, without shortcuts.
- The player always has the upper hand. Nobody gets stuck: others give way, walls are slid along, reset always gets out,
  a self-driving car finds its way back, and a fade is the last resort.

## 5. Evidence

- Done means it ran in the built game. Tests, fixed views in both quality levels, and motion looked at in motion.
- Report what failed, what was skipped and what nobody has judged. A test that skips hard cases must count them.
- Every new test is seen failing on the old code or on a fault put in by hand.
- Measure cost on the target machine, before and after, in turns. Give a range, and call noise noise.
- One independent review for each finished batch, by someone who did not build it, plus one look at the fixes.

## 6. Rights and care

- Publicly visible is not free to use. Record maker, address, date, licence and hash before the first use. When terms are
  unclear, use it as reference only or not at all.
- Photographs that only carry measurements stay out of Git and out of builds. So do private pictures, personal data and secrets.
- No paid asset or hosted service without the owner's yes. Do not script downloads from sites that refuse them.
- Never replace a player's installed app or saved trip. Install beside it, on a copy of the save.
- Do not release, publish or widen the map without the owner's yes.

## Working here

- Branch from main, one pull request for each finished outcome, never a push to main. Merge when the checks of the current
  commit are green.
- Several projects build here at once. Fetch first, read the open pull requests, and say in yours which module you own.
- `GODOT=/path/to/godot tests/run.sh` runs its five parts beside each other, or one that you name. It must end without a failure, and without a `SKIP` for anything you touched.
- `addons/anka_world` runs in any Godot 4.7 project without the rest of this repository. Metres, seconds, radians, Y up,
  forward is -Z. No editor plugin, no autoload, no game content.
- Write for somebody who takes over tomorrow: what it does, how to use it, what it costs, what it cannot do.
