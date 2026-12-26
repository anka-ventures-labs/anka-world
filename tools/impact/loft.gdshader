shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled;
uniform float seconds;
uniform float phase;
varying float life;
varying float pulse;
void vertex(){
	float i=float(INSTANCE_ID)+phase;
	float seed=fract(sin(i*3.71)*134.56);
	float a=fract(seed+seconds/(.88+seed*1.2));
	float speed=1.8+seed*2.3;
	float strafe=i*3.8+seconds*1.6;
	vec3 drift=vec3(a*.94+sin(strafe+a*5.)*(.12+.34*a),
					.23+speed*a,cos(strafe*.84)*(.26+.21*a)-.23*a);
	vec3 origin=(MODELVIEW_MATRIX*vec4(drift,1.)).xyz;
	life=a;
	pulse=smoothstep(.05,.87,seconds)*(1.-smoothstep(8.5,11.8,seconds));
	vec2 pos=VERTEX.xy*vec2(.019,.058+seed*.038);
	pos.x+=pos.y*.25*cos(strafe+a*5.);
	POSITION=PROJECTION_MATRIX*vec4(origin.xy+pos,origin.z,1.);
}
void fragment(){
	float mask=1.-smoothstep(.06,.5,length(UV-.5));
	ALBEDO=mix(vec3(1.,.89,.43),vec3(.86,.08,.01),life);
	ALPHA=mask*pulse*(1.-smoothstep(.24,1.,life));
}
