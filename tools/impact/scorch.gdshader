shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled;
float grain(vec2 p){
	p=fract(p*vec2(.103,.097));
	p+=dot(p,p.yx+33.33);
	return fract(p.x*p.y);
}
void fragment(){
	vec2 xy=2.*UV-1.;
	float noise=grain(floor(xy*58.));
	float r=length(xy)+.07*sin(xy.x*15.)*sin(xy.y*13.)+.12*noise;
	float ash=smoothstep(.56,.67,r)*(1.-smoothstep(.67,.9,r));
	ALBEDO=mix(vec3(.016,.013,.012),vec3(.16,.10,.06),ash*noise);
	ALPHA=(1.-smoothstep(.18,1.,r))*(.72+.24*noise);
}
