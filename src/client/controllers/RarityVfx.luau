--!strict
-- Draws auras on everything tagged RarityVfx. Each rank adds a layer on top of the ones below:
-- 1 sparkles, 3 ring and light, 4 embers, 5 orbiting orbs, 6 light pillar, 7 smoke, 8 shifting colours.
-- Only the nearest few are active.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local RarityLook = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("RarityLook"))

local HIGH = { auras = 24, lights = 8, range = 200 }
local LOW = { auras = 8, lights = 0, range = 90 }
local SCAN_SECONDS = 0.4
local KEEP_BONUS = 0.85 -- active auras count as nearer, so ones at the edge do not flicker

local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"
local EMBER = "rbxasset://textures/particles/fire_sparks_main.dds"
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local WHITE = Color3.new(1, 1, 1)
local RATES = { 1.5, 3, 5, 7, 9, 12, 14, 18 }

-- origin is the centre of the base, relative to host. orbiters circle it: orbs and the two ring ends.
type Orbiter = { attachment: Attachment, angle: number, radius: number, height: number, bob: number, speed: number }
type Aura = {
	host: BasePart,
	low: boolean,
	held: boolean,
	origin: CFrame,
	extras: { Instance },
	orbiters: { Orbiter },
	beams: { Beam },
	light: PointLight?,
	look: RarityLook.Look,
}
type Entry = { instance: Instance, connection: RBXScriptConnection, aura: Aura?, distance: number }

local RarityVfx = {}
local entries: { [Instance]: Entry } = {}

local function emitter(texture: string, color: ColorSequence, rate: number, life: number, size: number): ParticleEmitter
	local result = Instance.new("ParticleEmitter")
	result.Texture = texture
	result.Color = color
	result.Rate = rate
	result.Lifetime = NumberRange.new(life * 0.6, life)
	result.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0),
		NumberSequenceKeypoint.new(0.3, size),
		NumberSequenceKeypoint.new(1, 0),
	})
	result.Speed = NumberRange.new(0.3, 1)
	result.SpreadAngle = Vector2.new(180, 180)
	result.Rotation = NumberRange.new(0, 360)
	result.RotSpeed = NumberRange.new(-60, 60)
	result.LightEmission = 1
	result.LightInfluence = 0
	return result
end

local function biggestPart(model: Instance): BasePart?
	local best: BasePart? = nil
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			if not best or part.Size.Magnitude > best.Size.Magnitude then
				best = part
			end
		end
	end
	return best
end

-- The working end of a held item: the part furthest from the grip.
local function toolTip(model: Model): BasePart?
	local grip = model:GetPivot().Position
	local best: BasePart?, bestDistance = nil, -1
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			local distance = (part.Position - grip).Magnitude
			if distance > bestDistance then
				best, bestDistance = part, distance
			end
		end
	end
	return best
end

-- Where the aura sits: its part, base centre in the world, radius and height.
local function measure(instance: Instance, kind: string): (BasePart?, CFrame, number, number)
	if instance:IsA("BasePart") then
		local size = instance.Size
		return instance, instance.CFrame * CFrame.new(0, -size.Y / 2, 0), math.max(size.X, size.Z) / 2, size.Y
	elseif not instance:IsA("Model") then
		return nil, CFrame.identity, 0, 0
	end
	if kind == "Player" then
		local root = instance.PrimaryPart
		return root, if root then root.CFrame * CFrame.new(0, -2.8, 0) else CFrame.identity, 2.4, 5
	elseif kind == "Tool" then
		local tip = toolTip(instance)
		return tip, if tip then tip.CFrame else CFrame.identity, 0.9, 1
	end
	local host = biggestPart(instance)
	local primary = instance.PrimaryPart
	if host and primary and primary.Transparency < 1 and primary.Size.Magnitude > host.Size.Magnitude * 0.4 then
		host = primary
	end
	local size = instance:GetExtentsSize()
	return host, instance:GetPivot(), math.clamp((size.X + size.Z) / 4, 1, 14), size.Y
end

local function addTrail(aura: Aura, rank: number, colors: ColorSequence)
	local ends = {}
	for index, offset in { 0.5, -0.5 } do
		local attachment = Instance.new("Attachment")
		attachment.Position = Vector3.new(0, offset * (0.5 + rank * 0.12), 0)
		attachment.Parent = aura.host
		ends[index] = attachment
		table.insert(aura.extras, attachment)
	end
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = ends[1], ends[2]
	trail.Color = colors
	trail.Transparency = NumberSequence.new(0.35, 1)
	trail.Lifetime = 0.08 + rank * 0.035
	trail.LightEmission = 0.8
	trail.LightInfluence = 0
	trail.FaceCamera = true
	trail.Parent = aura.host
	table.insert(aura.extras, trail)
