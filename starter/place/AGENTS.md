# __NAME__ · instructions for every session

This place is built on Atum World. Read these before planning, in this order:

1. [atum/AGENTS.md](atum/AGENTS.md): the standing rules. They apply here in full.
2. [atum/PLAYBOOK.md](atum/PLAYBOOK.md): how a place is built, and which system already does what.
3. [atum/LESSONS.md](atum/LESSONS.md): what earlier places got wrong, so that nobody pays for it twice.
4. [atum/SOURCES.md](atum/SOURCES.md): where real maps, heights, photographs, scans, motion and sound come from.

`atum/` and `game/addons/anka_world/` are the engine's, pinned by `atum.lock.json`. Never edit them.
`python3 engine.py` tells whether somebody did. A better engine is made in Atum World, tested there
and pinned here.

## This place

- How its streets look comes from a finish pack until somebody has measured them. **Those are stand-ins.** `finish` in `game/data/place.json` names the pack and takes your own values, each with its source.
  `atum/PLAYBOOK.md`, "Finished by default", has the order of work.
- Keep only data, assets and rules of this place here: `game/data/place.json`, its sources in
  [CREDITS.md](CREDITS.md), its story and its tuning.
- [STATE.md](STATE.md) says where the work stands. Update it with every milestone.

## Checks before anything is called done

```sh
python3 engine.py
GODOT=... python3 atum/tools/play/check.py tests/checks.json
mkdir -p build/views && $GODOT --path game --audio-driver Dummy -- --capture "$PWD/build/views"
python3 atum/tools/play/verify_views.py game/data/views.json build/views
python3 atum/tools/play/bar.py game build/views --sheet build/bar.jpg       # what is still bare against the best earlier place
python3 atum/tools/play/compare_views.py build/before build/views --sheet build/changed.png    # with views kept from before the change
```

Then look at the pictures beside photographs of the real place.
