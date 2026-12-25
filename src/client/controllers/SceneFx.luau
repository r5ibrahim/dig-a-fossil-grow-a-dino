--!strict
-- A stage: one folder of local, short-lived props with a single step function. Destroying it removes everything.
-- Times are stage times, so slowing the stage slows debris, orbits and rings together.
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

export type Shape = "Block" | "Ball" | "Wedge" | "Cylinder"
export type PartSpec = {
	shape: Shape?,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	material: Enum.Material?,
	transparency: number?,
}
export type DebrisSpec = {
	count: number,
	from: Vector3,
	shape: Shape?,
	size: number,
	colors: { Color3 },
	material: Enum.Material?,
	speed: number,
	up: number, -- extra upward speed
	gravity: number,
	life: number,
	sway: number?, -- leaves and feathers drift sideways and fall slowly
}
type Flyer = {
	part: BasePart,
	velocity: Vector3,
	spin: Vector3,
	turn: CFrame,
	position: Vector3,
	age: number,
	life: number,
	gravity: number,
	sway: number,
}
-- radius, height and spin may be changed at any time; loose shards fly off with the given speed.
export type Orbit = {
	parts: { BasePart },
	center: Vector3,
	radius: number,
	height: number,
	spin: number,
	angle: number,
	wave: number,
}
export type Ring = { ends: { Attachment }, beams: { Beam }, frame: CFrame, radius: number, spin: number, angle: number }
type Step = (dt: number, now: number) -> boolean -- false when finished
export type Stage = {
	folder: Folder,
	anchor: Part,
	steps: { Step },
	flyers: { Flyer },
	rings: { Ring },
	now: number,
	alive: boolean,
}

local SceneFx = {}
local random = Random.new()
local MAX_FLYERS = 90

SceneFx.Textures = {
	sparkle = "rbxasset://textures/particles/sparkles_main.dds",
	ember = "rbxasset://textures/particles/fire_sparks_main.dds",
	smoke = "rbxasset://textures/particles/smoke_main.dds",
	square = "rbxasset://textures/particles/SquareParticle.png",
	star = "rbxasset://textures/sparkle.png",
}

function SceneFx.new(position: Vector3): Stage
	local folder = Instance.new("Folder")
	folder.Name = "SceneStage"
	local anchor = Instance.new("Part")
	anchor.Name = "Anchor"
	anchor.Anchored = true
	anchor.CanCollide, anchor.CanTouch, anchor.CanQuery = false, false, false
	anchor.Transparency = 1
	anchor.Size = Vector3.one
	anchor.Position = position
	anchor.Parent = folder
	folder.Parent = Workspace
	return { folder = folder, anchor = anchor, steps = {}, flyers = {}, rings = {}, now = 0, alive = true }
end

function SceneFx.destroy(stage: Stage)
	stage.alive = false
	table.clear(stage.steps)
	table.clear(stage.flyers)
	table.clear(stage.rings)
	stage.folder:Destroy()
end

function SceneFx.every(stage: Stage, step: Step)
	table.insert(stage.steps, step)
end

function SceneFx.tween(
	item: Instance,
	seconds: number,
	goal: { [string]: any },
	style: Enum.EasingStyle?,
	direction: Enum.EasingDirection?
)
	local info = TweenInfo.new(seconds, style or Enum.EasingStyle.Quad, direction or Enum.EasingDirection.Out)
	TweenService:Create(item, info, goal):Play()
end

function SceneFx.part(stage: Stage, spec: PartSpec): BasePart
	local part: BasePart
	if spec.shape == "Wedge" then
		part = Instance.new("WedgePart")
	else
		local basic = Instance.new("Part")
		if spec.shape == "Ball" then
			basic.Shape = Enum.PartType.Ball
		elseif spec.shape == "Cylinder" then
			basic.Shape = Enum.PartType.Cylinder
		end
		part = basic
	end
	part.Anchored = true
	part.CanCollide, part.CanTouch, part.CanQuery = false, false, false
	part.CastShadow = false
	part.Size = spec.size
	part.CFrame = spec.cframe
	part.Color = spec.color
	part.Material = spec.material or Enum.Material.Neon
	part.Transparency = spec.transparency or 0
	part.Parent = stage.folder
	return part
end

