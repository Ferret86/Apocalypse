// Height G-buffer pass. Drawn by the proxy sprites that iso_buffers.gd renders into
// a SubViewport sharing the main canvas. Output per screen pixel:
//   R, G  height above ground, 16 bit split (0..128 m)
//   B     reflectivity (puddles, wet ground) for the screen-space reflection pass
//   A     1 where any opaque surface is
shader_type canvas_item;
render_mode unshaded, blend_disabled;

global uniform float iso_wetness;

uniform sampler2D normal_tex : filter_nearest;
uniform sampler2D height_tex : filter_nearest;
uniform sampler2D material_tex : filter_nearest;
uniform float height_range = 128.0;

void fragment() {
	if (texture(TEXTURE, UV).a < 0.5) {
		discard;
	}
	vec2 hrg = texture(height_tex, UV).rg;
	float h = (hrg.r * 65280.0 + hrg.g * 255.0) / 65535.0 * height_range;
	float h16 = clamp(floor(h / 128.0 * 65535.0 + 0.5), 0.0, 65535.0);
	float hi = floor(h16 / 256.0);
	float lo = h16 - hi * 256.0;
	vec3 n = texture(normal_tex, UV).rgb * 2.0 - 1.0;
	float nz = n.y * 0.8660254 + n.z * 0.5;            // world-space normal z
	float up = smoothstep(0.6, 0.9, nz);
	float wetmask = texture(material_tex, UV).g;
	float refl = iso_wetness * up * (0.18 + 0.82 * smoothstep(0.45, 0.7, wetmask));
	COLOR = vec4(hi / 255.0, lo / 255.0, refl, 1.0);
}
