shader_type spatial;
uniform sampler2D tar : source_color, filter_linear_mipmap, repeat_enable;
uniform bool freeway;
varying vec2 p;
void vertex(){p=(MODEL_MATRIX*vec4(VERTEX,1.)).xz;}
void fragment(){
	float g=texture(tar,p*.26).r;
	float m=texture(tar,p*.074).g;
	float w=texture(tar,p*vec2(.12,.011)).b;
	float a=clamp(fwidth(p.x)*.45,.004,.18);
	float x=abs(p.x);
	float tire=1.-smoothstep(.10,.48,abs(abs(mod(p.x+1.8,3.6)-1.8)-.82));
	float lane=(1.-smoothstep(.065-a,.065+a,abs(x-1.80)))*step(5.8,mod(p.y,9.));
	float side=1.-smoothstep(.086-a,.086+a,abs(x-5.48));
	vec3 color=vec3(.18,.189,.20)*(.89+.63*g+.29*m+.45*w-.1*tire);
	if(freeway) color=mix(color,vec3(.82,.81,.74),clamp((lane+side)*(.61+g),0.,1.));
	ALBEDO=color;
	ROUGHNESS=.81+g*.18;
}
