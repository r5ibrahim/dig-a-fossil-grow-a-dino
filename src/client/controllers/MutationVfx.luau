--!strict
-- Client looks for instances tagged MutationVfx. Only the nearest few are lit up at a time.
-- Meteors (DigNode) are MeteorVfx's: this draws loot, dinos and eggs.
-- GraphicsController thins particle rates in low graphics; this module drops highlights, lights and range.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("GameConfig"))

local TAG = "MutationVfx"
local HIGH = { effects = 36, highlights = 18, lights = 12, range = 220 }
local LIGHT_SHARE = 0.4 -- several lit things often stand together, and full lights bleach the ground
local LOW = { effects = 12, highlights = 0, lights = 0, range = 100 }
local SCAN_SECONDS = 0.4
local PULSE_SECONDS = 0.1
local KEEP_BONUS = 0.85 -- active effects count as nearer, so ones at the edge do not flicker

-- fill is the highlight's transparency; pulse is how far it swings around that value.
type Look = { fill: number, light: number, pulse: number, special: string?, particles: { ParticleEmitter } }
type Coat = { highlight: Highlight?, tinted: { [BasePart]: { from: Color3, to: Color3 } } }
type Effect = { host: BasePart, look: Look, color: Color3, extras: { Instance }, light: PointLight?, coat: Coat }
type Entry = {
	instance: Instance,
	mutation: string,
	connection: RBXScriptConnection,
	effect: Effect?,
	distance: number,
}

local rgb = Color3.fromRGB
local range = NumberRange.new
local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"
local STAR = "rbxasset://textures/sparkle.png"
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local SPARK = "rbxasset://textures/particles/fire_sparks_main.dds"
local WHITE = rgb(255, 255, 255)
local GALAXY = { rgb(110, 70, 255), rgb(255, 90, 225), rgb(90, 225, 255), rgb(255, 190, 110) }

-- Builds a template emitter. clear is the base transparency; rise is vertical acceleration.
local function particles(
	texture: string,
	colors: { Color3 },
	rate: number,
	life: NumberRange,
	size: number,
	speed: NumberRange,
	rise: number,
	glow: number,
	clear: number
): ParticleEmitter
	local points = {}
	for index, color in colors do
		table.insert(points, ColorSequenceKeypoint.new((index - 1) / math.max(1, #colors - 1), color))
	end
	if #points == 1 then
		table.insert(points, ColorSequenceKeypoint.new(1, colors[1]))
	end
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = texture
	emitter.Color = ColorSequence.new(points)
	emitter.Rate = rate
	emitter.Lifetime = life
	emitter.Size = NumberSequence.new(size)
	emitter.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.25, clear),
		NumberSequenceKeypoint.new(0.6, clear),
		NumberSequenceKeypoint.new(1, 1),
	})
	emitter.Speed = speed
	emitter.SpreadAngle = Vector2.new(180, 180)
	emitter.Acceleration = Vector3.new(0, rise, 0)
	emitter.Rotation = range(0, 360)
	emitter.RotSpeed = range(-80, 80)
	emitter.LightEmission = glow
	emitter.LightInfluence = 1 - glow
	return emitter
end

local function look(fill: number, light: number, pulse: number, special: string?, list: { ParticleEmitter }): Look
	return { fill = fill, light = light, pulse = pulse, special = special, particles = list }
end

local LOOKS: { [string]: Look } = {
	Gold = look(0.6, 1, 0.18, nil, {
		particles(SPARKLE, { rgb(255, 240, 150), rgb(255, 190, 30) }, 7, range(0.5, 1), 0.8, range(0.5, 1.5), 0, 1, 0),
	}),
	Diamond = look(0.55, 1.2, 0.12, nil, {
		particles(STAR, { WHITE, rgb(120, 235, 255) }, 11, range(0.25, 0.6), 1, range(0, 0.5), 0, 1, 0),
	}),
	Magma = look(0.6, 2, 0.1, nil, {
		particles(SPARK, { rgb(255, 210, 80), rgb(255, 60, 10) }, 14, range(0.8, 1.5), 0.5, range(2, 5), 4, 1, 0),
		particles(SMOKE, { rgb(70, 45, 45) }, 3, range(1, 1.8), 1.4, range(1, 2), 2, 0, 0.7),
	}),
	Frozen = look(0.5, 0.8, 0, nil, {
		particles(SMOKE, { rgb(225, 245, 255) }, 7, range(1.4, 2.4), 2, range(0.3, 1), -1, 0.3, 0.75),
		particles(SPARKLE, { WHITE }, 4, range(0.8, 1.4), 0.4, range(0.3, 1), -2, 0.8, 0),
	}),
	Void = look(0.35, 1.2, 0, nil, {
		particles(SMOKE, { rgb(60, 10, 110), rgb(15, 5, 30) }, 10, range(1, 2), 2.2, range(0.5, 2), 2, 0, 0.45),
		particles(SPARKLE, { rgb(200, 90, 255) }, 5, range(0.5, 1), 0.5, range(1, 3), 0, 1, 0),
	}),
	Astral = look(0.55, 1.5, 0.1, nil, {
		particles(STAR, { WHITE, rgb(130, 150, 255) }, 13, range(1, 2.2), 0.8, range(0.3, 1.2), 0.5, 1, 0),
	}),
	Divine = look(0.6, 2.5, 0.1, "rays", {
		particles(SPARKLE, { WHITE, rgb(255, 235, 140) }, 10, range(1, 2), 0.7, range(1, 2), 3, 1, 0),
	}),
	Galaxy = look(0.45, 2.2, 0, "cycle", {
		particles(STAR, GALAXY, 14, range(1, 2), 0.8, range(0.5, 2), 0, 1, 0),
		particles(SMOKE, { GALAXY[1], GALAXY[2] }, 5, range(1.2, 2), 2, range(0.3, 1), 0, 0.6, 0.75),
	}),
}

