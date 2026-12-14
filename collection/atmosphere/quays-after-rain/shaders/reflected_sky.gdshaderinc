// Low-frequency reflected skylight. Godot Compatibility's solid-color background
// supplies no sky radiance for the imported polished metal and greenhouse panes.
global uniform vec3 brumere_sky;
global uniform vec3 brumere_horizon;
global uniform vec3 brumere_key_light;
global uniform vec3 brumere_twilight;
global uniform vec2 brumere_sun_bearing;
global uniform vec2 brumere_surface_wind;

vec3 town_sky_reflection(vec3 ray, float incidence, vec3 base, float metallic, float roughness, float opening) {
	float blur = roughness * roughness;
	float arch = smoothstep(-.16-.30*blur, .57+.32*blur, ray.y);
	float sunward = .5+.5*dot(ray.xz, brumere_sun_bearing);
	vec3 radiance = mix(brumere_horizon*.27, brumere_sky*(.70+.25*arch), arch);
	radiance += brumere_twilight * sunward*sunward * exp(-2.7*abs(ray.y))*(.85-.24*blur);
	vec3 f0 = mix(vec3(.037), base, metallic);
	vec3 fresnel = f0 + (max(vec3(1.-blur),f0)-f0) * pow(1.-clamp(incidence,0.,1.),5.);
	return radiance*fresnel*(.17+.83*opening)*(.98-.48*blur)*(1.0 + 0.24 * metallic);
}
