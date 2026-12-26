--!strict
-- Rarity effects on meteors: glow, particles of the element, orbiting pieces, light on the ground, rings
-- and sky beams. MeteorPlan decides what each meteor gets; this builds it in one local folder per meteor.
-- RarityVfx and MutationVfx leave meteors alone.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local FxKit = require(script.Parent:WaitForChild("FxKit"))
local MeteorInfo = require(script.Parent:WaitForChild("MeteorInfo"))
local MeteorPlan = require(script.Parent:WaitForChild("MeteorPlan"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))

local SCAN_SECONDS = 0.35
local v = Vector3.new
local rgb = Color3.fromRGB
local WHITE = Color3.new(1, 1, 1)
local PRISM = { rgb(255, 150, 220), rgb(255, 245, 160), WHITE, rgb(130, 245, 255), rgb(175, 160, 255) }
local NEBULA = { rgb(120, 80, 255), rgb(255, 90, 225), rgb(90, 225, 255), rgb(255, 195, 110) }

-- What circles the rock, by mutation.
type Piece = { size: Vector3, material: Enum.Material, transparency: number, trail: boolean }
local function piece(size: Vector3, material: Enum.Material, transparency: number, trail: boolean): Piece
	return { size = size, material = material, transparency = transparency, trail = trail }
end
local NEON = Enum.Material.Neon
local CUBE = piece(Vector3.one, NEON, 0, false)
local PIECES: { [string]: Piece } = {
	Gold = piece(v(1, 1, 0.35), NEON, 0, false), -- coins
	Diamond = piece(v(0.7, 1.6, 0.7), Enum.Material.Glass, 0.2, false),
	Magma = piece(v(1.3, 1.1, 1.3), Enum.Material.CrackedLava, 0, false),
	Frozen = piece(v(0.8, 1.4, 0.8), Enum.Material.Ice, 0.15, false),
	Void = piece(v(0.6, 1.8, 0.6), Enum.Material.SmoothPlastic, 0, false),
	Astral = piece(v(0.9, 0.9, 0.9), NEON, 0, true), -- stars with tails
	Divine = piece(v(0.45, 1.9, 0.2), NEON, 0.1, false), -- feathers
	Galaxy = piece(v(0.8, 0.8, 0.8), NEON, 0, true),
}

type Mover = { part: BasePart, angle: number, radius: number, height: number, speed: number, tilt: number }
type Hoop = { ends: { Attachment }, beams: { Beam }, center: Vector3, radius: number, spin: number, bend: number }
type Effect = {
	info: MeteorInfo.Info,
	level: number,
	light: boolean,
	beam: boolean,
	pieces: number,
	low: boolean,
	version: number,
	folder: Folder,
	movers: { Mover },
	hoops: { Hoop },
	disc: BasePart?,
}

local MeteorVfx = {}
local effects: { [MeteorInfo.Info]: Effect } = {}

local function sequence(colors: { Color3 }): ColorSequence
	if #colors == 1 then
		return ColorSequence.new(colors[1])
	end
	local points = {}
	for index, color in colors do
		points[index] = ColorSequenceKeypoint.new((index - 1) / (#colors - 1), color)
	end
	return ColorSequence.new(points)
end

local function tint(look: RarityLook.Meteor, name: MeteorPlan.Tint): ColorSequence
	if name == "prism" then
		return sequence(PRISM)
	elseif name == "nebula" then
		return sequence(NEBULA)
	elseif name == "white" then
		return sequence({ WHITE, look.glow })
	elseif name == "dark" then
		return sequence({ look.body, look.bodyDark })
	elseif name == "accent" then
		return sequence({ look.accent, look.glow })
	elseif name == "stage" then
		return sequence({ look.stage, look.stage:Lerp(WHITE, 0.4) })
	end
	return sequence({ look.glow:Lerp(WHITE, 0.25), look.glow })
end

local function emitter(effect: Effect, spec: MeteorPlan.Emitter, parent: Instance)
	local info = effect.info
	local size = if spec.halo then spec.size * info.radius else spec.size
	local result = Instance.new("ParticleEmitter")
	result.Texture = FxKit.TEXTURES[spec.texture]
	result.Color = tint(info.look, spec.tint)
	result.Rate = spec.rate
	result.Lifetime = NumberRange.new(spec.life * 0.65, spec.life)
	result.Speed = NumberRange.new(spec.speed * 0.5, spec.speed)
	result.Acceleration = v(0, spec.rise, 0)
	result.LightEmission = spec.light
	result.LightInfluence = 0
	result.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, size * 0.3),
		NumberSequenceKeypoint.new(0.35, size),
		NumberSequenceKeypoint.new(1, if spec.halo then size else 0),
	})
	result.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.25, spec.clear),
		NumberSequenceKeypoint.new(0.7, spec.clear),
		NumberSequenceKeypoint.new(1, 1),
	})
	if spec.squash ~= 0 then
		result.Squash = NumberSequence.new(spec.squash)
	else
		result.Rotation = NumberRange.new(0, 360)
		result.RotSpeed = NumberRange.new(-70, 70)
	end
	if spec.halo then
		result.ZOffset = -info.radius * 0.5 -- the glow sits behind the rock, not over it
		result.LockedToPart = true
	end
	if parent:IsA("BasePart") then
		result.Shape = if spec.shape == "surface" or spec.shape == "inward"
			then Enum.ParticleEmitterShape.Sphere
			else Enum.ParticleEmitterShape.Box
		result.ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface
		result.ShapeInOut = if spec.shape == "inward"
			then Enum.ParticleEmitterShapeInOut.Inward
			else Enum.ParticleEmitterShapeInOut.Outward
		result.EmissionDirection = Enum.NormalId.Top
	end
	result.Parent = parent
