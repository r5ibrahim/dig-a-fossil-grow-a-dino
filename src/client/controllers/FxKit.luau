--!strict
-- Shared plumbing for the meteor and tool effects: one render step, short animations, pooled debris,
-- pooled one-shot particles and pooled hoops. Everything it makes is local to this client.
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))

export type Texture = "sparkle" | "star" | "smoke" | "ember" | "square"
-- A kind of one-shot spray. Emitters are built once per key and reused.
export type Spray = {
	key: string,
	texture: Texture,
	size: number,
	speed: number,
	life: number,
	rise: number,
	drag: number,
	light: number,
	clear: number,
	streak: boolean?, -- stretched along the way it flies
}
export type Debris = {
	from: Vector3,
	colors: { Color3 },
	count: number,
	size: number,
	speed: number,
	up: number,
	gravity: number,
	life: number,
	floor: number?, -- pieces bounce off this height
	spread: number?, -- how far from `from` pieces start
	material: Enum.Material?,
}
type Chunk = {
	part: Part,
	position: Vector3,
	velocity: Vector3,
	turn: CFrame,
	spin: Vector3,
	age: number,
	life: number,
	gravity: number,
	floor: number?,
}
type Animation = { age: number, seconds: number, step: (alpha: number) -> (), done: (() -> ())? }
type SpraySlot = { attachment: Attachment, emitter: ParticleEmitter }
type SprayPool = { slots: { SpraySlot }, next: number }
type Hoop = { ends: { Attachment }, beams: { Beam }, turn: number }

local FxKit = {}

FxKit.TEXTURES = {
	sparkle = "rbxasset://textures/particles/sparkles_main.dds",
	ember = "rbxasset://textures/particles/fire_sparks_main.dds",
	smoke = "rbxasset://textures/particles/smoke_main.dds",
	square = "rbxasset://textures/particles/SquareParticle.png",
	star = "rbxasset://textures/sparkle.png",
}

local DEBRIS_HIGH, DEBRIS_LOW = 160, 40
local SPRAY_SLOTS = 5
local HOOPS = 12

local random = Random.new()
local steps: { (dt: number, now: number) -> () } = {}
local failed: { [number]: boolean } = {}
local connection: RBXScriptConnection? = nil
local animations: { Animation } = {}
local chunks: { Chunk } = {}
local spare: { Part } = {}
local sprays: { [string]: SprayPool } = {}
local hoops: { Hoop } = {}
local nextHoop = 0
local folder: Folder? = nil

function FxKit.isLow(): boolean
	local settings = ClientState.get("settings")
	return settings ~= nil and settings.lowGraphics == true
end

-- Studs from the camera, or infinity without one.
function FxKit.distance(position: Vector3): number
	local camera = Workspace.CurrentCamera
	return if camera then (camera.CFrame.Position - position).Magnitude else math.huge
end

function FxKit.folder(): Folder
	if folder and folder.Parent then
		return folder
	end
	local created = Instance.new("Folder")
	created.Name = "ClientFx"
	created.Parent = Workspace
	folder = created
	return created
end

function FxKit.part(
	parent: Instance,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	material: Enum.Material?,
	transparency: number?
): Part
	local part = Instance.new("Part")
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = material or Enum.Material.Neon
	part.Transparency = transparency or 0
	part.Parent = parent
	return part
end

-- Debris ---------------------------------------------------------------------
local function stepDebris(dt: number)
	local parts: { BasePart }, frames: { CFrame } = {}, {}
	for index = #chunks, 1, -1 do
		local chunk = chunks[index]
		chunk.age += dt
		if chunk.age >= chunk.life then
			chunk.part.Parent = nil
			table.insert(spare, chunk.part)
			table.remove(chunks, index)
			continue
		end
		chunk.velocity += Vector3.new(0, -chunk.gravity * dt, 0)
		chunk.position += chunk.velocity * dt
		local floor = chunk.floor
		if floor and chunk.position.Y < floor and chunk.velocity.Y < 0 then
			chunk.position = Vector3.new(chunk.position.X, floor, chunk.position.Z)
			chunk.velocity = Vector3.new(chunk.velocity.X * 0.55, -chunk.velocity.Y * 0.35, chunk.velocity.Z * 0.55)
			chunk.spin *= 0.6
		end
		chunk.turn *= CFrame.Angles(chunk.spin.X * dt, chunk.spin.Y * dt, chunk.spin.Z * dt)
		local fade = (chunk.age / chunk.life - 0.7) / 0.3
		if fade > 0 then
			chunk.part.Transparency = math.min(fade, 1)
		end
		table.insert(parts, chunk.part)
		table.insert(frames, CFrame.new(chunk.position) * chunk.turn)
	end
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

