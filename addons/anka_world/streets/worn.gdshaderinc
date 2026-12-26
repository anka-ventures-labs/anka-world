// How light a real road is, place by place: patches, trenches, oil, the darker lanes. tools/streets/worn.py reads it off a photograph, worn.gd hands it over.
// anka_worn(vec2(metres along the road, metres left of its middle)) is a share to multiply the colour of the asphalt by. 1 without a sheet.
uniform sampler2DArray anka_worn_sheet : filter_linear_mipmap_anisotropic, repeat_disable;
// Where the sheet begins and how much of the road it holds, half its width, and metres of road in one layer.
uniform vec4 anka_worn_road = vec4(0.0, 0.0, 1.0, 1.0);
// Layers, the share of a layer that is its own, and the share before that.
uniform vec3 anka_worn_layers = vec3(1.0, 1.0, 0.0);
uniform float anka_worn_strength : hint_range(0.0, 2.0) = 1.0;

float anka_worn(vec2 at) {
	float long = anka_worn_road.y;
	if (long <= 0.0) return 1.0;
	// Beyond either end the road goes on as its own mirror image: nobody has photographed it, and it neither stops nor jumps.
	float on = mod(at.x - anka_worn_road.x, 2.0 * long);
	on = min(on, 2.0 * long - on);
	float layer = min(floor(on / anka_worn_road.w), anka_worn_layers.x - 1.0);
	vec2 spot = vec2(anka_worn_layers.z + (on / anka_worn_road.w - layer) * anka_worn_layers.y, 0.5 - 0.5 * at.y / anka_worn_road.z);
	// By hand, for the place jumps where a layer ends.
	vec2 size = vec2(anka_worn_layers.y / anka_worn_road.w, 0.5 / anka_worn_road.z);
	float light = textureGrad(anka_worn_sheet, vec3(spot, layer), dFdx(at) * size, dFdy(at) * size).r * 255.0 / 128.0;
	return max(0.0, mix(1.0, light, anka_worn_strength));
}
