shader_type spatial;
uniform vec2 fatigue = vec2(0.);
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
	float damage=rest.x<0. ? fatigue.x : fatigue.y;
	if (damage>0. && rest.y<3.) {
		vec2 p=vec2(abs(rest.x)-2.55,rest.y-1.25);
		float split=abs(p.x-.045*sin(13.*floor(p.y/.13))-.07*p.y);
		float crack=1.-smoothstep(.006,.026,split);
		float area=1.-smoothstep(.4*damage,1.21*damage,length(p));
		ALBEDO*=1.-area*(.33+.62*max(crack,1.-seam));
	}
	ROUGHNESS=.89;
}
