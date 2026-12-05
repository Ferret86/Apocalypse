// Baked ground shadow of an asset, multiplied onto the ground layer.
// Fades out with the sun, so at night only the point lights matter.
shader_type canvas_item;
render_mode unshaded, blend_mul;

global uniform float iso_shadow_strength;

void fragment() {
	float a = texture(TEXTURE, UV).a;
	COLOR = vec4(vec3(1.0 - a * 0.85 * iso_shadow_strength), 1.0);
}
