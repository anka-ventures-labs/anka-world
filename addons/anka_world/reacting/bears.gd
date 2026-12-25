extends RefCounted
# How much somebody bears, for a game that has nothing of its own to say about it: body.bears, asked after each blow. Nobody has points of health here.
# A game that counts its own gives a body something else with the same `felt` and `new_life`.
#
#   shot, fragment     what a wound in that part does. Under 80 J it only hurts
#   blunt              under 60 J it is a push
#   blast, car         thrown off the feet, and dead above a limit
# The limits are for play, except where a source stands beside them.

const WOUNDS := 80.0 # J of a fragment or a bullet that puts somebody out of action: Rohne's criterion, and no more than a rule. https://apps.dtic.mil/sti/tr/pdf/ADA532158.pdf, as quoted by a search, page not opened
const HEAVY := 2500.0 # J in the trunk that nobody stays up with. ESTIMATE
const LEG := 1500.0 # J in a leg that takes it away. ESTIMATE
const BRUISE := 60.0 # J of a club that leaves more than a push, and of anything on the head that kills. ESTIMATE
const TRUNK := ["Hips", "Spine", "Chest", "UpperChest"]
const MANY := 3 # wounds in the trunk, and then it is over. ESTIMATE
# Share of adults whom a car kills: about one in ten at 50 km/h, more than five times that of 30 km/h. Rosén and Sander 2009, https://pubmed.ncbi.nlm.nih.gov/22935347/ and others, as quoted
# by a search. Here nothing is left to chance, so everybody dies above the speed at which half would by a curve through those points.
const CAR := 21.0 # m/s
const TRIPS := 2.5 # m/s of a car that take somebody off their feet. ESTIMATE
const DEADLY := 0.6 # share of a blast, ESTIMATE
const THROWS := 0.2

var wounds := 0


func felt(body: Node, blow: Dictionary, part: String) -> void:
	if part == "": return
	match blow.kind:
		"blast":
			if blow.get("share", 0.0) > DEADLY: body.die(blow.way * blow.push, "Hips")
			elif blow.get("share", 0.0) > THROWS: body.fall(blow.way * blow.push, "UpperChest")
			return
		"car":
			var fast: float = blow.push / maxf(body.mass(), 1.0)
			if fast > CAR: body.die()
			elif fast > TRIPS: body.fall()
			return
		"blunt": if blow.energy < BRUISE: return
		"fragment", "shot": if blow.energy < WOUNDS: return
	var trunk := part in TRUNK
	if trunk: wounds += 1
	# A blade that only touches a head cuts it and no more.
	if part == "Head" and blow.energy > BRUISE or trunk and (blow.energy > HEAVY or wounds >= MANY):
		body.die()
		return
	if part.contains("Leg") or part.contains("Foot"):
		body.limp = "HurtBadly" if body.limp != "" else "HurtLeg"
		if blow.energy > LEG: body.fall()
	elif trunk: body.limp = "HurtStomach"
	else: return
	body.pain(part, 1.0)


func new_life() -> void: wounds = 0