-- Chunky blocks that fly, fall and fade. The pool is shared, so a busy moment just gets fewer.
function FxKit.debris(spec: Debris)
	local low = FxKit.isLow()
	local limit = if low then DEBRIS_LOW else DEBRIS_HIGH
	local count = if low then math.ceil(spec.count * 0.35) else spec.count
	for _ = 1, math.min(math.floor(count), limit - #chunks) do
		local out = random:NextUnitVector()
		local position = spec.from + out * (spec.spread or 0.5)
		local turn = CFrame.Angles(random:NextNumber(0, 6), random:NextNumber(0, 6), 0)
		local size = spec.size * random:NextNumber(0.6, 1.3)
		local color = spec.colors[random:NextInteger(1, #spec.colors)]
		local part = table.remove(spare) or FxKit.part(FxKit.folder(), Vector3.one, turn, color)
		part.Size = Vector3.new(size, size * random:NextNumber(0.6, 1), size)
		part.Color = color
		part.Material = spec.material or Enum.Material.SmoothPlastic
		part.Transparency = 0
		part.CFrame = CFrame.new(position) * turn
		part.Parent = FxKit.folder()
		table.insert(chunks, {
			part = part,
			position = position,
			velocity = out * spec.speed * random:NextNumber(0.4, 1) + Vector3.new(0, spec.up, 0),
			turn = turn,
			spin = random:NextUnitVector() * random:NextNumber(3, 11),
			age = 0,
			life = spec.life * random:NextNumber(0.7, 1),
			gravity = spec.gravity,
			floor = spec.floor,
		})
	end
end

-- One-shot particles ---------------------------------------------------------
local function newSpraySlot(spray: Spray): SpraySlot
	local attachment = Instance.new("Attachment")
	attachment.Name = "SprayFx"
	attachment.Parent = Workspace.Terrain
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = FxKit.TEXTURES[spray.texture]
	emitter.Rate = 0
	emitter.Lifetime = NumberRange.new(spray.life * 0.6, spray.life)
	emitter.Speed = NumberRange.new(spray.speed * 0.45, spray.speed)
	emitter.Acceleration = Vector3.new(0, spray.rise, 0)
	emitter.Drag = spray.drag
	emitter.LightEmission = spray.light
	emitter.LightInfluence = 1 - spray.light
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, spray.clear),
		NumberSequenceKeypoint.new(0.7, spray.clear),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, spray.size),
		NumberSequenceKeypoint.new(1, spray.size * 0.2),
	})
	if spray.streak then
		emitter.Orientation = Enum.ParticleOrientation.VelocityParallel
		emitter.Squash = NumberSequence.new(1.8)
	else
		emitter.Rotation = NumberRange.new(0, 360)
		emitter.RotSpeed = NumberRange.new(-200, 200)
	end
	emitter.Parent = attachment
	return { attachment = attachment, emitter = emitter }
end

-- Sprays from a point, towards `normal` when given, otherwise all round.
function FxKit.spray(spray: Spray, position: Vector3, colors: ColorSequence, count: number, normal: Vector3?)
	if FxKit.isLow() then
		count *= 0.35
	end
	if count <= 0 then
		return
	end
	local pool = sprays[spray.key]
	if not pool then
		pool = { slots = {}, next = 0 }
		sprays[spray.key] = pool
	end
	pool.next = pool.next % SPRAY_SLOTS + 1
	local fresh = pool.slots[pool.next] == nil
	local slot = pool.slots[pool.next] or newSpraySlot(spray)
	pool.slots[pool.next] = slot
	local up = if normal and normal.Magnitude > 0.1 then normal.Unit else Vector3.yAxis
	local side = up:Cross(if math.abs(up.Y) > 0.95 then Vector3.xAxis else Vector3.yAxis).Unit
	slot.attachment.WorldCFrame = CFrame.fromMatrix(position, side, up)
	slot.emitter.SpreadAngle = if normal then Vector2.new(65, 65) else Vector2.new(180, 180)
	slot.emitter.Color = colors
	local amount = math.max(1, math.round(count))
	if fresh then -- an emitter created and emitted in the same frame shows nothing
		task.delay(0.05, function()
			slot.emitter:Emit(amount)
		end)
	else
		slot.emitter:Emit(amount)
	end