end

local function host(effect: Effect, size: Vector3, position: Vector3): Part
	return FxKit.part(effect.folder, size, CFrame.new(position), WHITE, Enum.Material.SmoothPlastic, 1)
end

local function emitters(effect: Effect, anchor: Part, list: { MeteorPlan.Emitter })
	local info = effect.info
	local base, radius, height = info.base, info.radius, info.height
	local hosts: { [string]: Instance } = {}
	for _, spec in list do
		local shape: string = spec.shape
		local parent = hosts[shape]
		if not parent then
			local middle = base + v(0, height * 0.5, 0)
			if shape == "surface" then
				parent = host(effect, v(radius * 2.1, height * 1.05, radius * 2.1), middle)
			elseif shape == "inward" then
				parent = host(effect, v(radius * 3.4, height * 1.7, radius * 3.4), middle)
			elseif shape == "top" then
				parent = host(effect, v(radius * 1.8, 0.2, radius * 1.8), base + v(0, height * 1.15, 0))
			elseif shape == "ground" then
				parent = host(effect, v(radius * 2.8, 0.2, radius * 2.8), base + v(0, 0.6, 0))
			else
				local attachment = Instance.new("Attachment")
				attachment.Parent = anchor
				parent = attachment
			end
			hosts[shape] = parent
		end
		emitter(effect, spec, parent :: Instance)
	end
end

local function point(anchor: Part, position: Vector3): Attachment
	local attachment = Instance.new("Attachment")
	attachment.Parent = anchor
	attachment.WorldPosition = position
	return attachment
end

local function beam(anchor: Part, from: Attachment, to: Attachment, color: ColorSequence): Beam
	local result = Instance.new("Beam")
	result.Attachment0, result.Attachment1 = from, to
	result.Color = color
	result.FaceCamera = true
	result.LightEmission = 0.8
	result.LightInfluence = 0
	result.Parent = anchor
	return result
end

-- A circle made of two curved beams; step() turns and tilts it.
local function hoop(effect: Effect, anchor: Part, center: Vector3, radius: number, width: number, spin: number)
	local look = effect.info.look
	local ends = { point(anchor, center), point(anchor, center) }
	local beams = {}
	for index = 1, 2 do
		local from, to = look.glow, look.accent
		if index == 2 then
			from, to = to, from
		end
		local half = beam(anchor, ends[index], ends[3 - index], ColorSequence.new(from, to))
		half.Width0, half.Width1 = width, width
		half.Segments = 20
		half.CurveSize0, half.CurveSize1 = radius * 4 / 3, radius * 4 / 3
		half.Transparency = NumberSequence.new(0.2)
		beams[index] = half
	end
	table.insert(effect.hoops, { ends = ends, beams = beams, center = center, radius = radius, spin = spin, bend = 0 })
end

