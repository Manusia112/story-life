## Deterministic RNG mirroring the Python build.
##
## Python's Rng re-seeds a Mersenne Twister with sha256("seed:counter") before every
## single draw, so the sequence is reproducible from (seed, counter) alone. GDScript
## has no Mersenne Twister, so this class reproduces the *contract* (same seed and
## counter produce the same sequence, and the counter can be saved) using
## RandomNumberGenerator. Cross-language draw-for-draw equality is NOT claimed; the
## parity tests compare rule outcomes, not raw random numbers.
extends RefCounted

var seed_text: String = ""
var counter: int = 0
var _rng := RandomNumberGenerator.new()


func _init(seed_value = "", start_counter: int = 0) -> void:
	seed_text = str(seed_value)
	counter = start_counter
	_reseed()


func _reseed() -> void:
	_rng.seed = hash("%s:%d" % [seed_text, counter])


func _draw() -> float:
	counter += 1
	var value := _rng.randf()
	_reseed()
	return value


func randint(low: int, high: int) -> int:
	if high < low:
		return low
	return low + int(_draw() * float(high - low + 1))


func chance(percent: float) -> bool:
	return _draw() * 100.0 < percent


func pick(items: Array):
	if items.is_empty():
		return null
	return items[int(_draw() * float(items.size()))]


func weighted(items: Array, weights: Array):
	if items.size() != weights.size():
		push_error("weighted(): one weight per item is required")
		return null
	var total := 0.0
	for w in weights:
		total += float(w)
	if total <= 0.0:
		push_error("weighted(): weights must sum above zero")
		return null
	var roll := _draw() * total
	var cumulative := 0.0
	for i in items.size():
		cumulative += float(weights[i])
		if roll < cumulative:
			return items[i]
	return items[items.size() - 1]


func to_dict() -> Dictionary:
	return {"seed": seed_text, "counter": counter}


static func from_dict(data: Dictionary):
	return load("res://scripts/rng.gd").new(str(data.get("seed", "")), int(data.get("counter", 0)))
