# Where the work stands

- **Works:** the starter scene. Its ground, walls and air are stand-ins with no source.
- **Next:** two contrasting spots and the way between them, from real map data
  (`atum/PLAYBOOK.md`, "Real streets").
- **Given back to Atum World:** nothing yet.
- **Known to be wrong or missing:** everything in `data/place.json` whose `from` says stand-in.

Town drives use solid street geometry, severe impact handoff, breakable masonry and the impact sound kit. Set `destruction` to false in place.json for the previous plain drive. Ordinary starter walls have no procedural windows. A place with drawn window openings uses the fronts integration in `game/addons/anka_world/breaking/pane.md`. Static view captures skip live damage.
