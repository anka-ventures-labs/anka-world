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
## Trousers: the same two without the surface `band`, the made-up cloth above
## the waistband, which is left off when no top is worn over them.
@export var cover_low := PackedByteArray()
@export var rim_low := PackedByteArray()
## Garment: how far it lies off the bare skin at each vertex of the shared body,
## in quarters of a millimetre.
@export var off := PackedByteArray()
## Garment: which way is out, away from the wearer, at each vertex of the cloth.
## A strap moves that way to make room, tucked cloth moves against it. The
## normal will not do, because a turned edge faces back.
@export var out := PackedVector3Array()
@export var clips: AnimationLibrary
