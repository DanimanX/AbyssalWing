extends Node3D

## Offline 3D PBR Pre-Renderer (Godot 4.8 Orthographic Studio Rig).
## Parses assets/models/*.obj + *.mtl directly, renders multi-frame 3D animations
## with 3-point Silicon Graphics arcade metallic lighting & transparent alpha,
## and writes raw PNG frames for packing into zero-3D-cost H700 sprite sheets!

const MODEL_DIR := "/PROCESOS/AbyssalWing/assets/models"
const OUT_DIR := "/home/danimanx/.gemini/antigravity-cli/brain/5b749ba9-61fc-40af-9e21-db063f73ab3e/scratch/baked3d"

var _vp: SubViewport
var _cam: Camera3D
var _holder: Node3D
var _queue: Array[Dictionary] = []
var _step_idx: int = 0
var _wait_frames: int = 0


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(OUT_DIR)

	_vp = SubViewport.new()
	_vp.transparent_bg = true
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_vp.size = Vector2i(256, 160)
	_vp.msaa_3d = Viewport.MSAA_4X
	add_child(_vp)

	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.85, 0.90, 1.0)
	sky_mat.sky_horizon_color = Color(0.95, 0.88, 0.92)
	sky_mat.ground_bottom_color = Color(0.28, 0.34, 0.48)
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 1.15
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	var we := WorldEnvironment.new()
	we.environment = env
	_vp.add_child(we)

	_cam = Camera3D.new()
	_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	_cam.size = 3.2
	_cam.position = Vector3(0.0, 0.0, 8.0)
	_cam.current = true
	_vp.add_child(_cam)

	# 1994/1995 Silicon Graphics 3-point arcade metallic lighting!
	var key := DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.96, 0.90)
	key.light_energy = 2.4
	key.rotation_degrees = Vector3(-35.0, -32.0, 0.0)
	_vp.add_child(key)

	var rim := DirectionalLight3D.new()
	rim.light_color = Color(0.32, 0.85, 1.0)
	rim.light_energy = 1.6
	rim.rotation_degrees = Vector3(28.0, 145.0, 0.0)
	_vp.add_child(rim)

	var fill := DirectionalLight3D.new()
	fill.light_color = Color(1.0, 0.38, 0.32)
	fill.light_energy = 0.95
	fill.rotation_degrees = Vector3(32.0, 42.0, 0.0)
	_vp.add_child(fill)

	_holder = Node3D.new()
	_vp.add_child(_holder)

	# Queue all pre-render jobs!
	# 1. Silver Hawk 5-frame banking roll (-28°..+28° around X-axis!)
	var roll_angles := [-32.0, -16.0, 0.0, 16.0, 32.0]
	for i in range(roll_angles.size()):
		_queue.append({
			"obj": "silver_hawk",
			"out": "silver_hawk_f%d.png" % i,
			"size": Vector2i(160, 96),
			"ortho": 2.45,
			"rot": Vector3(roll_angles[i], 0.0, 0.0),
		})

	# 2. ALL 6 Colossal Animated 3D Biomechanical Bosses (4 frames each!)
	var boss_specs := [
		["coelacanth", Vector2i(320, 200), 2.75],
		["leviathan", Vector2i(336, 192), 2.95],
		["kraken", Vector2i(320, 210), 2.75],
		["lobster", Vector2i(336, 200), 2.85],
		["anemone", Vector2i(300, 210), 2.75],
		["manta", Vector2i(336, 216), 3.15],
	]
	for spec in boss_specs:
		var bname: String = spec[0]
		var bsz: Vector2i = spec[1]
		var bortho: float = spec[2]
		for f in range(4):
			_queue.append({
				"obj": "boss_%s_f%d" % [bname, f],
				"out": "boss_%s_f%d.png" % [bname, f],
				"size": bsz,
				"ortho": bortho,
				"rot": Vector3(11.0 * sin(float(f) * PI * 0.5), -14.0, 0.0),
			})

	# 3. 8-frame spinning 3D crystalline powerup orb + 8-frame 3D Gyro-Mine enemy!
	for f in range(8):
		_queue.append({
			"obj": "power_orb_3d",
			"out": "orb_f%d.png" % f,
			"size": Vector2i(64, 64),
			"ortho": 2.25,
			"rot": Vector3(24.0, float(f) * 45.0, 12.0),
		})
		_queue.append({
			"obj": "gyro_mine_3d",
			"out": "gyro_mine_f%d.png" % f,
			"size": Vector2i(112, 112),
			"ortho": 2.55,
			"rot": Vector3(18.0, float(f) * 22.5, float(f) * 45.0),
		})

	_load_job(0)