function SceneFx.point(stage: Stage, position: Vector3): Attachment
	local attachment = Instance.new("Attachment")
	attachment.Parent = stage.anchor
	attachment.WorldPosition = position
	return attachment
end

-- Starts silent. Make it at least a frame before calling Emit, or nothing shows.
function SceneFx.emitter(
	stage: Stage,
	position: Vector3,
	texture: string,
	colors: { Color3 },
	size: number,
	speed: number,
	rise: number,
	life: number
): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = texture
	emitter.Color = ColorSequence.new(colors[1], colors[2] or colors[1])
	emitter.Rate = 0
	emitter.Lifetime = NumberRange.new(life * 0.6, life)
	emitter.Speed = NumberRange.new(speed * 0.4, speed)
	emitter.SpreadAngle = Vector2.new(180, 180)
	emitter.Acceleration = Vector3.new(0, rise, 0)
	emitter.Drag = 2
	emitter.Rotation = NumberRange.new(0, 360)
	emitter.RotSpeed = NumberRange.new(-120, 120)
	emitter.LightEmission = if texture == SceneFx.Textures.smoke then 0.2 else 0.9
	emitter.LightInfluence = 0
	emitter.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, size * 0.4),
		NumberSequenceKeypoint.new(0.25, size),
		NumberSequenceKeypoint.new(1, 0),
	})
	emitter.Parent = SceneFx.point(stage, position)
	return emitter
end

function SceneFx.beam(stage: Stage, from: Vector3, to: Vector3, color: Color3, width0: number, width1: number): Beam
	local beam = Instance.new("Beam")
	beam.Attachment0, beam.Attachment1 = SceneFx.point(stage, from), SceneFx.point(stage, to)
	beam.Color = ColorSequence.new(color)
	beam.Width0, beam.Width1 = width0, width1
	beam.FaceCamera = true
	beam.LightEmission = 0.4
	beam.LightInfluence = 0
	beam.Transparency = NumberSequence.new(0.35, 1)
	beam.Parent = stage.anchor
	return beam
end

local function placeRing(ring: Ring)
	for index, attachment in ring.ends do
		local angle = ring.angle + index * math.pi
		local out = Vector3.new(math.cos(angle), 0, math.sin(angle))
		local tangent = Vector3.new(-math.sin(angle), 0, math.cos(angle)) -- beams leave along an attachment's X axis
		attachment.WorldCFrame = ring.frame * CFrame.fromMatrix(out * ring.radius, tangent, Vector3.yAxis)
	end
	for _, beam in ring.beams do
		beam.CurveSize0, beam.CurveSize1 = ring.radius * 4 / 3, ring.radius * 4 / 3
	end
end

-- A glowing hoop in the frame's horizontal plane. Change frame, radius and spin freely.
function SceneFx.ring(stage: Stage, frame: CFrame, radius: number, color: Color3, accent: Color3, width: number): Ring
	local ends = { SceneFx.point(stage, frame.Position), SceneFx.point(stage, frame.Position) }
	local beams = {}
	for index = 1, 2 do
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = ends[index], ends[3 - index]
		beam.Color = if index == 1 then ColorSequence.new(color, accent) else ColorSequence.new(accent, color)
		beam.Width0, beam.Width1 = width, width
		beam.FaceCamera = true
		beam.LightEmission = 0.4
		beam.LightInfluence = 0
		beam.Segments = 24
		beam.Transparency = NumberSequence.new(0.15)
		beam.Parent = stage.anchor
		beams[index] = beam
	end
	local ring: Ring = { ends = ends, beams = beams, frame = frame, radius = radius, spin = 2, angle = 0 }
	placeRing(ring)
	table.insert(stage.rings, ring)
	return ring
end

