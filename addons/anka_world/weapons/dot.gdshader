shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, specular_schlick_ggx;
// The glass of a red-dot sight. The dot is light sent back parallel to the bore, so it lies at a direction and not at a
// place on the glass: it stays on the target when the eye moves and is gone when the eye looks past the pane.
// Put it on the surfaces whose material is named `Glass`. The mesh looks along its own -Z, as gun models here do.

uniform vec3 dot_colour : source_color = vec3(1.0, 0.03, 0.015);
uniform float dot_light = 6.0; // in the scene's units of light. A real one has a knob for it
uniform float dot_size = 2.0; // minutes of angle across
uniform vec4 glass : source_color = vec4(0.05, 0.08, 0.08, 0.12);

varying flat vec3 bore;

void vertex() {
	bore = normalize(mat3(MODEL_MATRIX) * vec3(0.0, 0.0, -1.0));
}

void fragment() {
	vec3 way = normalize(mat3(INV_VIEW_MATRIX) * -VIEW);
	float off = length(cross(way, bore));
	float pixel = length(vec2(length(dFdx(way)), length(dFdy(way)))) * 0.7071;
	// Never thinner than two and a half pixels, or it would flicker as the gun moves.
	float wide = max(radians(dot_size / 120.0), pixel * 1.25);
	float lit = (1.0 - smoothstep(wide - pixel * 0.5, wide + pixel * 0.5, off)) * step(0.0, dot(way, bore));
	ALBEDO = glass.rgb * (1.0 - lit);
	ROUGHNESS = 0.03;
	EMISSION = dot_colour * dot_light * lit;
	ALPHA = mix(glass.a, 1.0, lit);
}
