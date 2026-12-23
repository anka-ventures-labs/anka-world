shader_type spatial;
// A car's mirror. The picture behind is drawn in a small view of its own. See mirrors.gd.
render_mode unshaded, cull_disabled;
uniform sampler2D rear_view : source_color, filter_linear, repeat_disable;
// How much a curved glass gathers in.
uniform float curvature;
uniform float night;

void fragment() {
	vec2 axis = vec2(UV.x, 1. - UV.y) - .5;
	float curve = dot(axis, axis);
	vec3 color = texture(rear_view, .5 + axis * (1. - curvature * curve)).rgb;
	// The picture went through the tone curve once and goes again. Lift the dark end by about what the second pass takes.
	color += night * color * max(vec3(0.), .045 - color) / (.01 + 3. * color);
	ALBEDO = color * vec3(.93, .98, 1.) * (1. - .24 * curve);
}
