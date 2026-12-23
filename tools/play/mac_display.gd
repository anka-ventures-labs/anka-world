extends SceneTree
# Parse the staged files with Godot. A comment or a different preset can
# contain the right text while the exported game still runs stretched.
func _initialize() -> void:
	var project := ConfigFile.new()
	var presets := ConfigFile.new()
	if project.load("res://project.godot") != OK or presets.load("res://export_presets.cfg") != OK:
		quit(1)
		return
	var key := "window/dpi/allow_hidpi"
	if project.get_value("display", key, false) != true or ProjectSettings.get_setting_with_override("display/" + key) != true:
		push_error("Enable display/window/dpi/allow_hidpi for macOS")
		quit(1)
		return
	for setting in project.get_section_keys("display"):
		if setting.begins_with(key + ".") and project.get_value("display", setting) != true:
			push_error("Check the HiDPI feature override " + setting)
			quit(1)
			return
	for i in presets.get_sections().size():
		var section := "preset.%d" % i
		if not presets.has_section(section): break
		if presets.get_value(section, "name", "") != "macOS": continue
		if presets.get_value(section, "platform", "") == "macOS" and presets.get_value(section + ".options", "application/high_res", false) == true:
			print("Mac display OK")
			quit()
			return
		break
	push_error("Enable application/high_res in the macOS export preset")
	quit(1)
