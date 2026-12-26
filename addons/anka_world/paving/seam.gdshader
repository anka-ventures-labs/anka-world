shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// Long cracks in asphalt, open or sealed with a band of bitumen, as ribbons over the road: too thin and too long for a scan or a map. seams.gd builds them.
#include "../vegetation/vegetation.gdshaderinc"
#include "../weather/wet.gdshaderinc"
#include "../finite.gdshaderinc"
varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Nearer to the eye by a share of the way, which a depth buffer can tell apart at any distance.
	vec4 seen = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	seen.xyz *= 1.0 - 0.0015;
	POSITION = PROJECTION_MATRIX * seen;
}

// UV: metres across from the middle, and along. UV2: how wide it is, metres, and 1 where it was sealed.
void fragment() {
	if (!anka_somewhere(at)) discard;
	float wide = UV2.x, sealed = UV2.y;
	float pixel = anka_bounded(max(length(dFdx(at.xz)), length(dFdy(at.xz))));
	float across = max(anka_bounded(fwidth(UV.x)), 1e-4);
	// Nobody pours a straight edge, and no crack is as wide here as there.
	float rag = anka_patch(vec2(UV.y, 3.0 + UV2.x * 50.0), 0.16, 81u) * 0.7 + anka_patch(vec2(UV.y, 9.0), 0.06, 82u) * 0.3;
	float own = wide * mix(mix(0.25, 1.35, rag), mix(0.8, 1.2, rag), sealed);
	float half_ = own * 0.5;
	// Thinner than a pixel it gets paler, not wider.
	float cover = clamp((half_ - abs(UV.x)) / across + 0.5, 0.0, 1.0) * min(1.0, own / across);
	// Cracks close up for a hand or two, and bitumen wears through where tyres run.
	float gone = anka_patch(vec2(UV.y, 21.0), 0.7, 83u);
	cover *= mix(smoothstep(0.2, 0.34, gone), smoothstep(0.08, 0.2, gone), sealed);
	vec3 colour = mix(vec3(0.012, 0.011, 0.010), vec3(0.050, 0.050, 0.051) * mix(0.8, 1.4, anka_patch(anka_finite(at).xz, 0.5, 84u)), sealed);
	ALBEDO = colour * (1.0 - 0.3 * wet);
	ALPHA = cover * mix(0.85, 0.94, sealed);
	// Old bitumen is dull. The sky in it made a grey band out of a black one.
	ROUGHNESS = mix(mix(1.0, 0.8, sealed), 0.2, wet * sealed);
	SPECULAR = mix(0.02, mix(0.12, 0.45, wet), sealed);
}