local MutationVfx = {}
local entries: { [Instance]: Entry } = {}

-- Three soft beams fanning up from the base. They follow the host part.
local function addRays(host: BasePart, color: Color3, height: number, extras: { Instance })
	local function point(offset: Vector3): Attachment
		local attachment = Instance.new("Attachment")
		attachment.Parent = host
		attachment.WorldPosition = host.Position + offset * height
		table.insert(extras, attachment)
		return attachment
	end
	local base = point(Vector3.new(0, -0.4, 0))
	for index = 1, 3 do
		local angle = index / 3 * math.pi * 2
		local beam = Instance.new("Beam")
		beam.Attachment0 = base
		beam.Attachment1 = point(Vector3.new(math.cos(angle) * 0.35, 1.1, math.sin(angle) * 0.35))
		beam.Color = ColorSequence.new(color)
		beam.Width0 = height * 0.12
		beam.Width1 = height * 0.4
		beam.FaceCamera = true
		beam.LightEmission = 1
		beam.LightInfluence = 0
		beam.Transparency = NumberSequence.new(0.65, 1)
		beam.Parent = base
	end
end

local function visibleParts(instance: Instance): { BasePart }
	local parts: { BasePart } = {}
	if instance:IsA("BasePart") and instance.Transparency < 1 then
		table.insert(parts, instance)
	end
	for _, child in instance:GetDescendants() do
		if child:IsA("BasePart") and child.Transparency < 1 then
			table.insert(parts, child)
		end
	end
	return parts
end

local function removeCoat(coat: Coat)
	if coat.highlight then
		coat.highlight:Destroy()
		coat.highlight = nil
	end
	for part, colors in coat.tinted do
		if part.Color == colors.to then -- leave it alone if the server recoloured it since
			part.Color = colors.from
		end
	end
	table.clear(coat.tinted)
end

-- A Highlight when there is budget for one, otherwise a plain tint on the parts.
local function applyCoat(entry: Entry, effect: Effect, wantsHighlight: boolean)
	local coat = effect.coat
	if wantsHighlight and not coat.highlight then
		removeCoat(coat)
		local highlight = Instance.new("Highlight")
		highlight.DepthMode = Enum.HighlightDepthMode.Occluded
		highlight.FillColor = effect.color
		highlight.FillTransparency = effect.look.fill
		highlight.OutlineColor = effect.color:Lerp(WHITE, 0.4)
		highlight.OutlineTransparency = 0.25
		highlight.Adornee = entry.instance
		highlight.Parent = entry.instance
		coat.highlight = highlight
	elseif not wantsHighlight and (coat.highlight or next(coat.tinted) == nil) then
		removeCoat(coat)
		for _, part in visibleParts(entry.instance) do
			local from = part.Color
			part.Color = from:Lerp(effect.color, 0.5)
			coat.tinted[part] = { from = from, to = part.Color }
		end
	end
end

local function applyLight(effect: Effect, wantsLight: boolean)
	if wantsLight and not effect.light then
		local light = Instance.new("PointLight")
		light.Color = effect.color
		light.Brightness = effect.look.light * LIGHT_SHARE
		light.Range = math.clamp(effect.host.Size.Magnitude * 2, 8, 24)
		light.Parent = effect.host
		effect.light = light
	elseif not wantsLight and effect.light then
		effect.light:Destroy()
		effect.light = nil
	end
end

