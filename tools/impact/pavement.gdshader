shader_type spatial;
uniform sampler2D tar : source_color, filter_linear_mipmap, repeat_enable;
varying vec2 p;
void vertex(){p=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;}
float band(float x,float w,float aa){return 1.-smoothstep(max(0.,w-aa),w+aa,abs(x));}
void fragment(){
	float aa=clamp(length(fwidth(p))*.43,.002,.35);
	vec3 g=texture(tar,p*.21).rgb;
	float k=texture(tar,vec2(p.x*.035,p.y*.006)).r;
	float mottled=texture(tar,p*.053).r;
	vec3 dark=mix(vec3(.11,.119,.129),vec3(.29,.282,.26),clamp(g.r*2.+mottled*.55,0.,1.));
	float curb=smoothstep(4.,5.32,abs(p.x))*step(10.,p.y);
	dark*=1.-.49*curb;
	float median=(band(p.x+2.39,.063,aa)+band(p.x+2.15,.063,aa))*smoothstep(11.9,12.,p.y);
	float strip=(band(abs(p.x)-4.35,.068,aa)+band(p.x-2.27,.058,aa)*step(2.,mod(p.y,6.)))*step(12.,p.y);
	float crossroad=step(10.,p.y)*step(p.y,11.93)*band(mod(p.x+.4,.86)-.43,.25,aa)*step(abs(p.x),4.35);
	strip+=crossroad+band(p.y-12.95,.16,aa)*step(-2.18,p.x)*step(p.x,4.35);
	float turn=step(p.y,9.)*step(2.1,p.y)*step(6.75,abs(p.x));
	median+=turn*(band(p.y-5.3,.075,aa)+band(p.y-5.53,.075,aa));
	float smudge=clamp((g.r*2.1+mottled*.47),.14,.84);
	dark*=1.-band(abs(p.x)-.86,.29,.28)*(.095+.4*k);
	dark=mix(dark,vec3(.93,.64,.18),min(1.,median)*smudge*1.4);
	dark=mix(dark,vec3(.91,.913,.88),min(1.,strip)*smudge*1.35);
	ALBEDO=dark;
	ROUGHNESS=.84;
}
