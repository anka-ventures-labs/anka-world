# reacting

People who can be hit. They rock, step to catch themselves, fall, get up the way they lie, hold where it hurts, limp and die. Nothing is random.
Who limps, who dies and who stays down says `bears.gd`, or the game.

| File | Does |
| --- | --- |
| `body.gd` | One person: walks, takes blows, falls, gets up. This is what a game uses |
| `bears.gd` | What a wound, a blast or a car does to somebody, where a game has nothing of its own to say. `body.bears = mine` with `felt(body, blow, part)` and `new_life()`, or `null` |
| `flinch.gd` | Pain for a moment: a hand on the belly, or bent down over the leg |
| `ragdoll/` | [godot-active-ragdoll](https://github.com/DanilKhmyrov/godot-active-ragdoll) 09c62fd, MIT: the physical body, its muscles, its balance. Not edited by hand, see [tools/reacting](../../../tools/reacting) |

```gdscript
const Body := preload("res://addons/anka_world/reacting/body.gd")
var body := Body.new(who, skeleton, load("res://assets/walkers/rocketbox/clips.res"))    # who: a CharacterBody3D, the skeleton somewhere under it
who.add_child(body)

func _physics_process(dt): body.go(want, dt)              # want: metres a second. Walks, stumbles, plays the clips

var part := body.hit(hit.position, hit.direction, 2.0 * hit.energy / hit.speed)    # newton seconds. Says which part it was
body.pain(part, 1.0)
body.limp = "HurtLeg"                                     # or "HurtStomach", "HurtBadly"
body.fall(push); body.die(push); body.rise(); body.reset()
body.fell.connect(...); body.stood_up.connect(...); body.died.connect(...)
```

A blow on the head kills from 60 J on, whatever it comes from. ESTIMATE

`body.struck(blow)` is all of it at once, for whoever speaks as [blow.gd](../blow.gd) says: `weapons/lands.gd` for shots, blades and grenades, `streets/bumps.gd` for cars. A car's front takes the whole body
along for as long as it touches, so somebody flies as far as measured people do: 15 m at 50 km/h, where a published case has 16.

What a ray or a blade meets carries the person as `reacting`: `hit.collider.get_meta("reacting")`. That is the character while they stand and
one of 15 limbs while they are physical, so:

- **Rays need both layers**, the character's and `body.layer` (layer 10 unless you set it). With the first alone one shoots through anybody who
  was just hit, or lies.
- **Count a person once for each swing** of a blade or a club. The first touch turns one body into fifteen, and the blade goes on through them.
  `tools/weapons/range_people.gd` shows how.

## Needs

- **Jolt**, like `breaking`.
- A skeleton with Godot's humanoid bone names, facing +Z, in metres. Its bones may rest along the limbs or unturned. Neck, shoulders and toes may be missing.
- Nothing scaled, neither the character nor the model under it: the feet jump at each blow and float while the body is physical. Somebody of another size
  needs a skeleton of that size.
- An `AnimationLibrary` with `Idle`, `Walk`, `Run`, and what there is of `Up…`, `HurtLeg`, `HurtStomach`, `HurtBadly`. The clips of
  `assets/walkers` are made for unturned bones and for bodies of common build.

## How hard is a blow

| Newton seconds | What it is | What it does at `drama` 1 |
| --- | --- | --- |
| 3 to 12 | A bullet, pistol to big rifle | Rocks what it meets by some centimetres. **No bullet pushes anybody over.** Films lie |
| 10 to 30 | A punch, a club | The same, more of it |
| 34 to 135 | A shove | Steps to catch it |
| Above | A car, a blast near by | Trips after a few steps, or is off their feet |

`drama` multiplies all of it, also what `fall` and `die` are given, for a game that wants more. People who are shot go down from pain and wounds, so use `pain`, `limp`, `fall` and `die`.

## What is real and what is not

| | From |
| --- | --- |
| Getting up, two ways each from the front, a side and the back | Recorded people, CMU 140. The one that starts most like they lie is taken |
| Limping, hand on the belly, bent over the leg | Recorded people, CMU 91 and 77. Actors, not patients |
| Walk, run, standing | Recorded people, Microsoft Rocketbox |
| First step 0.2 s after a push | A study found 0.25 s on average, 0.16 at the earliest. **Read in a search result, the paper was not open to us** |
| Falling | Physics. Hips are down 0.6 to 0.7 s after a hard shove. A recorded fall from a pulled rug takes 0.4 s from when they sink, a study names 0.72 s after losing balance (from a search result too) |
| When one steps and when one falls, how arms fly out and reach for the ground, how firm muscles are | **Set by eye** by the maker of the ragdoll, and the head by us |
| How long pain lasts | **Set by eye** |

## Cost

One slow computer without a graphics card, median of a tick, for each person: standing 0.07 ms, physical 0.3 ms, falling 0.3 ms, lying 0.25 ms,
the blow itself 0.9 ms once. Nobody has measured it on the target machine. Two seconds after the last blow a body is only drawn again.
Those who lie stay physical until they get up or are removed.

## Looked at before

Three projects got the same blows in newton seconds on the same person, except the last:

- [Kickback](https://github.com/blugart-dev/kickback) (MIT): a shove of 200 newton seconds from the side bends the neck and the feet never move. Falling is a throw of
  dice, which was off. Its own audit says that the feet carry nothing and advises to write the muscles anew.
- [EMIL](https://github.com/temabot41-dev/emil-ragdoll) (MIT): not tried. It brings a physics engine of its own, does not touch the scene and cannot get up yet, says its author.
- godot-active-ragdoll (MIT): steps, reaches for the ground, gets up along a clip. Taken, with 17 changes: limbs need not lie along their
  bones, nobody steps before a human could, a rise that is broken off leaves nothing behind, no global names, and its invented crawl is left out.

## Cannot

- Push other people or cars. Limbs are stopped by what is on layer 1, people who stand there too, and nobody feels that.
- Keep both feet planted before the first step: a hard shove drags them by up to 9 cm, for the leg is too short for a body that leans so far.
- Show the blow itself while pain is shown: from the belt up one sees the recording then.
- Step over things, hold on to something, or fall down stairs believably. Not tried.
- Get up where there is no room, as under a table or with somebody standing on the spot. They lie on and try again twice a second, and `rise` says false.
- Set the feet right on a slope, or be turned over by somebody.
- Show blood, wounds or a face in pain, or make a sound.
- Slow down with a game's own slow motion. Use `Engine.time_scale`.