local function deactivate(entry: Entry)
	local effect = entry.effect
	if effect then
		entry.effect = nil
		removeCoat(effect.coat)
		applyLight(effect, false)
		for _, extra in effect.extras do
			extra:Destroy()
		end
	end
end

local function activate(entry: Entry): Effect?
	local host: BasePart? = nil -- the biggest visible part, which the particles then fill
	for _, part in visibleParts(entry.instance) do
		if not host or part.Size.Magnitude > host.Size.Magnitude then
			host = part
		end
	end
	if not host then
		return nil -- parts may still be streaming in; the next scan tries again
	end
	local instance = entry.instance
	local extent = if instance:IsA("Model") then instance:GetExtentsSize().Magnitude else host.Size.Magnitude
	local chosen = LOOKS[entry.mutation]
	local color = GameConfig.mutation(entry.mutation).color
	local extras: { Instance } = {}
	for _, template in chosen.particles do
		local emitter = template:Clone()
		emitter.Size = NumberSequence.new(template.Size.Keypoints[1].Value * math.clamp(extent / 9, 0.5, 3))
		emitter.Parent = host
		table.insert(extras, emitter)
	end
	if chosen.special == "rays" then
		addRays(host, color, math.clamp(extent, 3, 24), extras)
	end
	local coat: Coat = { highlight = nil, tinted = {} }
	local effect: Effect = { host = host, look = chosen, color = color, extras = extras, light = nil, coat = coat }
	entry.effect = effect
	return effect
end

local function scan()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local settings = ClientState.get("settings")
	local limits = if settings and settings.lowGraphics then LOW else HIGH
	local nearby: { Entry } = {}
	for instance, entry in entries do
		if not LOOKS[entry.mutation] or not instance:IsA("PVInstance") then
			continue
		end
		if CollectionService:HasTag(instance, "DigNode") then
			deactivate(entry)
			continue
		end
		if entry.effect and not entry.effect.host:IsDescendantOf(instance) then
			deactivate(entry) -- the host part streamed out or was rebuilt
		end
		entry.distance = (instance:GetPivot().Position - camera.CFrame.Position).Magnitude
		if entry.effect then
			entry.distance *= KEEP_BONUS
		end
		if entry.distance <= limits.range then
			table.insert(nearby, entry)
		else
			deactivate(entry)
		end
	end
	table.sort(nearby, function(a, b)
		return a.distance < b.distance
	end)
	for index, entry in nearby do
		if index > limits.effects then
			deactivate(entry)
			continue
		end
		local effect = entry.effect or activate(entry)
		if effect then
			applyCoat(entry, effect, index <= limits.highlights)
			applyLight(effect, index <= limits.lights)
		end
	end
end

local function pulse()
	local now = os.clock()
	local step = now * 0.7 % #GALAXY
	local index = math.floor(step) + 1
	local galaxy = GALAXY[index]:Lerp(GALAXY[index % #GALAXY + 1], step % 1)
	for _, entry in entries do
		local effect = entry.effect
		local highlight = if effect then effect.coat.highlight else nil
		if not effect or not highlight then
			continue
		end
		if effect.look.special == "cycle" then
			highlight.FillColor = galaxy
			highlight.OutlineColor = galaxy:Lerp(WHITE, 0.4)
			if effect.light then
				effect.light.Color = galaxy
			end
		end
		if effect.look.pulse > 0 then
			highlight.FillTransparency = effect.look.fill + math.sin(now * 3) * effect.look.pulse
		end
	end
end

local function track(instance: Instance)
	if entries[instance] then
		return
	end
	local function readMutation(): string
		local value = instance:GetAttribute("Mutation")
		return if type(value) == "string" then value else "Normal"
	end
	local entry: Entry
	entry = {
		instance = instance,
		mutation = readMutation(),
		connection = instance:GetAttributeChangedSignal("Mutation"):Connect(function()
			deactivate(entry)
			entry.mutation = readMutation() -- the next scan builds the new look
		end),
		effect = nil,
		distance = math.huge,
	}
	entries[instance] = entry
end

local function untrack(instance: Instance)
	local entry = entries[instance]
	if entry then
		entries[instance] = nil
		entry.connection:Disconnect()
		deactivate(entry)
	end
end

function MutationVfx.start()
	CollectionService:GetInstanceAddedSignal(TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(untrack)
	for _, instance in CollectionService:GetTagged(TAG) do
		track(instance)
	end
	task.spawn(function()
		local sinceScan = SCAN_SECONDS
		while true do
			if sinceScan >= SCAN_SECONDS then
				sinceScan = 0
				scan()
			end
			pulse()
			sinceScan += task.wait(PULSE_SECONDS)
		end
	end)
end

return MutationVfx
