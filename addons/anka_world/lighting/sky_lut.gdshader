shader_type canvas_item;
render_mode unshaded, blend_disabled;
// Sky-view table for one observer near the ground. Left panel: sun.
// Right panel: moon. U is the azimuth away from the light, 0 to 180
// degrees. V is sqrt(elevation / 90 degrees), horizon first.
// Lengths in kilometres so 32-bit floats keep sub-metre altitude.
// Keep in step with atmosphere.gd, which is the tested reference.

const int STEPS = 32;
const float HALF_PI = 1.5707963;

uniform vec2 panel_size = vec2(96.0, 48.0);
uniform float planet_radius = 6360.0;
uniform float atmosphere_height = 100.0;
uniform vec3 rayleigh = vec3(0.005802, 0.013558, 0.0331);
uniform float rayleigh_height = 8.0;
uniform vec3 mie_scatter = vec3(0.0775);
uniform vec3 mie_extinction = vec3(0.0833);
uniform float mie_height = 1.2;
uniform float mie_anisotropy = 0.8;
uniform vec3 ozone = vec3(0.00065, 0.001881, 0.000085);
uniform float ozone_center = 25.0;
uniform float ozone_width = 15.0;
// A shallow aerosol layer such as marine haze. x: extinction per km at
// the ground. y: scale height in km. z: single-scatter albedo.
uniform vec3 haze = vec3(0.0, 0.35, 0.92);
uniform float stratosphere_scatter = 0.0;
uniform float stratosphere_height = 20.0;
uniform float stratosphere_width = 5.0;
uniform float multiple_scattering = 0.25;
uniform float multiple_height = 14.0;
uniform float multiple_far_height = 36.0;
uniform float multiple_far = 0.03;
uniform vec3 multiple_tint = vec3(0.436, 1.018, 2.485);
uniform float eye_altitude = 0.01;
// Scattering 2 in atmosphere.gd: what comes from all sides, by height and sine of the light, and haze without what it sends straight on.
const int SINES = 20;
const float HEIGHTS[9] = float[9](0.0, 0.3, 0.8, 1.6, 3.0, 6.0, 12.0, 25.0, 60.0);
uniform bool follows = false;
uniform vec3 again[180];
uniform vec3 thin_scatter = vec3(0.0775);
uniform vec3 thin_extinction = vec3(0.0833);
uniform float sun_elevation = 0.8;
uniform float moon_elevation = 0.4;

float chapman(float x, float mu) {
	float c = sqrt(HALF_PI * x);
	return c / ((c - 1.0) * mu + 1.0);
}

// Density-weighted path in km from altitude h to space for an exponential
// layer. Below the local horizon the path is the full chord through the
// perigee minus the part behind the starting point.
float slant(float h, float mu, float scale) {
	float r = planet_radius + h;
	float ahead = scale * exp(-h / scale) * chapman(r / scale, abs(mu));
	if (mu >= 0.0) {
		return ahead;
	}
	float perigee = max(r * sqrt(max(0.0, 1.0 - mu * mu)) - planet_radius, -2.0);
	float chord = 2.0 * scale * exp(-perigee / scale)
			* sqrt(HALF_PI * (planet_radius + perigee) / scale);
	return max(0.0, chord - ahead);
}

// The ozone layer as a thin shell crossed once or twice.
float ozone_path(float h, float mu) {
	float s = (planet_radius + h) * sqrt(max(0.0, 1.0 - mu * mu))
			/ (planet_radius + ozone_center);
	if (s >= 1.0) {
		return 0.0;
	}
	float above = 1.0 - smoothstep(ozone_center - ozone_width, ozone_center + ozone_width, h);
	return ozone_width / max(sqrt(1.0 - s * s), 0.04) * (mu >= 0.0 ? above : 2.0 - above);
}

vec3 light_transmittance(float h, float mu) {
	float shadow = 1.0;
	if (mu < 0.0) {
		float perigee = (planet_radius + h) * sqrt(max(0.0, 1.0 - mu * mu)) - planet_radius;
		shadow = smoothstep(-2.0, 0.0, perigee);
		if (shadow <= 0.0) {
			return vec3(0.0);
		}
	}
	vec3 depth = rayleigh * slant(h, mu, rayleigh_height)
			+ thin_extinction * slant(h, mu, mie_height)
			+ vec3(haze.x * slant(h, mu, haze.y))
			+ ozone * ozone_path(h, mu);
	return shadow * exp(-depth);
}