end

local function addOrbiter(
	aura: Aura,
	orbiter: { angle: number, radius: number, height: number, bob: number, speed: number }
)
	local attachment = Instance.new("Attachment")
	attachment.Parent = aura.host
	table.insert(aura.extras, attachment)
	table.insert(aura.orbiters, {
		attachment = attachment,
		angle = orbiter.angle,
		radius = orbiter.radius,
		height = orbiter.height,
		bob = orbiter.bob,
		speed = orbiter.speed,
	})
	return attachment
end

local function addBeam(aura: Aura, from: Attachment, to: Attachment, color: ColorSequence, width: number): Beam
	local beam = Instance.new("Beam")
	beam.Attachment0, beam.Attachment1 = from, to
	beam.Color = color
	beam.Width0, beam.Width1 = width, width
	beam.FaceCamera = true
	beam.LightEmission = 1
	beam.LightInfluence = 0
	beam.Parent = aura.host
	table.insert(aura.extras, beam)
	table.insert(aura.beams, beam)
	return beam
end

-- Two half-circle beams between opposite points. The points turn, so the colours travel round.
local function addRing(aura: Aura, radius: number, height: number, width: number, speed: number)
	local ends = {}
	for index = 1, 2 do
		ends[index] =
			addOrbiter(aura, { angle = index * math.pi, radius = radius, height = height, bob = 0, speed = speed })
	end
	local colors = ColorSequence.new(aura.look.color, aura.look.accent)
	local reverse = ColorSequence.new(aura.look.accent, aura.look.color)
	for index = 1, 2 do
		local beam = addBeam(aura, ends[index], ends[3 - index], if index == 1 then colors else reverse, width)
		beam.CurveSize0, beam.CurveSize1 = radius * 4 / 3, radius * 4 / 3
		beam.Segments = 16
		beam.Transparency = NumberSequence.new(0.25)
		beam.LightEmission = 0.3 -- full glow washes the colours out to white
	end
end

local function step(aura: Aura, now: number)
	local origin = aura.origin
	if not aura.held then -- stay level while the body rears up or leans
		local base = aura.host.CFrame * origin
		local look = base.LookVector * Vector3.new(1, 0, 1)
		if look.Magnitude > 0.05 then
			origin = aura.host.CFrame:ToObjectSpace(CFrame.lookAlong(base.Position, look))
		end
	end
	for _, orbiter in aura.orbiters do
		local angle = orbiter.angle + now * orbiter.speed
		local out = Vector3.new(math.cos(angle), 0, math.sin(angle))
		local tangent = Vector3.new(-math.sin(angle), 0, math.cos(angle)) -- beams leave along an attachment's X axis
		local height = orbiter.height + math.sin(now * 1.7 + orbiter.angle) * orbiter.bob
		orbiter.attachment.CFrame = origin
			* CFrame.fromMatrix(out * orbiter.radius + Vector3.new(0, height, 0), tangent, Vector3.yAxis)
	end
end

local function build(entry: Entry, low: boolean): Aura?
	local instance = entry.instance
	local look = RarityLook.read(instance)
	local kind = tostring(instance:GetAttribute("VfxKind"))
	if not look then
		return nil
	end
	-- Traps are meant to surprise people, so only their owner sees the aura.
	if kind == "Trap" and instance:GetAttribute("OwnerUserId") ~= Players.LocalPlayer.UserId then
		return nil
	end
	local host, base, radius, height = measure(instance, kind)
	if not host then
		return nil -- parts may still be streaming in; the next scan tries again
	end
	local rank = look.rank
	local held = kind == "Tool"
	local origin = host.CFrame:ToObjectSpace(base)
	local aura: Aura = {
		host = host,
		low = low,
		held = held,
		origin = origin,
		extras = {},
		orbiters = {},
		beams = {},
		light = nil,
		look = look,
	}
	local size = math.clamp(radius / 3, 0.35, 2.5)
	local colors = ColorSequence.new(look.color:Lerp(WHITE, 0.3), look.accent)
	local function add(item: ParticleEmitter)
		item.Parent = host
		table.insert(aura.extras, item)
	end

	add(emitter(SPARKLE, colors, RATES[rank], 1.4, (0.35 + rank * 0.05) * size))
	if rank >= 4 then
		local embers = emitter(EMBER, colors, (rank - 3) * 3, 1.5, 0.35 * size)
		embers.Acceleration = Vector3.new(0, 2 + rank * 0.4, 0)
		add(embers)
	end
	if rank >= 7 then
		local smoke = emitter(SMOKE, ColorSequence.new(look.color, look.color:Lerp(Color3.new(), 0.6)), 5, 2, 2 * size)
		smoke.Transparency = NumberSequence.new(0.75, 1)
		smoke.LightEmission = 0.4
		add(smoke)
	end
	if held then
		addTrail(aura, rank, colors)
	elseif rank >= 3 then
		addRing(aura, radius, 0.15, 0.12 + rank * 0.05, 0.8)
	end
	if not low then
		if rank >= 5 then
			local count = rank - 3
			for index = 1, count do
				local orb = addOrbiter(aura, {
					angle = index / count * math.pi * 2,
					radius = radius * 1.1,
					height = if held then 0 else height * 0.5,
					bob = height * 0.25,
					speed = if held then 3 else 1.4,
				})
				local glow = emitter(SPARKLE, colors, 24, 0.5, 0.7 * size)
				glow.Speed = NumberRange.new(0)
				glow.Parent = orb
			end
		end
		if rank >= 6 and not held and kind ~= "Player" then
			addRing(aura, radius * 0.7, 0.3, 0.2, -1.2)
			local bottom = addOrbiter(aura, { angle = 0, radius = 0, height = 0, bob = 0, speed = 0 })
			local top = addOrbiter(aura, { angle = 0, radius = 0, height = height + rank * 3, bob = 0, speed = 0 })
			local pillar = addBeam(aura, bottom, top, ColorSequence.new(look.color), radius * 1.3)
			pillar.Transparency = NumberSequence.new(0.8, 1)
		end
	end
	step(aura, os.clock())
	return aura
