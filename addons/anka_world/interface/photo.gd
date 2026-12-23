extends Node
## Photographs that the player takes, without the panels, into the pictures folder. Writing one happens on another thread.
##
##   photo.saved.connect(func(path): notify("Saved in Pictures"))
##   photo.take([hud])                          # these are hidden while it is taken

signal saved(path: String)
signal failed(path: String)

## Where they go. The name of the game, in the player's pictures.
var folder := OS.get_system_dir(OS.SYSTEM_DIR_PICTURES).path_join(String(ProjectSettings.get_setting("application/config/name", "Atum World")).validate_filename())
## True until the picture is taken. Draw nothing over the view, and hold what must not blur.
var posing := false
var _tasks := {}


func _ready() -> void: set_process(false)


## The file it will be, or "" if one is being taken.
func take(hide := [], viewport: Viewport = null) -> String:
	if posing: return ""
	posing = true
	var were := hide.filter(func(n): return n.visible)
	for node in were: node.visible = false
	var path := _name()
	_tasks[path] = {"id": -1, "good": false}
	await RenderingServer.frame_post_draw
	if not is_inside_tree(): return ""
	var picture := (viewport if viewport else get_viewport()).get_texture().get_image()
	posing = false
	for node in were:
		if is_instance_valid(node): node.visible = true
	store(picture, path)
	return path


## Writes any picture the same way.
func store(picture: Image, path := "") -> String:
	if not path: path = _name()
	DirAccess.make_dir_recursive_absolute(folder)
	var task := {"good": false}
	task.id = WorkerThreadPool.add_task(func(): task.good = _write(picture, path))
	_tasks[path] = task
	set_process(true)
	return path


static func _write(picture: Image, path: String) -> bool:
	if picture == null: return false
	var out := FileAccess.open(path, FileAccess.WRITE)
	if not out: return false
	out.store_buffer(picture.save_png_to_buffer())
	out.flush()
	return out.get_error() == OK


func _name() -> String:
	var stamp := Time.get_datetime_string_from_system().replace(":", ".").replace("T", " at ")
	var first := folder.path_join(folder.get_file() + " " + stamp)
	var path := first + ".png"
	var copy := 1
	while _tasks.has(path) or FileAccess.file_exists(path):
		copy += 1
		path = "%s (%d).png" % [first, copy]
	return path


func _process(_dt: float) -> void:
	for path in _tasks.keys():
		var task: Dictionary = _tasks[path]
		if task.id < 0 or not WorkerThreadPool.is_task_completed(task.id): continue
		WorkerThreadPool.wait_for_task_completion(task.id)
		_tasks.erase(path)
		if task.good: saved.emit(path)
		else: failed.emit(path)
	if _tasks.is_empty(): set_process(false)


# Whoever leaves right after a photograph still gets it.
func _exit_tree() -> void:
	for task in _tasks.values():
		if task.id >= 0: WorkerThreadPool.wait_for_task_completion(task.id)
	_tasks.clear()