end

-- Animations and hoops --------------------------------------------------------
function FxKit.animate(seconds: number, step: (alpha: number) -> (), done: (() -> ())?)
	step(0)
	table.insert(animations, { age = 0, seconds = math.max(seconds, 0.01), step = step, done = done })
end

local function stepAnimations(dt: number)
	for index = #animations, 1, -1 do
		local animation = animations[index]
		animation.age += dt
		local alpha = math.min(animation.age / animation.seconds, 1)
		local ok = xpcall(animation.step, function(message: unknown)
			warn(`[FxKit] {message}`)
		end, alpha)
		if not ok or alpha >= 1 then
			table.remove(animations, index)
			if animation.done then
				animation.done()
			end
		end
	end
end

local function newHoop(): Hoop
	local ends = {}
	for index = 1, 2 do
		local attachment = Instance.new("Attachment")
		attachment.Name = "HoopFx"
		attachment.Parent = Workspace.Terrain
		ends[index] = attachment
	end
	local beams = {}
	for index = 1, 2 do
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = ends[index], ends[3 - index]
		beam.FaceCamera = true
		beam.LightEmission = 0.5
		beam.LightInfluence = 0
		beam.Segments = 20
		beam.Enabled = false
		beam.Parent = ends[1]
		beams[index] = beam
	end
	return { ends = ends, beams = beams, turn = 0 }
end

-- A hoop that spreads across the surface facing `normal` and fades.
function FxKit.hoop(
	position: Vector3,
	normal: Vector3,
	color: Color3,
	accent: Color3,
	from: number,
	to: number,
	seconds: number,
	width: number
)
	nextHoop = nextHoop % HOOPS + 1
	local hoop = hoops[nextHoop] or newHoop()
	hoops[nextHoop] = hoop
	hoop.turn += 1
	local turn = hoop.turn
	local up = if normal.Magnitude > 0.1 then normal.Unit else Vector3.yAxis
	local side = up:Cross(if math.abs(up.Y) > 0.95 then Vector3.xAxis else Vector3.yAxis).Unit
	local frame = CFrame.fromMatrix(position, side, up)
	for index, beam in hoop.beams do
		beam.Color = if index == 1 then ColorSequence.new(color, accent) else ColorSequence.new(accent, color)
		beam.Enabled = true
	end
	FxKit.animate(seconds, function(alpha)
		if hoop.turn ~= turn then
			return -- the pool handed this hoop to someone newer
		end
		local radius = from + (to - from) * (1 - (1 - alpha) ^ 3)
		for index, attachment in hoop.ends do
			local angle = index * math.pi
			local out = Vector3.new(math.cos(angle), 0, math.sin(angle))
			local tangent = Vector3.new(-math.sin(angle), 0, math.cos(angle))
			attachment.WorldCFrame = frame * CFrame.fromMatrix(out * radius, tangent, Vector3.yAxis)
		end
		for _, beam in hoop.beams do
			beam.CurveSize0, beam.CurveSize1 = radius * 4 / 3, radius * 4 / 3
			beam.Width0, beam.Width1 = width * (1 - alpha * 0.6), width * (1 - alpha * 0.6)
			beam.Transparency = NumberSequence.new(math.clamp(alpha, 0.1, 1))
		end
	end, function()
		if hoop.turn == turn then
			for _, beam in hoop.beams do
				beam.Enabled = false
			end
		end
	end)
end

-- The one loop ----------------------------------------------------------------
local function run(deltaTime: number)
	local dt, now = math.min(deltaTime, 0.1), os.clock()
	for index, step in steps do
		xpcall(step, function(message: unknown)
			if not failed[index] then
				failed[index] = true -- once: a broken step must not fill the output every frame
				warn(`[FxKit] {message}`)
			end
		end, dt, now)
	end
	stepAnimations(dt)
	stepDebris(dt)
end

local function connect()
	if not connection then
		connection = RunService.PreRender:Connect(run)
	end
end

-- Runs `step` every frame for the rest of the session. Systems register once, never per effect.
function FxKit.onStep(step: (dt: number, now: number) -> ())
	table.insert(steps, step)
	connect()
end

connect()

return FxKit
