extends RefCounted
# What is loaded, and what the hands and the bolt are doing. Knows no keys, sounds or models:
# those follow the signals and `phase()`.

signal fired
signal clicked # the trigger was pulled on nothing
signal ejected(live: bool) # a case leaves, or a round that was never fired
signal fed # a round went into the chamber
signal loaded(rounds: int) # a magazine is in, or one more round
signal spare(rounds: int) # rounds that were meant to go in and go back to the reserve
signal ran_dry # at rest with nothing left: the place to reload by itself. While `fired` goes out the gun is still busy

enum Chamber { EMPTY, LIVE, CASE }

var sheet: Dictionary
var chamber := Chamber.EMPTY
var magazine := 0
var doing := "" # "", "bolt" or "reload"
var clock := 0.0
var coming := 0
var mode := 0: # which of `sheet.feed.modes` the selector is on. Turning it ends what this pull still owed
	set(value):
		value = clampi(value, 0, sheet.feed.get("modes", [1]).size() - 1)
		if value != mode: owed = 0
		mode = value
var owed := 0 # rounds still to come from this pull, -1 for as long as it is held
var open := false # the bolt stays back on an empty magazine
var spin := 0.0 # 0 to 1, how fast turning barrels run
var turned := 0.0 # full turns of the barrels, for the model
var shots := 0 # since the beginning, for a cylinder
var ready_up := false # keeps turning barrels running without firing
var _spent := 0 # cases still in their chambers


# `sheet.feed` needs `rounds`, `bolt_time` and `reload_time`, and `self_loading` for an action the
# gas works. `throw` is the share of `bolt_time` at which the case leaves. `modes` lists what one
# pull of a self-loading gun fires: 1 round, 3 for a burst, 0 for as long as it is held. The next
# comes after each `bolt_time`, so that is 60 over the rounds a minute. Other kinds of gun:
# `tube`: `reload` puts in one round each `reload_time` until full. A pull or a stroke of the bolt ends it.
# `chambers`: a revolver, a break-open gun or a launcher. `rounds` lie ready, a pull takes `bolt_time`, and
#   `reload` throws out what was fired at its share `throw`. `caseless` if nothing is left to throw.
# `holds_open`: the bolt stays back when the magazine is empty.
# `spin_up`: seconds until turning barrels fire. They run while the trigger is held or `ready_up` is set.
func _init(data: Dictionary, rounds := -1, chambered := true) -> void:
	sheet = data
	magazine = data.feed.rounds if rounds < 0 else rounds
	if _chambers(): return
	if chambered and magazine > 0:
		magazine -= 1
		chamber = Chamber.LIVE


# What the gun holds, and the magazine on its way in, so that a game saved now loses nothing.
func count() -> int:
	return magazine + coming + int(chamber == Chamber.LIVE)


# All there is to a gun for a saved game, and back. A reload that was going on counts as done.
func saved() -> Dictionary:
	return {"magazine": magazine + coming, "chamber": chamber, "spent": 0 if doing == "reload" and coming > 0 else _spent,
		"open": open and coming == 0, "mode": mode, "shots": shots}


func restore(kept: Dictionary) -> void:
	doing = ""
	owed = 0
	coming = 0
	magazine = int(kept.magazine)
	chamber = int(kept.chamber) as Chamber
	_spent = int(kept.spent)
	open = kept.open
	mode = int(kept.mode)
	shots = int(kept.shots)
	# A bolt that was on its way comes home. One that waits for a hand goes on waiting.
	if not _chambers() and (chamber == Chamber.CASE and sheet.feed.get("self_loading", false) or chamber == Chamber.EMPTY and magazine > 0):
		_begin("bolt")


func ready() -> bool:
	return doing == "" and _live()


# 0 to 1 through what is being done, for the hands and the bolt.
func phase() -> float:
	return 0.0 if doing == "" else clampf(clock / _length(), 0.0, 1.0)


# Pulls the trigger. True if a bullet left at once. The later rounds of a burst come from `tick`, so
# a gun with more than single fire is followed by `fired`, and needs `release` when it is let go.
func trigger() -> bool:
	if doing == "bolt" and owed == 0 and _pull() != 1: owed = _pull() # held while the next round comes in
	if doing == "reload" and sheet.feed.get("tube", false) and (_live() or magazine > 0):
		_stop_loading()
		if not _live(): work() # the first of those that are in comes up
	if doing != "": return false
	if not _live():
		clicked.emit()
		return false
	owed = _pull()
	if sheet.feed.has("spin_up") and spin < 1.0: return false # `tick` fires once the barrels run
	_fire()
	return true


