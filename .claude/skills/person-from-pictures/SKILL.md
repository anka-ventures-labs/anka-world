---
name: person-from-pictures
description: Turn a pack of character pictures (front, side, back, face, hairline sheets with a cast.json) into a dressed, animated 3D person for a game built on Atum World. Use when somebody brings scan packs or character sheets, asks for a new person or character, or says that one does not look like their pictures.
---

# A person from a pack of pictures

Read `tools/people/README.md`, "A person out of pictures", for what each step does and which sheets a pack needs.

1. **Rights first.** Ask who made the pictures, that they show no real person, and that their terms allow a game. Record maker, date, licence and hash.
   Pictures of people and everything made from them stay in the private repository, never in this one. Settings (`NAME.json`) may be public.
2. **Run it.** `python tools/people/make.py NAME PACK`, about 25 minutes on four cores, in the background. One person at a time below 16 GB.
   It needs `ATUM_HUMANS`, and `GODOT`, `STAGE`, `PATTERNS`, `GARMENTCODE` for clothes and drawings; it says what is missing.
3. **Look at `NAME/report.png` yourself**, from every side, beside the pictures, before anybody else does. Then at each `LOOK` and `BROKEN` line. A fault that anybody finds by eye and `proof.py` did not is a missing rule: add it to `RULES` and `LEDGER`, and break it once in `tests/people_tools.py`, in the same change as the mending.
   Numbers that are fine do not make a likeness: ask whether head, neck, shoulders, figure, hairline, brows and ears are theirs.
4. **Put right what is off, in the tool and not in the person.** A value in `NAME.json` helps one; a better `style.py`, `fit` or `figure.py` helps all who come after.
   Only when a picture truly cannot say it, set it by hand and write down why. Then `make.py NAME from STEP`.
5. **Their own clothes** come after the body is accepted: measure them with `outfit.py`, cut in `wardrobe.json`, list in `NAME/look.json`, then `make.py NAME from sew`.
6. Give back: a test on made-up data that fails on the old code, a line in `LESSONS.md` for what cost more than an hour, and the change log.

Pictures win over the sheet of measures when they disagree. Say to the owner what is measured, what is a stand-in, and what nobody has judged.
