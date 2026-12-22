extends SceneTree
## Compare registered camera records across builds. Output values are
## diagnostics, never a score for beauty or similarity to an older renderer.
const POSE_FIELDS := ["eye_m", "forward", "up"]

func mismatch(a: Dictionary, b: Dictionary) -> String:
	for key in ["hour", "rain", "tier"]:
		if typeof(a.get(key)) != typeof(b.get(key)) or a.get(key) != b.get(key): return key
	for v in [a,b]:
		if not v.has("lab"): return "missing lab"
		var d: Dictionary = v.lab.get("display", {})
		if d.get("samples",0) <= 0 or d.get("black_fraction",1.) >= .99: return "blank"
		if d.get("p95_y",0) <= d.get("p5_y",0): return "flat"
	if a.lab.pixels != b.lab.pixels: return "resolution"
	if absf(a.lab.fov_degrees-b.lab.fov_degrees) > .001: return "fov"
	for key in POSE_FIELDS:
		for v in [a,b]:
			if v.lab.get(key,[]).size() != 3: return key
		for i in 3:
			var tolerance := .001 if key=="eye_m" else .00001
			if absf(a.lab[key][i]-b.lab[key][i]) > tolerance: return key
	return ""

func _initialize():
	var args := OS.get_cmdline_user_args()
	if args.size()!=2:
		printerr("Supply two capture metrics.json files after --")
		quit(1)
		return
	var reports := []
	for path in args:
		var data = JSON.parse_string(FileAccess.get_file_as_string(path))
		if not data is Dictionary or data.is_empty():
			quit(1)
			return
		reports.append(data)
	var keys: Array = reports[0].keys()
	keys.sort()
	if keys.size()!=reports[1].size():
		printerr("Different view counts")
		quit(1)
		return
	var output := {}
	for id in keys:
		var a: Dictionary = reports[0][id]
		var b: Dictionary = reports[1].get(id,{})
		var reason := mismatch(a,b)
		if reason:
			printerr("Rejected ",id," / ",reason)
			quit(1)
			return
		var delta := {}
		for key in ["mean_y","p5_y","p50_y","p95_y","black_fraction","channel_clip_fraction"]:
			delta[key]=b.lab.display[key]-a.lab.display[key]
		delta.calls=b.calls-a.calls
		output[id]=delta
	print(JSON.stringify(output,"  "))
	quit()