function SceneFx.debris(stage: Stage, spec: DebrisSpec)
	local size = spec.size
	for _ = 1, math.min(spec.count, MAX_FLYERS - #stage.flyers) do
		local direction = random:NextUnitVector()
		local turn = CFrame.Angles(random:NextNumber(0, 6), random:NextNumber(0, 6), 0)
		local thin = if spec.shape == "Ball" then 1 else random:NextNumber(0.2, 0.5)
		local part = SceneFx.part(stage, {
			shape = spec.shape,
			size = Vector3.new(size, size * thin, size * (if spec.shape == "Ball" then 1 else 0.8))
				* random:NextNumber(0.6, 1.2),
			cframe = CFrame.new(spec.from) * turn,
			color = spec.colors[random:NextInteger(1, #spec.colors)],
			material = spec.material,
		})
		table.insert(stage.flyers, {
			part = part,
			velocity = direction * spec.speed * random:NextNumber(0.5, 1) + Vector3.new(0, spec.up, 0),
			spin = random:NextUnitVector() * random:NextNumber(3, 12),
			turn = turn,
			position = spec.from + direction,
			age = 0,
			life = spec.life * random:NextNumber(0.7, 1),
			gravity = spec.gravity,
			sway = spec.sway or 0,
		})
	end
end

-- Shards circling the stage. wave makes neighbours bob in turn.
function SceneFx.orbit(
	stage: Stage,
	center: Vector3,
	count: number,
	size: Vector3,
	color: Color3,
	accent: Color3,
	material: Enum.Material?
): Orbit
	local orbit: Orbit = { parts = {}, center = center, radius = 5, height = 0, spin = 1.5, angle = 0, wave = 0.6 }
	for index = 1, count do
		orbit.parts[index] = SceneFx.part(stage, {
			shape = "Wedge",
			size = size,
			cframe = CFrame.new(center),
			color = if index % 2 == 0 then color else accent,
			material = material,
		})
	end
	SceneFx.every(stage, function(dt, now)
		orbit.angle += orbit.spin * dt
		for index, part in orbit.parts do
			local angle = orbit.angle + index / count * math.pi * 2
			local bob = orbit.height + math.sin(now * 3 + index) * orbit.wave
			part.CFrame = CFrame.new(
				orbit.center + Vector3.new(math.cos(angle) * orbit.radius, bob, math.sin(angle) * orbit.radius)
			) * CFrame.Angles(now * 2 + index, -angle, 0.4)
		end
		return #orbit.parts > 0
	end)
	return orbit
end

-- Lets orbiting shards fly outwards from the centre.
function SceneFx.scatter(stage: Stage, orbit: Orbit, center: Vector3, speed: number)
	for _, part in orbit.parts do
		local offset = part.Position - center
		local out = if offset.Magnitude > 0.1 then offset.Unit else random:NextUnitVector()
		table.insert(stage.flyers, {
			part = part,
			velocity = out * speed + Vector3.new(0, speed * 0.4, 0),
			spin = random:NextUnitVector() * 9,
			turn = part.CFrame.Rotation,
			position = part.Position,
			age = 0,
			life = 1.3,
			gravity = 24,
			sway = 0,
		})
	end
	orbit.parts = {}
end

local function stepFlyers(stage: Stage, dt: number)
	local parts: { BasePart }, frames: { CFrame } = {}, {}
	for index = #stage.flyers, 1, -1 do
		local flyer = stage.flyers[index]
		flyer.age += dt
		if flyer.age >= flyer.life then
			flyer.part:Destroy()
			table.remove(stage.flyers, index)
			continue
		end
		flyer.velocity += Vector3.new(0, -flyer.gravity * dt, 0)
		if flyer.sway > 0 then
			flyer.velocity *= math.exp(-2.5 * dt)
			local phase = flyer.age * 4 + index
			flyer.position += Vector3.new(math.sin(phase), 0, math.cos(phase * 0.8)) * flyer.sway * dt
		end
		flyer.position += flyer.velocity * dt
		flyer.turn *= CFrame.Angles(flyer.spin.X * dt, flyer.spin.Y * dt, flyer.spin.Z * dt)
		local fade = (flyer.age / flyer.life - 0.65) / 0.35
		if fade > 0 then
			flyer.part.Transparency = fade
		end
		table.insert(parts, flyer.part)
		table.insert(frames, CFrame.new(flyer.position) * flyer.turn)
	end
	if #parts > 0 then
		Workspace:BulkMoveTo(parts, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

function SceneFx.step(stage: Stage, dt: number)
	stage.now += dt
	for index = #stage.steps, 1, -1 do
		if not stage.steps[index](dt, stage.now) then
			table.remove(stage.steps, index)
		end
	end
	for _, ring in stage.rings do
		ring.angle += ring.spin * dt
		placeRing(ring)
	end
	stepFlyers(stage, dt)
end

return SceneFx
