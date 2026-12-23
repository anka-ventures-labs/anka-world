shader_type spatial;
// A scanned stone in open country. stones.gd sets the parameters and gives each stone its tone.
#include "res://addons/anka_world/environment/field.gdshaderinc"

uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
// Red and green the slope, blue how open to the sky: tools/scan_model.py.
uniform sampler2D relief : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
// The scan's own mean colour, so that a place's tone replaces it. Linear, both.
uniform vec3 tone = vec3(0.2, 0.15, 0.1);
// How much of the scan's own hue stays: a stone from one country keeps its grain and loses its rust.
uniform float hue : hint_range(0.0, 1.0) = 0.4;
// Height in the world up to which water keeps stones dark, over how far that fades, and the green that grows there.
uniform float tide = -1000.0;
uniform float splash = 0.5;
uniform vec3 growth : source_color = vec3(0.16, 0.17, 0.09);
// Everything wet, 0 to 1.
uniform float rain : hint_range(0.0, 1.0) = 0.0;

varying vec3 at;
varying flat vec3 wanted;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wanted = INSTANCE_CUSTOM.rgb;
}

void fragment() {
	vec3 scan = texture(colour, UV).rgb;
	vec3 side = texture(relief, UV).rgb;
	vec3 grey = vec3(dot(scan, vec3(0.2126, 0.7152, 0.0722)));
	float light = dot(tone, vec3(0.2126, 0.7152, 0.0722));
	vec3 own = mix(grey / light, scan / tone, hue);
	vec3 base = min(own * wanted, vec3(0.9));
	// Uneven, since every stone holds water its own way.
	float uneven = 0.35 * splash * (grey.r / light - 1.0);
	float soaked = 1.0 - smoothstep(tide - 0.3 * splash, tide + splash, at.y + uneven);
	float green = 1.0 - smoothstep(tide - 0.6 * splash, tide + 0.2 * splash, at.y - uneven);
	base = mix(base, growth * (0.5 + 0.5 * grey / light), 0.6 * green);
	float wet = max(soaked, rain);
	ALBEDO = base * mix(1.0, 0.5, wet);
	ROUGHNESS = mix(0.92, 0.42, wet);
	SPECULAR = 0.4;
	NORMAL_MAP = vec3(side.rg, 1.0);
	vec2 field = anka_field_surface(at, (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 cover = anka_field_occlusion(field.x, field.y);
	AO = cover.x * side.b;
	AO_LIGHT_AFFECT = cover.y;
}
