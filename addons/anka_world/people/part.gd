extends Resource
## One thing a person is made of: a body, a garment, a hairstyle, an
## accessory or a set of clips. tools/people/godot/pack.gd writes them.

## Kind, name, slot, bones, textures and measures, as the maker wrote them.
@export var about := {}
## Surface name to {arrays, shapes: {name: arrays}, lods: {edge length: indices}}.
@export var surfaces := {}
## Body: for each surface vertex the vertex of the shared body it came from.
@export var ids := {}
## Garment: one byte for each vertex of the shared body, 1 where it hides skin,
## and how far that skin lies from the garment's edges in millimetres.
@export var cover := PackedByteArray()
@export var rim := PackedByteArray()
@export var clips: AnimationLibrary