end

local function setLight(aura: Aura, wanted: boolean)
	if wanted and not aura.light and aura.look.rank >= 3 then
		local light = Instance.new("PointLight")
		light.Color = aura.look.color
		light.Brightness = aura.look.rank * 0.25
		light.Range = 6 + aura.look.rank * 1.5
		light.Parent = aura.host
		aura.light = light
	elseif not wanted and aura.light then
		aura.light:Destroy()
		aura.light = nil
	end
end

local function clear(entry: Entry)
	local aura = entry.aura
	if aura then
		entry.aura = nil
		setLight(aura, false)
		for _, extra in aura.extras do
			extra:Destroy()
		end
	end
end

local function scan()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local settings = ClientState.get("settings")
	local low = settings ~= nil and settings.lowGraphics == true
	local limits = if low then LOW else HIGH
	local nearby: { Entry } = {}
	for instance, entry in entries do
		local aura = entry.aura
		if aura and (aura.low ~= low or not aura.host:IsDescendantOf(instance) and aura.host ~= instance) then
			clear(entry)
		end
		if not instance:IsA("PVInstance") or not instance:IsDescendantOf(Workspace) then
			clear(entry)
			continue
		end
		entry.distance = (instance:GetPivot().Position - camera.CFrame.Position).Magnitude
			* (if entry.aura then KEEP_BONUS else 1)
		if entry.distance <= limits.range then
			table.insert(nearby, entry)
		else
			clear(entry)
		end
	end
	table.sort(nearby, function(a, b)
		return a.distance < b.distance
	end)
	for index, entry in nearby do
		if index > limits.auras then
			clear(entry)
			continue
		end
		entry.aura = entry.aura or build(entry, low)
		if entry.aura then
			setLight(entry.aura, index <= limits.lights)
		end
	end
end

local function animate()
	local now = os.clock()
	local hue = now * 0.12 % 1
	for _, entry in entries do
		local aura = entry.aura
		if aura and not aura.low then
			step(aura, now)
			if aura.look.rank >= RarityLook.MAX_RANK then
				local shifting =
					ColorSequence.new(Color3.fromHSV(hue, 0.55, 1), Color3.fromHSV((hue + 0.4) % 1, 0.55, 1))
				for _, beam in aura.beams do
					beam.Color = shifting
				end
			end
		end
	end
end

local function track(instance: Instance)
	if entries[instance] then
		return
	end
	local entry: Entry
	entry = {
		instance = instance,
		connection = instance:GetAttributeChangedSignal("VfxRank"):Connect(function()
			clear(entry) -- the next scan builds the new look
		end),
		aura = nil,
		distance = math.huge,
	}
	entries[instance] = entry
end

local function untrack(instance: Instance)
	local entry = entries[instance]
	if entry then
		entries[instance] = nil
		entry.connection:Disconnect()
		clear(entry)
	end
end

function RarityVfx.start()
	CollectionService:GetInstanceAddedSignal(RarityLook.TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(RarityLook.TAG):Connect(untrack)
	for _, instance in CollectionService:GetTagged(RarityLook.TAG) do
		track(instance)
	end
	RunService.PreRender:Connect(animate)
	while true do
		scan()
		task.wait(SCAN_SECONDS)
	end
end

return RarityVfx
