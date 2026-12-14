// River bank edition. Wind is in world XZ. A slow upstream pulse bends
// the shoot, while the tip flutters obliquely around the same resting axis.
uniform float willow_breeze : hint_range(0.0, 1.5) = 1.0;

vec2 canopy_breeze(vec3 world, float weight, vec2 wind, float seconds) {
    float gain = length(wind);
    vec2 axis = wind / max(gain, 0.001);
    float phase = dot(world.xz, vec2(0.16, -0.21)) + seconds * 1.08;
    float wave = 0.53 * sin(phase) + 0.17 * cos(1.73 * phase);
    float flutter = sin(4.1 * phase + world.y * 1.6) * weight;
    return (axis * (0.43 + wave) + vec2(axis.y, -axis.x) * 0.19 * flutter)
        * clamp(gain, 0.0, 1.6) * weight * 0.061 * willow_breeze;
}
vec3 canopy_tint(vec3 world, float weight, vec3 normal, vec2 sun) {
    float boundary = smoothstep(0.18, 0.95, weight);
    float lime = 0.5 + 0.5 * sin(dot(world.xz, vec2(0.91, 0.48)) + world.y * 0.86);
    float edge = smoothstep(-0.08, 0.95, dot(normal.xz, sun) + 0.52 * normal.y);
    vec3 shade = vec3(0.865, 0.938, 0.967);
    return mix(shade, vec3(1.126, 1.068, 0.96), 0.18 * boundary + 0.23 * lime + 0.59 * edge);
}