func _load_job(idx: int) -> void:
	for c in _holder.get_children():
		c.queue_free()
	var job: Dictionary = _queue[idx]
	_vp.size = job["size"]
	_cam.size = float(job["ortho"])
	var mi := _build_mesh_from_obj(MODEL_DIR + "/" + str(job["obj"]) + ".obj")
	mi.rotation_degrees = job["rot"]
	_holder.add_child(mi)
	_wait_frames = 3


func _process(_delta: float) -> void:
	if _step_idx >= _queue.size():
		return
	_wait_frames -= 1
	if _wait_frames > 0:
		return

	var job: Dictionary = _queue[_step_idx]
	var img := _vp.get_texture().get_image()
	img.save_png(OUT_DIR + "/" + str(job["out"]))

	_step_idx += 1
	if _step_idx < _queue.size():
		_load_job(_step_idx)
	else:
		print("PRE-RENDERED ALL %d 3D FRAMES SUCCESSFULLY!" % _queue.size())
		get_tree().quit(0)


func _parse_mtl(mtl_path: String) -> Dictionary:
	var mats := {}
	if not FileAccess.file_exists(mtl_path):
		return mats
	var f := FileAccess.open(mtl_path, FileAccess.READ)
	var cur: StandardMaterial3D = null
	while not f.eof_reached():
		var line := f.get_line().strip_edges()
		if line.begins_with("newmtl "):
			var mname := line.substr(7).strip_edges()
			cur = StandardMaterial3D.new()
			cur.cull_mode = BaseMaterial3D.CULL_DISABLED
			cur.metallic = 0.72
			cur.roughness = 0.28
			mats[mname] = cur
		elif cur != null:
			var parts := line.split(" ", false)
			if parts.size() >= 4 and parts[0] == "Kd":
				cur.albedo_color = Color(float(parts[1]), float(parts[2]), float(parts[3]))
			elif parts.size() >= 4 and parts[0] == "Ke":
				var ec := Color(float(parts[1]), float(parts[2]), float(parts[3]))
				if ec.r + ec.g + ec.b > 0.01:
					cur.emission_enabled = true
					cur.emission = ec
					cur.emission_energy_multiplier = 2.2
			elif parts.size() >= 2 and parts[0] == "Pm":
				cur.metallic = minf(0.42, float(parts[1]) * 0.55)
			elif parts.size() >= 2 and parts[0] == "Pr":
				cur.roughness = clampf(float(parts[1]), 0.18, 0.45)
	return mats


func _build_mesh_from_obj(obj_path: String) -> MeshInstance3D:
	var mtl_path := obj_path.replace(".obj", ".mtl")
	var mats := _parse_mtl(mtl_path)

	var verts: Array[Vector3] = []
	var mat_tris := {}  # mat_name -> Array of [v0, v1, v2]
	var cur_mat := "default"

	var f := FileAccess.open(obj_path, FileAccess.READ)
	while not f.eof_reached():
		var line := f.get_line().strip_edges()
		if line.begins_with("v "):
			var p := line.split(" ", false)
			if p.size() >= 4:
				verts.append(Vector3(float(p[1]), float(p[2]), float(p[3])))
		elif line.begins_with("usemtl "):
			cur_mat = line.substr(7).strip_edges()
		elif line.begins_with("f "):
			var p := line.split(" ", false)
			var idx: Array[int] = []
			for k in range(1, p.size()):
				idx.append(int(p[k].split("/")[0]) - 1)
			if idx.size() >= 3:
				if not mat_tris.has(cur_mat):
					mat_tris[cur_mat] = []
				var arr: Array = mat_tris[cur_mat]
				for k in range(1, idx.size() - 1):
					arr.append([verts[idx[0]], verts[idx[k]], verts[idx[k + 1]]])

	var mesh := ArrayMesh.new()
	for mname in mat_tris:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for tri in mat_tris[mname]:
			var v0: Vector3 = tri[0]
			var v1: Vector3 = tri[1]
			var v2: Vector3 = tri[2]
			var n := (v1 - v0).cross(v2 - v0).normalized()
			st.set_normal(n)
			st.add_vertex(v0)
			st.set_normal(n)
			st.add_vertex(v1)
			st.set_normal(n)
			st.add_vertex(v2)
		st.commit(mesh)
		var surf_idx := mesh.get_surface_count() - 1
		if mats.has(mname):
			mesh.surface_set_material(surf_idx, mats[mname])

	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	return mi
