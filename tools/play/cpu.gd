extends SceneTree
## Processor time of a frame in each view of data/drive.json, without a screen. It counts what this program used, not how long it waited, so other work on the computer disturbs it less:
##
##   godot --headless --path game --script /WHERE/atum/tools/play/cpu.gd -- [--only ID,ID] [--views FILE] [--settle 20] [--frames 60]
##
## Reads /proc: Linux only. Nothing is drawn, so what the renderer costs the processor is missing. To compare two states let both run at the same time: one after the other on a busy computer
## they differed by a third with nothing changed. A place needs what numbers.gd needs.

const Numbers := preload("numbers.gd")


func _initialize() -> void: run.call_deferred()


# Milliseconds of processor time since the start. The kernel counts in steps of 10.
static func spent(stat: String) -> float:
	var all := FileAccess.open(stat, FileAccess.READ).get_line().get_slice(") ", 1).split(" ")
	return (int(all[11]) + int(all[12])) * 10.0


func run() -> void:
	var id := OS.get_process_id()
	var whole := "/proc/%d/stat" % id
	var first := "/proc/%d/task/%d/stat" % [id, id]
	if not FileAccess.file_exists(first):
		push_error("cpu.gd reads /proc, which only Linux has")
		quit(1)
		return
	var args := OS.get_cmdline_user_args()
	var views := Numbers.rows(args)
	if views.is_empty(): push_error("No views to stand in: data/drive.json")
	var main := Numbers.open(self, "user://cpu") if views else null
	if not main:
		quit(1)
		return
	await process_frame
	var frames := maxi(int(Numbers.said(args, "--frames", "60")), 1)
	for view in views:
		if not Numbers.stand(main, view):
			print("%-22s left out: this place cannot show it" % view.get("says", view.id))
			continue
		for i in int(Numbers.said(args, "--settle", "20")): await process_frame
		var a := spent(first)
		var b := spent(whole)
		for i in frames: await process_frame
		print("%-22s main thread %.1f ms, all threads %.1f ms a frame" % [view.get("says", view.id), (spent(first) - a) / frames, (spent(whole) - b) / frames])
	print("CPU DONE")
	preload("res://addons/anka_world/threads.gd").settle()
	quit()
