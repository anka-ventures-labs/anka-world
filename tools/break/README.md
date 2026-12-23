# Break a line, see whether the tests notice

Work in progress, saved as it was used on 23 December 2026 for walking, measuring and the room light. Not part of any suite.

    python tools/break/walking.py            # every break in its list, three at a time
    python tools/break/measuring.py near2    # only the named ones
    python tools/break/roomlight.py
    zsh tools/break/more_walking.sh 100 200     # first seed, number of random worlds
    zsh tools/break/more_measuring.sh 1 2 3     # seeds, run side by side

Each copies the part and its tests to a temporary folder, changes one line there and runs the tests. `SURVIVED` means that nothing
noticed. The first line, `unbroken`, must be clean. A line that no longer exists in the code stops the script: update the list.
Needs `godot` 4.7 on the path, and numpy. On merge `60ee9d5` all 91 walking and 126 measuring breaks were noticed.
