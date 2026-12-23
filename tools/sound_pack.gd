extends SceneTree
# Second half of tools/sound_bank.py. Godot compresses each prepared clip to
# QOA, a fifth of the size, and the clips go into one file behind an index.
func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var index: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0].path_join("bank.json")))
	var out := args[1].path_join(index.name + ".bin")
	var file := FileAccess.open(out, FileAccess.WRITE)
	var at := 0
	for name in index.clips:
		for row in index.clips[name]:
			var clip := AudioStreamWAV.load_from_file(args[0].path_join(row.file), {"compress/mode": 2})
			if not clip or clip.format != AudioStreamWAV.FORMAT_QOA or clip.stereo != row.stereo:
				push_error("Cannot pack " + row.file)
				quit(1)
				return
			row.erase("file")
			row.at = at
			row.bytes = clip.data.size()
			file.store_buffer(clip.data)
			at += clip.data.size()
	file.close()
	FileAccess.open(args[1].path_join(index.name + ".json"), FileAccess.WRITE).store_string(JSON.stringify(index, " ", true) + "\n")
	print("Packed ", index.clips.size(), " sounds, ", at, " bytes")
	quit()
