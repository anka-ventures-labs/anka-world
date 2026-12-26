extends RefCounted
# How long each statement took on the main thread: processor and wall, in ms.
static var last := -1.0
static var wall := 0
static var rows := []
static func cpu() -> float: return FileAccess.open("/proc/self/schedstat", FileAccess.READ).get_line().split(" ")[0].to_int() / 1e6
static func t(what: String) -> void:
	var n := cpu()
	var w := Time.get_ticks_usec()
	if last >= 0.0 and what: rows.append([w - wall, n - last, what])
	last = cpu()
	wall = Time.get_ticks_usec()
static func say() -> void:
	rows.sort_custom(func(a, b): return a[0] > b[0])
	var sum := 0
	for r in rows: sum += r[0]
	print("together %.0f ms wall, %.0f of the main thread" % [sum / 1000.0, rows.reduce(func(n, r): return n + r[1], 0.0)])
	for r in rows.slice(0, 45): print("  %7.0f ms wall %7.0f processor  %s" % [r[0] / 1000.0, r[1], r[2]])
