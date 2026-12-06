class_name IsoBuffers
extends Node
## Height G-buffer for screen-space shadows and reflections.
##
## Every IsoSprite gets a lightweight proxy sprite on visibility layer 2 that draws
## its height (and wetness reflectivity) with iso_gbuffer.gdshader. A SubViewport
## that shares the main World2D renders only that layer, at reduced resolution,
## with the same canvas transform as the main view. iso_lit.gdshader and
## post_reflect.gdshader read the result through the global 'iso_gbuffer'.

const GBUFFER_SHADER := preload("res://shaders/iso_gbuffer.gdshader")
const PROXY_LAYER := 1 << 1          # visibility layer 2

@export_range(0.25, 1.0) var resolution_scale := 0.5
@export_range(0, 32) var shadow_steps := 10   ## 0 disables screen-space shadows

static var instance: IsoBuffers

var proxies: Node2D
var _viewport: SubViewport


func _enter_tree() -> void:
	instance = self


func _exit_tree() -> void:
	if instance == self:
		instance = null


func _ready() -> void:
	var main := get_viewport()
	main.canvas_cull_mask &= ~PROXY_LAYER

	_viewport = SubViewport.new()
	_viewport.name = "GBuffer"
	_viewport.world_2d = main.world_2d
	_viewport.canvas_cull_mask = PROXY_LAYER
	_viewport.transparent_bg = true
	_viewport.disable_3d = true
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_viewport.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(_viewport)

	proxies = Node2D.new()
	proxies.name = "GBufferProxies"
	proxies.y_sort_enabled = true
	proxies.visibility_layer = PROXY_LAYER

	RenderingServer.global_shader_parameter_set("iso_gbuffer", _viewport.get_texture())
	set_shadow_steps(shadow_steps)


## The proxy container must live in the same canvas as the world sprites.
func attach_to_world(world: Node) -> void:
	if proxies.get_parent():
		proxies.get_parent().remove_child(proxies)
	world.get_parent().add_child(proxies)


func set_shadow_steps(value: int) -> void:
	shadow_steps = value
	RenderingServer.global_shader_parameter_set("iso_ss_steps", value)


## Called by IsoSprite: create the G-buffer proxy for one asset.
func add_proxy(owner_sprite: Sprite2D, textures: Dictionary, height_range: float) -> Sprite2D:
	var p := Sprite2D.new()
	p.texture = owner_sprite.texture
	p.centered = false
	p.offset = owner_sprite.offset
	p.position = owner_sprite.position
	p.z_index = owner_sprite.z_index
	p.z_as_relative = owner_sprite.z_as_relative
	p.visibility_layer = PROXY_LAYER
	p.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	# one material per asset (textures only), so proxies of the same asset can batch
	var m: ShaderMaterial = textures.get("_proxy_material")
	if m == null:
		m = ShaderMaterial.new()
		m.shader = GBUFFER_SHADER
		m.set_shader_parameter("normal_tex", textures["normal"])
		m.set_shader_parameter("height_tex", textures["height"])
		m.set_shader_parameter("material_tex", textures["material"])
		m.set_shader_parameter("height_range", height_range)
		textures["_proxy_material"] = m
	p.material = m
	proxies.add_child(p)
	return p


func _process(_delta: float) -> void:
	var main := get_viewport()
	var size := Vector2(main.get_visible_rect().size)
	var target := Vector2i((size * resolution_scale).round())
	if _viewport.size != target:
		_viewport.size = target
	var ct := main.canvas_transform
	_viewport.canvas_transform = Transform2D.IDENTITY.scaled(
		Vector2(resolution_scale, resolution_scale)) * ct
	RenderingServer.global_shader_parameter_set("iso_view",
		Vector4(ct.x.x, ct.y.y, ct.origin.x, ct.origin.y))
	RenderingServer.global_shader_parameter_set("iso_screen_size", size)
