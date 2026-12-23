shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D rear_view : source_color, filter_linear, repeat_disable;
uniform float curvature;
uniform float night;
// The mesh is the glass's own outline. Otherwise it is cut from a rectangle.
uniform bool shaped;

void fragment() {
	// U runs from right to left on the glass already. V is turned here.
	vec2 axis = vec2(UV.x, 1.0 - UV.y) - 0.5;
	vec2 edge = abs(axis) * vec2(1.68, 1.0) - vec2(0.731, 0.391);
	float radius = length(max(edge, vec2(0.0)));
	if (!shaped && radius > 0.11) discard;
	float border = shaped ? 0.0 : smoothstep(0.06, 0.088, radius);
	float curve = dot(axis, axis);
	vec2 glass_uv = 0.5 + axis * (1.0 - curvature * curve);
	vec3 color = texture(rear_view, glass_uv).rgb;
	// source_color decodes the SDR viewport, but the eye still applies ACES
	// a second time. Approximate its inverse only in the night shadow range.
	// Keep zero at zero and leave channels above 0.045 linear untouched.
	color += night * color * max(vec3(0.0), 0.045 - color) / (0.01 + 3.0 * color);
	float bright = dot(color, vec3(0.2126, 0.7152, 0.0722));
	vec3 tint = vec3(0.93, 0.98, 1.0) * (1.0 - 0.24 * curve) / (1.0 + 0.07 * bright);
	color *= mix(vec3(1.0), tint, smoothstep(0.05, 0.45, bright));
	ALBEDO = mix(color, vec3(0.014, 0.019, 0.024), border);
}
