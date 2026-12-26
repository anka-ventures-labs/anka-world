shader_type spatial;
varying vec3 rest;
varying vec3 side;
void vertex(){ rest=VERTEX; side=abs(NORMAL); }
void fragment(){
	vec2 uvw=vec2(side.x>.8 ? rest.z : rest.x,rest.y)/vec2(.34,.13);
	uvw.x+=.5*mod(floor(uvw.y),2.);
	vec2 edge=abs(fract(uvw)-.5);
	float seam=1.-smoothstep(.436,.5,max(edge.y,edge.x*.915));
	float r=fract(sin(dot(floor(uvw),vec2(15.13,7.94)))*4283.1);
	vec3 tile=mix(vec3(.34,.099,.05),vec3(.62,.26,.102),r);
	if (rest.y>=6.9 || rest.z>.006 || side.y>.9){ tile=vec3(.74,.58,.38); seam=1.; }
	if (rest.z<-.261 && rest.y>3.) { tile=vec3(.39,.329,.28) * (.84+.16*r); seam=1.; }
	ALBEDO=mix(vec3(.335,.237,.19),tile,seam);
	ROUGHNESS=.89;
}
