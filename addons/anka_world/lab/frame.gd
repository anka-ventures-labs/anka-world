extends RefCounted
## Display-referred measurements of a rendered image or a registered region.
## Input is an sRGB screenshot, not a linear HDR buffer. The values are
## diagnostics for comparing like views; they do not grade artistic quality.

static func measure(image: Image, region := Rect2i(), stride := 4) -> Dictionary:
	if image == null or image.is_empty() or stride < 1:
		return {}
	var bounds := Rect2i(Vector2i.ZERO, image.get_size())
	var area := bounds if region == Rect2i() else bounds.intersection(region)
	if not area.has_area():
		return {}
	var histogram := PackedInt32Array()
	histogram.resize(256)
	var samples := 0
	var clipped := 0
	var total := 0
	for y in range(area.position.y, area.end.y, stride):
		for x in range(area.position.x, area.end.x, stride):
			var pixel := image.get_pixel(x, y)
			var code := clampi(roundi(pixel.get_luminance() * 255.0), 0, 255)
			histogram[code] += 1
			if maxf(pixel.r, maxf(pixel.g, pixel.b)) >= 1.0:
				clipped += 1
			total += code
			samples += 1
	var stats := {
		"samples": samples,
		"mean_y": float(total) / samples,
		"black_fraction": float(histogram[0]) / samples,
		"channel_clip_fraction": float(clipped) / samples,
	}
	var count := 0
	for code in 256:
		count += histogram[code]
		for pct in [5, 50, 95]:
			var key := "p%d_y" % pct
			if not stats.has(key) and count * 100 >= samples * pct:
				stats[key] = code
	return stats

static func camera_record(camera: Camera3D, image: Image) -> Dictionary:
	var t := camera.global_transform
	return {
		"eye_m": [t.origin.x, t.origin.y, t.origin.z],
		"forward": [-t.basis.z.x, -t.basis.z.y, -t.basis.z.z],
		"up": [t.basis.y.x, t.basis.y.y, t.basis.y.z],
		"fov_degrees": camera.fov,
		"pixels": [image.get_width(), image.get_height()],
		"display": measure(image),
	}
