// Standalone three-point train lighting for the public collection.
// Provide each carriage's lantern centre in world metres. RGB lanes indicate
// independent intensities, in train order. Leave dark for an unlit train.
uniform vec3 brumere_car_lamps = vec3(0.0);
uniform vec3 carriage_centres[3];
vec3 coach_bounce(vec3 wall, vec3 facing, vec3 pigment, bool gamma_output) {
    float illumination = 0.0;
    for (int i = 0; i < 3; i++) {
        vec3 ray = carriage_centres[i] - wall;
        float r2 = max(0.0625, dot(ray, ray));
        float cos_theta = max(0.0, dot(facing, ray * inversesqrt(r2)));
        float falloff = (1.0 - smoothstep(6.25, 30.25, r2)) / (1.0 + 1.6 * r2);
        illumination += brumere_car_lamps[i] * cos_theta * falloff;
    }
    vec3 bounce = pigment * vec3(0.66, 0.32, 0.095) * illumination;
    return gamma_output ? sqrt(pigment * 0.19 + bounce) - sqrt(pigment * 0.19) : bounce;
}
