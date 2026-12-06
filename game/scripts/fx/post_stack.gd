class_name PostStack
extends Node
## Full-screen passes in order: puddle reflections (layer 10), rain (11, RainFX),
## final grade with bloom / vignette / grain (12). UI should use layer 20+.

const REFLECT_SHADER := preload("res://shaders/post_reflect.gdshader")
const FINAL_SHADER := preload("res://shaders/post_final.gdshader")

var reflect_rect: ColorRect
var final_rect: ColorRect


func _ready() -> void:
	reflect_rect = _pass(10, REFLECT_SHADER, "Reflections")
	add_child(RainFX.new())
	final_rect = _pass(12, FINAL_SHADER, "FinalGrade")


func set_reflections(on: bool) -> void:
	reflect_rect.visible = on


func set_grading(on: bool) -> void:
	final_rect.visible = on


func _pass(layer_index: int, shader: Shader, label: String) -> ColorRect:
	var layer := CanvasLayer.new()
	layer.layer = layer_index
	layer.name = label
	add_child(layer)
	var rect := ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = shader
	rect.material = m
	layer.add_child(rect)
	return rect
