shader_type spatial;
// Follow the planks through a split. Chunk geometry stays in crate space.
varying vec3 rest;
varying vec3 n;
uniform vec3 dye : source_color = vec3(.72,.51,.30);
void vertex(){
	rest=VERTEX;
	n=abs(NORMAL);
}
void fragment(){
	bool top=n.y>.72;
	float along=top?rest.z:(n.x>.72?rest.z:rest.x);
	float width=top?.232:.1728;
	float dist=(top?rest.x:rest.y)+width*2.5;
	float plank=floor(dist/width);
	float u=fract(dist/width);
	float seed=fract(sin((plank+8.1)*14.98)*3852.8);
	float k=(u+sin(along*5.7+seed*9.)*.045+sin(along*13.2)*.013)*52.;
	float wood=1.+.07*sin(k)+.04*sin(k*2.9)+.03*sin(k*6.5);
	float shade=mix(.60,1.13,seed);
	float seam=smoothstep(.0,.043,min(u,1.-u));
	float peg=length(vec2(abs(along)-(n.x>.72||top?.377:.538),(u-.5)*width));
	float nail=1.-smoothstep(.008,.013,peg);
	vec3 colour=dye*wood*shade*(.36+.64*seam);
	// Two painted diagonal handling marks on the end boards.
	if (n.x>.72&&abs(rest.z)<.34&&abs(rest.y)<.36){
		float slash=abs(abs(rest.z-.18*rest.y)-.18);
		colour=mix(colour,vec3(.039,.045,.055),.82*(1.-smoothstep(.021,.024,slash)));
	}
	ALBEDO=mix(colour,vec3(.069,.061,.05),nail);
	ROUGHNESS=.77;
}
