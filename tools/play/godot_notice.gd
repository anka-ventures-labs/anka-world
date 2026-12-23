extends SceneTree
# Writes the notices that Godot and the libraries inside it ask for into the file named after `--`.
func _initialize() -> void:
	var out := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	if out == null:
		push_error("Cannot write the notices")
		quit(1)
		return
	out.store_string("# Godot Engine\n\n" + Engine.get_license_text())
	for item in Engine.get_copyright_info():
		if item.name == "Godot Engine": continue
		out.store_string("\n## %s\n\n" % item.name)
		for part in item.parts:
			for line in part.copyright: out.store_string("Copyright (c) %s\n" % line)
			out.store_string("Licence: %s\n" % part.license)
	var texts := Engine.get_license_info()
	for name in texts: out.store_string("\n## Licence: %s\n\n%s\n" % [name, texts[name]])
	out.close()
	print("Godot notice OK")
	quit()
