shader_type spatial;
// Skin and cloth of the arms that hold a weapon. One picture says how rough it is (red), how much of it is skin (green) and how open it
// lies (blue). Skin lets a little light through, where the renderer can do that: Forward+ alone.
render_mode cull_back;
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D surface : filter_linear_mipmap_anisotropic;
uniform vec3 sleeve : source_color = vec3(1.0); // tints the cloth alone
uniform float scatter = 0.25;
uniform float nearest = 0.08; // metres. Nothing of the arms is drawn closer to the eye than this
uniform float depth = 1.0; // of the relief

void fragment() {
	if (length(VERTEX) < nearest) discard;
	vec3 look = texture(surface, UV).rgb;
	ALBEDO = texture(colour, UV).rgb * mix(sleeve, vec3(1.0), look.g);
	NORMAL_MAP = texture(relief, UV).rgb;
	NORMAL_MAP_DEPTH = depth;
	ROUGHNESS = look.r;
	SPECULAR = mix(0.3, 0.4, look.g);
	AO = look.b;
#if CURRENT_RENDERER == RENDERER_FORWARD_PLUS
	SSS_STRENGTH = scatter * look.g;
#endif
}