local function movers(effect: Effect, orbit: number, spiral: number)
	local info = effect.info
	local look = info.look
	local shape = PIECES[info.mutation] or CUBE
	local scale = info.radius * 0.11
	for index = 1, math.min(orbit + spiral, effect.pieces) do
		local arm = index - orbit -- above zero for the spiral
		local color = if arm > 0
			then NEBULA[(arm - 1) % #NEBULA + 1]
			elseif index % 2 == 0 then look.glow
			else look.accent
		local material = if arm > 0 then NEON else shape.material
		local size = if arm > 0 then Vector3.one * scale * 0.7 else shape.size * scale
		local frame = CFrame.new(info.base)
		local part = FxKit.part(effect.folder, size, frame, color, material, if arm > 0 then 0 else shape.transparency)
		if (arm > 0 and arm % 3 == 1) or (arm <= 0 and shape.trail) then
			local top, bottom = Instance.new("Attachment"), Instance.new("Attachment")
			top.Position, bottom.Position = v(0, size.Y / 2, 0), v(0, -size.Y / 2, 0)
			top.Parent, bottom.Parent = part, part
			local trail = Instance.new("Trail")
			trail.Attachment0, trail.Attachment1 = top, bottom
			trail.Color = ColorSequence.new(color)
			trail.Transparency = NumberSequence.new(0.25, 1)
			trail.Lifetime = 0.45
			trail.LightEmission = 0.8
			trail.LightInfluence = 0
			trail.FaceCamera = true
			trail.Parent = part
		end
		local mover: Mover
		if arm > 0 then
			local step = math.ceil(arm / 2)
			mover = {
				part = part,
				angle = (arm % 2) * math.pi + step * 0.5,
				radius = info.radius * (1.15 + step * 0.09),
				height = info.height * 0.1 + step * info.height * 0.12,
				speed = 0.9,
				tilt = 0,
			}
		else
			mover = {
				part = part,
				angle = index / math.max(orbit, 1) * math.pi * 2,
				radius = info.radius * (1.3 + (index % 2) * 0.15),
				height = info.height * (0.35 + (index % 3) * 0.18),
				speed = if info.mutation == "Void" then -1.6 else 0.7 + (index % 2) * 0.25,
				tilt = if info.mutation == "Astral" then 0.35 else 0.12,
			}
		end
		table.insert(effect.movers, mover)
	end
end

local function build(info: MeteorInfo.Info, grant: MeteorPlan.Grant, low: boolean): Effect
	local folder = Instance.new("Folder")
	folder.Name = "MeteorFx"
	local effect: Effect = {
		info = info,
		level = grant.level,
		light = grant.light,
		beam = grant.beam,
		pieces = grant.pieces,
		low = low,
		version = info.version,
		folder = folder,
		movers = {},
		hoops = {},
		disc = nil,
	}
	local parts = MeteorPlan.features(info.look.rank, info.zone, grant.level, low)
	local look, base, radius, height = info.look, info.base, info.radius, info.height
	local anchor = host(effect, Vector3.one, base + v(0, height * 0.5, 0))
	anchor.Name = "Anchor"
	emitters(effect, anchor, parts.emitters)

	if grant.light and parts.light then
		local light = Instance.new("PointLight")
		light.Color = look.glow
		light.Brightness = parts.light.brightness
		light.Range = parts.light.range + radius
		light.Parent = anchor
	end
	if parts.ground then
		local material = if info.mutation == "Frozen" then Enum.Material.Ice else NEON
		local frame = CFrame.new(base + v(0, 0.12, 0)) * CFrame.Angles(0, 0, math.pi / 2)
		local disc = FxKit.part(folder, v(0.12, radius * 2.9, radius * 2.9), frame, look.glow, material, 0.72)
		disc.Shape = Enum.PartType.Cylinder
		effect.disc = disc
	end
	if parts.ring then
		hoop(effect, anchor, base + v(0, height * 0.5, 0), radius * 1.45, 0.35 + look.rank * 0.05, 0.9)
	end
	if parts.halo then
		hoop(effect, anchor, base + v(0, height + 3.5, 0), radius * 0.6, 0.6, -0.6)
		local middle = point(anchor, base + v(0, height * 0.6, 0))
		for index = 1, 5 do
			local angle = index / 5 * math.pi * 2
			local out = v(math.cos(angle) * radius * 1.5, height * 1.35, math.sin(angle) * radius * 1.5)
			local ray = beam(anchor, middle, point(anchor, base + out), ColorSequence.new(look.accent, look.glow))
			ray.Width0, ray.Width1 = radius * 0.15, radius * 0.5
			ray.Transparency = NumberSequence.new(0.6, 1)
		end
	end
	if grant.beam and parts.beam then
		local bottom = point(anchor, base + v(0, height * 0.8, 0))
		local top = point(anchor, base + v(0, height + parts.beam.height, 0))
		local colors = if look.rank >= MeteorPlan.MAX_RANK
			then sequence({ look.glow, NEBULA[1], look.accent })
			else sequence({ look.glow:Lerp(WHITE, 0.3), look.glow })
		local column = beam(anchor, bottom, top, colors)
		column.Width0, column.Width1 = parts.beam.width, parts.beam.width * 0.6
		column.Transparency = NumberSequence.new(0.3, 1)
		if look.rank >= MeteorPlan.MAX_RANK then
			local core = beam(anchor, bottom, top, ColorSequence.new(WHITE))
			core.Width0, core.Width1 = parts.beam.width * 0.3, parts.beam.width * 0.15
			core.Transparency = NumberSequence.new(0.2, 1)
		end
	end
	movers(effect, parts.orbit, parts.spiral)
	folder.Parent = FxKit.folder()
	return effect
end

local function clear(info: MeteorInfo.Info)
	local effect = effects[info]
	if effect then
		effects[info] = nil
		effect.folder:Destroy()
	end
end

local function step(_: number, now: number)
	local moved: { BasePart }, frames: { CFrame } = {}, {}
	for _, effect in effects do
		local base = effect.info.base
		for _, mover in effect.movers do
			local angle = mover.angle + now * mover.speed
			local offset = v(math.cos(angle) * mover.radius, 0, math.sin(angle) * mover.radius)
			local bob = math.sin(now * 1.6 + mover.angle) * 0.6 + offset.X * mover.tilt
			table.insert(moved, mover.part)
			table.insert(
				frames,
				CFrame.new(base + offset + v(0, mover.height + bob, 0)) * CFrame.Angles(now + mover.angle, -angle, 0.5)
			)
		end
		for _, ring in effect.hoops do
			local turn = now * ring.spin
			-- The ring tips and stretches slowly, as if space were bending round the rock.
			local frame = CFrame.new(ring.center)
				* CFrame.Angles(math.sin(now * 0.7) * 0.35, 0, math.cos(now * 0.5) * 0.25)
			local radius = ring.radius * (1 + math.sin(now * 1.3) * 0.08)
			for index, attachment in ring.ends do
				local angle = turn + index * math.pi
				local out = v(math.cos(angle), 0, math.sin(angle))
				local tangent = v(-math.sin(angle), 0, math.cos(angle)) -- beams leave along an attachment's X axis
				attachment.WorldCFrame = frame * CFrame.fromMatrix(out * radius, tangent, Vector3.yAxis)
			end
			for _, half in ring.beams do
				half.CurveSize0, half.CurveSize1 = radius * 4 / 3, radius * 4 / 3
			end
		end
		local disc = effect.disc
		if disc then
			disc.Transparency = 0.72 + math.sin(now * 2) * 0.08
		end
	end
	if #moved > 0 then
		Workspace:BulkMoveTo(moved, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
end

local function scan()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local low = FxKit.isLow()
	local position = camera.CFrame.Position
	local items: { MeteorPlan.Item } = {}
	for instance, info in MeteorInfo.all() do
		-- The boss keeps its own aura from RarityVfx.
		if info.id == "BOSS" or not instance:IsDescendantOf(Workspace) or not MeteorInfo.refresh(info) then
			clear(info)
			continue
		end
		table.insert(items, {
			key = info,
			rank = info.look.rank,
			zone = info.zone,
			distance = (info.base - position).Magnitude,
			active = effects[info] ~= nil,
		})
	end
	local grants = MeteorPlan.allocate(items, low)
	for info in effects do
		if not grants[info] then
			clear(info)
		end
	end
	for key, grant in grants do
		local info = key :: MeteorInfo.Info
		local current = effects[info]
		if
			current
			and current.level == grant.level
			and current.light == grant.light
			and current.beam == grant.beam
			and current.pieces == grant.pieces
			and current.low == low
			and current.version == info.version
		then
			continue
		end
		clear(info)
		effects[info] = build(info, grant, low)
	end
end

function MeteorVfx.start()
	MeteorInfo.observe(function() end, clear)
	FxKit.onStep(step)
	while true do
		xpcall(scan, function(message: unknown)
			warn(`[MeteorVfx] {message}`)
		end)
		task.wait(SCAN_SECONDS)
	end
end

return MeteorVfx
