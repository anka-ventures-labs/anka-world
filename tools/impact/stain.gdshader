shader_type spatial;
render_mode depth_draw_never, cull_disabled;
varying vec2 tag;
void vertex(){tag=COLOR.rg;}
void fragment(){
	vec2 uv=abs(UV*2.-1.);
	float r=length(uv)+sin(UV.x*18.+tag.y*3.)*.043+cos(UV.y*12.)*.035;
	float oil=(1.-smoothstep(.62,1.,r))*.48;
	float tread=(1.-smoothstep(.7,1.,uv.x))*(.37+.09*sin(UV.x*62.));
	ALBEDO=mix(vec3(.037,.036,.037),vec3(.013,.045,.049),tag.x);
	ALPHA=mix(tread,oil,tag.x);
	ROUGHNESS=mix(.94,.12,tag.x);
}
