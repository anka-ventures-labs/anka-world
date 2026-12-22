extends SceneTree
## Run the standalone lab on a folder of public or private captures.
## The output contains only names and numeric measurements.
const Frame = preload("res://addons/anka_world/lab/frame.gd")

func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size() != 1 or not DirAccess.dir_exists_absolute(args[0]):
		printerr("Supply one existing directory after --")
		quit(1)
		return
	var report := {}
	for filename in DirAccess.get_files_at(args[0]):
		if filename.get_extension().to_lower() not in ["png", "jpg", "jpeg", "webp"]:
			continue
		var image := Image.load_from_file(args[0].path_join(filename))
		var metrics := Frame.measure(image)
		if metrics.is_empty():
			printerr("Unreadable image ", filename)
			quit(1)
			return
		report[filename] = metrics
	print(JSON.stringify(report, "  "))
	quit(1 if report.is_empty() else 0)
