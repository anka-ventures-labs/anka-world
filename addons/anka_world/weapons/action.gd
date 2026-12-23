extends RefCounted
# What is loaded, and what the hands and the bolt are doing. Knows no keys, sounds or models:
# those follow the signals and `phase()`.

signal fired
signal clicked # the trigger was pulled on nothing
signal ejected(live: bool) # a case leaves, or a round that was never fired
signal fed # a round went into the chamber
signal loaded(rounds: int) # a magazine is in

enum Chamber { EMPTY, LIVE, CASE }

var sheet: Dictionary
var chamber := Chamber.EMPTY
var magazine := 0
var doing := "" # "", "bolt" or "reload"
var clock := 0.0
var coming := 0


# `sheet.feed` needs `rounds`, `bolt_time` and `reload_time`, and `self_loading` for an action the
# gas works. `throw` is the share of `bolt_time` at which the case leaves.
func _init(data: Dictionary, rounds := -1, chambered := true) -> void:
	sheet = data
	magazine = data.feed.rounds if rounds < 0 else rounds
	if chambered and magazine > 0:
		magazine -= 1
		chamber = Chamber.LIVE


# What the gun holds, and the magazine on its way in, so that a game saved now loses nothing.
func count() -> int:
	return magazine + coming + int(chamber == Chamber.LIVE)


func ready() -> bool:
	return doing == "" and chamber == Chamber.LIVE


# 0 to 1 through what is being done, for the hands and the bolt.
func phase() -> float:
	return 0.0 if doing == "" else clampf(clock / _length(), 0.0, 1.0)


# True if a bullet left.
func trigger() -> bool:
	if doing != "": return false
	if chamber != Chamber.LIVE:
		clicked.emit()
		return false
	chamber = Chamber.CASE
	fired.emit()
	if sheet.feed.get("self_loading", false): work()
	return true


# Throws out what is in the chamber and feeds the next round. By hand for a bolt.
func work() -> bool:
	if doing != "": return false
	_begin("bolt")
	return true


# A fresh magazine from `reserve` rounds. Returns the new reserve: what was left in the old
# magazine goes back to it at once. The chamber keeps its round.
func reload(reserve: int) -> int:
	var all := reserve + magazine
	var next := mini(sheet.feed.rounds, all)
	if doing != "" or next <= magazine: return reserve
	magazine = 0
	coming = next
	_begin("reload")
	return all - next


func tick(dt: float) -> void:
	# A long frame may finish a reload and start on the bolt.
	while doing != "" and dt > 0.0:
		var need := _length() - clock
		clock += dt
		if doing == "bolt" and chamber != Chamber.EMPTY and clock >= _length() * sheet.feed.get("throw", 0.4):
			ejected.emit(chamber == Chamber.LIVE)
			chamber = Chamber.EMPTY
		if clock < _length(): return
		dt -= need
		var done := doing
		doing = ""
		if done == "reload":
			magazine = coming
			coming = 0
			loaded.emit(magazine)
			if chamber != Chamber.LIVE: _begin("bolt")
		elif magazine > 0:
			magazine -= 1
			chamber = Chamber.LIVE
			fed.emit()


func _length() -> float:
	return maxf(sheet.feed.bolt_time if doing == "bolt" else sheet.feed.reload_time, 1e-4)


func _begin(what: String) -> void:
	doing = what
	clock = 0.0