vec3 all_round(float h, float mu) {
	float u = sqrt(clamp((mu + 0.2) / 1.2, 0.0, 1.0)) * float(SINES - 1);
	int k = min(int(u), SINES - 2);
	int i = 0;
	while (i < 7 && h > HEIGHTS[i + 1]) i++;
	float v = clamp((h - HEIGHTS[i]) / (HEIGHTS[i + 1] - HEIGHTS[i]), 0.0, 1.0);
	int low = i * SINES + k, high = low + SINES;
	return mix(mix(again[low], again[low + 1], u - float(k)), mix(again[high], again[high + 1], u - float(k)), v);
}

vec3 scatter(vec3 view, vec3 light) {
	float r0 = planet_radius + eye_altitude;
	float mu = view.y;
	float top = atmosphere_height - eye_altitude;
	float reach = -r0 * mu + sqrt(r0 * r0 * mu * mu
			+ top * (2.0 * planet_radius + atmosphere_height + eye_altitude));
	float cosine = dot(view, light);
	float g = mie_anisotropy;
	float phase_r = 0.0596831 * (1.0 + cosine * cosine);
	float phase_m = 0.0795775 * (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * cosine, 1.5);
	// Haze droplets are larger and scatter further forward.
	float phase_h = 0.0795775 * 0.36 / pow(1.64 - 1.6 * cosine, 1.5);
	float phase_s = 0.0795775 * 0.51 / pow(1.49 - 1.4 * cosine, 1.5);
	vec3 optical = vec3(0.0);
	vec3 sum = vec3(0.0);
	float previous = 0.0;
	for (int i = 0; i < STEPS; i++) {
		float a = (float(i) + 0.5) / float(STEPS);
		float b = (float(i) + 1.0) / float(STEPS);
		float t = reach * a * a;
		float edge = reach * b * b;
		float dt = edge - previous;
		previous = edge;
		float lift = t * t + 2.0 * r0 * t * mu;
		float r = sqrt(r0 * r0 + lift);
		float h = max(0.0, (eye_altitude * (2.0 * planet_radius + eye_altitude) + lift)
				/ (r + planet_radius));
		float mu_light = clamp((r0 * light.y + t * cosine) / r, -1.0, 1.0);
		float air = exp(-h / rayleigh_height);
		float dust = exp(-h / mie_height);
		float mist = haze.x * exp(-h / haze.y);
		float gas = max(0.0, 1.0 - abs(h - ozone_center) / ozone_width);
		float droplets = stratosphere_scatter * max(0.0, 1.0 - abs(h - stratosphere_height) / stratosphere_width);
		vec3 extinction = rayleigh * air + thin_extinction * dust + vec3(mist + droplets) + ozone * gas;
		vec3 through = exp(-(optical + extinction * dt * 0.5));
		vec3 lit = light_transmittance(h, mu_light);
		vec3 single = rayleigh * air * phase_r
				+ mie_scatter * (dust * phase_m) + vec3(mist * haze.z * phase_h + droplets * phase_s);
		vec3 diffuse = rayleigh * air + thin_scatter * dust + vec3(mist * haze.z);
		vec3 bounced;
		if (follows) {
			bounced = all_round(h, mu_light);
		} else {
			diffuse *= 0.0795775 * multiple_scattering;
			bounced = mix(light_transmittance(h + multiple_height, mu_light),
					light_transmittance(h + multiple_far_height, mu_light), multiple_far) * multiple_tint;
		}
		sum += through * (lit * single + bounced * diffuse) * dt;
		optical += extinction * dt;
	}
	return sum;
}

void fragment() {
	float panel = step(0.5, UV.x);
	float u = fract(UV.x * 2.0);
	float azimuth = clamp((u * panel_size.x - 0.5) / (panel_size.x - 1.0), 0.0, 1.0) * PI;
	float v = clamp((UV.y * panel_size.y - 0.5) / (panel_size.y - 1.0), 0.0, 1.0);
	float elevation = v * v * HALF_PI;
	float source = mix(sun_elevation, moon_elevation, panel);
	vec3 light = vec3(0.0, sin(source), cos(source));
	vec3 view = vec3(sin(azimuth) * cos(elevation), sin(elevation), cos(azimuth) * cos(elevation));
	// Radiance for unit irradiance outside the atmosphere, times pi, so a
	// white surface facing an unattenuated light has radiance one.
	COLOR = vec4(scatter(view, light) * PI, 1.0);
}
