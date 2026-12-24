extends RefCounted
## Closing a game without hanging. Godot 4.7.2 waits for ever in Main::cleanup if work of low priority still queues when it stops: of its worker threads, those
## that wake with nothing to do count themselves only once the queue is empty, and nobody wakes them again (core/object/worker_thread_pool.cpp,
## exit_languages_threads). The renderer compiles its pipelines that way, so whoever closes a game soon after something new came into view meets it.
##
##   func _exit_tree() -> void: Leave.drain()
##
## No frame is drawn after the tree has gone, so nothing queues up again. tests/leave.gd shows both the fault and this.


## Waits until all that queues now has begun. The queue is first in, first out, so a last task says so.
static func drain() -> void:
	WorkerThreadPool.wait_for_task_completion(WorkerThreadPool.add_task(OS.delay_msec.bind(0)))
