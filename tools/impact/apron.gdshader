shader_type spatial;
uniform sampler2D stone : repeat_enable,filter_linear_mipmap;
varying vec2 p;
void vertex(){p=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;}
float line(float d,float w,float aa){
	return 1.-smoothstep(max(0.,w-aa),w+aa,abs(d));
}
void fragment(){
	float aa=clamp(length(fwidth(p))*.45,.002,.5);
	float grain=texture(stone,p*.065).r;
	float grout=texture(stone,p*.012).r;
	float large=texture(stone,p*.00065).r;
	vec2 a=abs(p);
	float tone=.065+.036*(large-.5)+.012*(grout-.5)+.11*(grain-.5);
	float joint=max(line(mod(p.x+3.,6.)-3.,.014,aa),line(mod(p.y+3.,6.)-3.,.014,aa));
	vec3 tar=vec3(.94,1.,1.07)*tone*(1.-joint*.29);
	float lanes=line(a.x-3.55,.065,aa)+line(a.x-3.8,.035,aa);
	float ticks=line(a.x-4.20, .20,aa)*line(mod(p.y+.5,1.)-.5,.04,aa);
	float grid=line(mod(p.y+2.5,5.)-2.5,.046,aa)*line(a.x-4.60,.6,aa);
	float marks=clamp(lanes+ticks+grid,0.,1.)+line(a.x-10.,.05,aa);
	float stripe=line(a.x-5.52,.105,aa);
	float wear=smoothstep(.03,.45,grain*.7+grout*.3);
	tar=mix(tar,vec3(.72,.72,.65),min(1.,marks)*wear*.76);
	tar=mix(tar,vec3(.95,.33,.03),stripe*wear);
	float tread=texture(stone,vec2(p.x*.05,p.y*.0009)).r;
	tar*=1.-.32*line(a.x-.8,.32,aa+.35)*tread;
	ALBEDO=tar;
	ROUGHNESS=.82+.12*grain;
}