# Lets the trigger go. A burst that has begun finishes.
func release() -> void:
	owed = maxi(owed, 0)


# Throws out what is in the chamber and feeds the next round. By hand for a bolt.
func work() -> bool:
	if doing == "reload" and sheet.feed.get("tube", false): _stop_loading()
	if doing != "" or _chambers(): return false
	_begin("bolt")
	return true


# A fresh magazine from `reserve` rounds. Returns the new reserve: what was left in the old
# magazine goes back to it at once. The chamber keeps its round. Loading one by one takes all it may
# need at once, and `spare` gives back what did not go in.
func reload(reserve: int) -> int:
	var all := reserve + magazine
	var next := mini(sheet.feed.rounds, all)
	if doing != "" or next <= magazine: return reserve
	if sheet.feed.get("tube", false):
		coming = next - magazine
		_begin("reload")
		return all - next
	magazine = 0
	coming = next
	_begin("reload")
	return all - next


func tick(dt: float) -> void:
	if sheet.feed.has("spin_up"): dt = _run_barrels(dt)
	# A long frame may finish a reload and start on the bolt.
	while doing != "" and dt > 0.0:
		var need := _length() - clock
		clock += dt
		if clock >= _length() * sheet.feed.get("throw", 0.4): _thrown()
		if clock < _length(): return
		dt -= need
		var done := doing
		doing = ""
		if done == "reload": _loaded()
		elif _chambers():
			if owed != 0 and magazine > 0: _fire()
			else: _rest()
		elif magazine > 0:
			magazine -= 1
			chamber = Chamber.LIVE
			fed.emit()
			# Whoever heard that may have pulled the trigger already.
			if owed != 0 and doing == "" and _live() and spin >= _needs_spin(): _fire()
		else: _rest()


func _rest() -> void:
	owed = 0
	if count() == 0: ran_dry.emit()


func _needs_spin() -> float:
	return 1.0 if sheet.feed.has("spin_up") else 0.0


# What leaves the gun part of the way through a stroke or a reload.
func _thrown() -> void:
	if doing == "bolt" and not _chambers():
		if chamber != Chamber.EMPTY:
			ejected.emit(chamber == Chamber.LIVE)
			chamber = Chamber.EMPTY
		open = magazine == 0 and sheet.feed.get("holds_open", false)
	elif doing == "reload" and _spent > 0:
		var out := _spent
		_spent = 0
		if not sheet.feed.get("caseless", false):
			for i in out: ejected.emit(false)


func _loaded() -> void:
	if sheet.feed.get("tube", false):
		magazine += 1
		coming -= 1
		if coming > 0:
			_begin("reload") # before the signal, so that whoever hears it finds the gun busy
			loaded.emit(magazine)
			return
		loaded.emit(magazine)
	else:
		magazine = coming
		coming = 0
		loaded.emit(magazine)
	if doing == "" and not _chambers() and chamber != Chamber.LIVE: _begin("bolt")


# The round in hand goes back with the rest.
func _stop_loading() -> void:
	var back := coming
	doing = ""
	coming = 0
	spare.emit(back)


# Speeds the barrels up or lets them run down. Returns what is left of the frame once they are fast enough to fire.
func _run_barrels(dt: float) -> float:
	var up: float = sheet.feed.spin_up
	var before := spin
	spin = clampf(spin + dt / up * (1.0 if owed != 0 or ready_up else -0.5), 0.0, 1.0)
	turned += (before + spin) / 2.0 * dt / sheet.feed.bolt_time / sheet.feed.get("barrels", 6)
	if owed == 0 or spin < 1.0 or doing != "": return dt
	if not _live():
		owed = 0
		clicked.emit()
		return dt
	_fire()
	return dt - (1.0 - before) * up


func _chambers() -> bool:
	return sheet.feed.get("chambers", false)


func _live() -> bool:
	return magazine > 0 if _chambers() else chamber == Chamber.LIVE


func _pull() -> int:
	var rounds := int(sheet.feed.get("modes", [1])[mode])
	return rounds if rounds > 0 else -1


func _fire() -> void:
	if owed > 0: owed -= 1
	shots += 1
	if _chambers():
		magazine -= 1
		_spent += 1
		_begin("bolt")
		fired.emit()
		return
	chamber = Chamber.CASE
	if sheet.feed.get("self_loading", false): _begin("bolt")
	fired.emit()


func _length() -> float:
	return maxf(sheet.feed.bolt_time if doing == "bolt" else sheet.feed.reload_time, 1e-4)


func _begin(what: String) -> void:
	doing = what
	clock = 0.0
