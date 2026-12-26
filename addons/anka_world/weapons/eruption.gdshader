shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, blend_mix, fog_disabled;

// The texture is scalar fractal noise. Two scales advect and twist through one another.
// No framebuffer copy or external texture files.
uniform sampler2D field : filter_linear_mipmap, repeat_disable;
uniform float time_s;
uniform float floor_y;
varying float clearance;
varying flat vec4 puff;
varying flat vec3 seed;

void vertex() {
	puff = INSTANCE_CUSTOM;
	seed = COLOR.rgb;
	float span = length(MODEL_MATRIX[0].xyz);
	clearance = MODEL_MATRIX[3].y - floor_y + span * dot(VERTEX.xy,vec2(INV_VIEW_MATRIX[0].y,INV_VIEW_MATRIX[1].y));
	MODELVIEW_MATRIX = mat4(vec4(span,0.,0.,0.), vec4(0.,span,0.,0.),
		vec4(0.,0.,span,0.), MODELVIEW_MATRIX[3]);
}

void fragment() {
	vec2 p = UV*2.0-1.0;
	float edge = dot(p,p);
	if (edge > 1.) discard;
	float hot = puff.y;
	float black = puff.w;
	float spin = 6.28318 * puff.x;
	vec2 v = mat2(vec2(cos(spin),sin(spin)),vec2(-sin(spin),cos(spin))) * p;
	vec2 flow = vec2(.028,-.039) * min(time_s,4.0);
	vec2 st = v*.21 + .5 + .26*(seed.xy-.5);
	vec2 curl = vec2(texture(field,st+flow).r, texture(field,.91-st+vec2(.05,.11)-flow*.5).r)-.5;
	vec2 q = .5 + v*.32 + .105*curl + .1*(seed.yz-.5);
	float grain = texture(field,q).r;
	float n = (.54*curl.x+.24*curl.y+.6*(grain-.5));
	float density = .78 - edge + n*1.25;
	float rim = 1. - smoothstep(.57, .99, edge);
	float alpha = smoothstep(-.01,.64,density)*rim*puff.z*smoothstep(-.02,.4,clearance);
	// Light raking across the rolls of soot and a hotter, denser core.
	float relief = grain - texture(field, q + .013*vec2(.45,1.)).r;
	float light = clamp(.58-.34*p.y + .20*p.x + 1.04*relief + .45*n, 0., 1.);
	vec3 ash = mix(vec3(.36,.309,.263),vec3(.81,.776,.689),light);
	vec3 carbon = mix(vec3(.039,.036,.039),vec3(.375,.356,.335),light);
	vec3 smoke = mix(ash,carbon,black);
	float t = clamp(hot*(1.42 - .65*edge + n*1.75 + .53*relief),0.,1.);
	vec3 fire = mix(vec3(.65,.092,.017),vec3(1.,.418,.026),smoothstep(.25,.62,t));
	fire = mix(fire,vec3(1.,.81,.21),smoothstep(.57,.83,t));
	fire = mix(fire,vec3(1.,1.,.92),smoothstep(.796,1.,t));
	vec3 result = mix(smoke,fire,smoothstep(.23,.43,t));
	ALBEDO = OUTPUT_IS_SRGB ? result : pow(result,vec3(2.2));
	ALPHA = alpha;
}
