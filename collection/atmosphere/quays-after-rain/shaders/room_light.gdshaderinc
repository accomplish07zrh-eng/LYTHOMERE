// Brumère's room-light survey. Each 1 m cell contains up to four actual fixture IDs.
uniform sampler2D room_grid : repeat_disable, filter_nearest;
uniform sampler2D room_emitters : repeat_disable, filter_nearest;
global uniform vec4 brumere_shifts;
global uniform float brumere_lamplight;

vec3 town_room_light_ids(vec3 p, vec3 n, ivec4 ids) {
	vec3 light = vec3(0.);
	for (int i=0; i<4; i++) {
		int id = ids[i];
		if (id == 0) { break; }
		vec4 source = texelFetch(room_emitters,ivec2(0,id),0);
		vec4 beam = texelFetch(room_emitters,ivec2(1,id),0);
		vec4 schedule = texelFetch(room_emitters,ivec2(2,id),0);
		vec3 towards = source.xyz-p;
		float d2 = dot(towards,towards);
		float range2 = source.w*source.w;
		if (d2 >= range2) { continue; }
		vec3 dir = towards * inversesqrt(.015+d2);
		float aperture = .055+.945*smoothstep(-.20,.77,dot(-dir,beam.xyz));
		float gain = brumere_shifts[int(schedule.x+.1)];
		float floor_mask = smoothstep(schedule.z-.065,schedule.z-.004,p.y);
		float power = floor_mask * (.05+brumere_lamplight*(.21+.79*gain)) * beam.w * (1.-smoothstep(.47*range2,range2,d2));
		light += mix(vec3(1.,.75,.54),vec3(1.,.53,.29),schedule.y) * power * aperture * (.055+.945*max(0.,dot(n,dir))) / (.48+d2);
	}
	return light;
}

vec3 town_room_light(vec3 p, vec3 n) {
	vec2 uv = (p.xz + vec2(84.,83.)) / vec2(178.,150.);
	ivec4 ids = ivec4(texture(room_grid, uv)*255.+.5);
	return town_room_light_ids(p, n, ids);
}
