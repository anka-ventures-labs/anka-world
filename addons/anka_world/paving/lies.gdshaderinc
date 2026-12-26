// What lies on each square metre of a town, for shaders of a place's own: water to cut out, roads to colour from the air. finish.gd sets both uniforms with tell_lies(material).
// Ask here and not in the maps that the streets are paved by: those hold what laid.gdshader reads today, in as few channels as it needs, and that changes.
uniform sampler2D anka_lies_map : filter_nearest, repeat_disable, hint_default_black;
// Corner and size in metres.
uniform vec4 anka_lies_frame = vec4(0.0, 0.0, 1.0, 1.0);

// The numbers of FINISH in tools/finish/land.py and LIES in paving.gd.
const int ANKA_NOTHING = 0;
const int ANKA_ROAD = 1;
const int ANKA_PAVEMENT = 2;
const int ANKA_PATH = 3;
const int ANKA_KERB = 4;
const int ANKA_GROUND = 5;
const int ANKA_GRASS = 6;
const int ANKA_WOOD = 7;
const int ANKA_SAND = 8;
const int ANKA_WATER = 9;
const int ANKA_HOUSE = 10;

// At x and z in the world. Nothing beyond the town, or if nobody has set the map.
int anka_lies(vec2 p) {
	vec2 at = (p - anka_lies_frame.xy) / anka_lies_frame.zw;
	if (any(lessThan(at, vec2(0.0))) || any(greaterThan(at, vec2(1.0)))) return ANKA_NOTHING;
	return int(textureLod(anka_lies_map, at, 0.0).r * 255.0 + 0.5);
}
