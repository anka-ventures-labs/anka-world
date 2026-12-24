extends RefCounted
## Work on other threads, and how a game ends while there is some.
##
## Godot 4.7.2 never quits if a task of low priority still waits for its turn at that moment (`WorkerThreadPool::exit_languages_threads`): a thread that sees one waiting
## goes back to sleep, and nobody wakes it to look again. Tasks are of low priority unless told otherwise. A group is done with its last element, while helpers
## that found nothing to do may still wait, so `wait_for_group_task_completion` is not enough. It took a busy machine, and one run in fifty.
## Known to Godot as https://github.com/godotengine/godot/issues/126038, which names 4.8 beta 4 too. Its main code had no repair on 24 December 2026. `settle()` can go once that is repaired in the Godot we use and
## `tests/anka_quit.gd -- none` comes to an end.
## The other way not to quit: a lambda given to `add_task` that nobody ever waits for.
##
## Say the type of everything that is reckoned with in a function which several threads run. Where Godot 4.7.2 does not know the type of `a - b`, it writes down how to do it the
## first time that line runs, and a second thread that comes in that moment calls an address that is not there yet: a crash or a standstill, once in some ten thousand such lines.
## What comes out of a Dictionary, an Array or a call on a plain Object has no type.


## Until nothing that was asked for before is waiting for its turn. Whoever starts groups calls it when leaving the tree, after waiting for its own.
static func settle() -> void:
	# They take turns in the order in which they came.
	finish(WorkerThreadPool.add_task(_nothing))


static func _nothing() -> void: pass


## The way to wait for a task, on the main thread, and nobody waits in another: tests/anka_scripts.gd reads all scripts for it. What runs there may ask the renderer something, today or after the next
## change, and that answers from this thread only. Whoever simply waits here then waits for ever: a street stood still when the first car of a kind began to be put together on another thread.
## Without a screen nobody has to answer, so no other test shows it.
static func finish(task: int) -> void:
	while not WorkerThreadPool.is_task_completed(task): _answer()
	WorkerThreadPool.wait_for_task_completion(task)


## The same for a group.
static func finish_group(group: int) -> void:
	while not WorkerThreadPool.is_group_task_completed(group): _answer()
	WorkerThreadPool.wait_for_group_task_completion(group)


static func _answer() -> void:
	RenderingServer.force_sync()
	OS.delay_usec(500)


## A task that makes meshes, or loads a scene that has some. Godot's stand-in for a renderer, without a screen, loses count of meshes that two threads make at once, and a test failed by
## chance once in a few runs. There it is done at once and in place, and the task is only something to wait for.
static func loading(work: Callable) -> int:
	if DisplayServer.get_name() != "headless": return WorkerThreadPool.add_task(work)
	work.call()
	return WorkerThreadPool.add_task(_nothing)
