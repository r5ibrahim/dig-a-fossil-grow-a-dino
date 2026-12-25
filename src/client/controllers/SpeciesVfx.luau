--!strict
-- Themed effects for the nearest dinos and mounts: what a species sheds (SpeciesThemes), and the breath and dust
-- bursts that go with DinoAnimator's special moves. Rarity auras are RarityVfx, mutations are MutationVfx.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local DinoMoves = require(script.Parent:WaitForChild("DinoMoves"))
local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("GameConfig"))
local SpeciesThemes = require(script.Parent:WaitForChild("SpeciesThemes"))

local HIGH = { active = 12, range = 110 }
local LOW = { active = 4, range = 50 }
local SCAN_SECONDS = 0.4
local KEEP_BONUS = 0.85 -- active ones count as nearer, so ones at the edge do not flicker
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"

type Effect = {
	host: BasePart,
	low: boolean,
	extras: { Instance },
	breath: ParticleEmitter,
	dust: ParticleEmitter,
	flare: ParticleEmitter?, -- the first ambient emitter, for extra bursts
}
type Entry = { model: Model, species: string, rank: number, effect: Effect?, distance: number }

local SpeciesVfx = {}
local entries: { [Instance]: Entry } = {}

local function gradient(colors: { Color3 }): ColorSequence
	if #colors == 1 then
		return ColorSequence.new(colors[1])
	end
	local points = {}
	for index, color in colors do
		table.insert(points, ColorSequenceKeypoint.new((index - 1) / (#colors - 1), color))
	end
	return ColorSequence.new(points)
end

local function emitter(spec: SpeciesThemes.Spec, scale: number): ParticleEmitter
	local result = Instance.new("ParticleEmitter")
	local size = spec.size * scale
	result.Texture = spec.texture
	result.Color = gradient(spec.colors)
	result.Rate = spec.rate
	result.Lifetime = NumberRange.new(spec.life * 0.7, spec.life)
	result.Size = if spec.grow then NumberSequence.new(size * 0.5, size * 1.6) else NumberSequence.new(size, size * 0.3)
	result.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, math.min(spec.clear + 0.3, 1)),
		NumberSequenceKeypoint.new(0.2, spec.clear),
		NumberSequenceKeypoint.new(1, 1),
	})
	result.Speed = NumberRange.new(spec.speed * scale * 0.6, spec.speed * scale)
	result.SpreadAngle = Vector2.new(180, 180)
	result.Acceleration = Vector3.new(0, spec.rise * scale, 0)
	result.LightEmission = spec.glow
	result.LightInfluence = 1 - spec.glow
	if spec.streak then
		result.Orientation = Enum.ParticleOrientation.VelocityParallel
		result.Squash = NumberSequence.new(1.6)
	else
		result.Rotation = NumberRange.new(0, 360)
		result.RotSpeed = NumberRange.new(-60, 60)
	end
	return result
end

local function limbPart(model: Model, limb: string): BasePart?
	local direct = model:FindFirstChild(limb, true)
	if direct and direct:IsA("BasePart") then
		return direct
	end
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") and item:GetAttribute("Limb") == limb then
			return item
		end
	end
	return nil
end

-- Furthest point of a limb part along a world direction.
local function reach(part: BasePart, direction: Vector3): Vector3
	local out = part.CFrame:VectorToObjectSpace(direction)
	local half = part.Size / 2
	return part.CFrame:PointToWorldSpace(out * math.min(half:Dot(out:Abs()), half.Magnitude))
end

local function activate(entry: Entry, low: boolean): Effect?
	local model = entry.model
	local theme = SpeciesThemes[entry.species]
	local host = limbPart(model, "Body") or model.PrimaryPart
	if not theme or not host then
		return nil -- parts may still be streaming in; the next scan tries again
	end
	local pivot, size = model:GetPivot(), model:GetExtentsSize()
	local scale = math.clamp((size.Y + size.Z) / 18, 0.5, 2.5)
	local extras: { Instance } = {}

	local function point(part: BasePart, position: Vector3): Attachment
		local attachment = Instance.new("Attachment")
		attachment.Name = "SpeciesVfx"
		attachment.Parent = part
		attachment.WorldCFrame = pivot.Rotation + position
		table.insert(extras, attachment)
		return attachment
	end
	local mouthPart, tailPart =
		limbPart(model, "Jaw") or limbPart(model, "Head") or host, limbPart(model, "Tail") or host
	local top = host.Position.Y + host.Size.Y * 0.8
	local parents: { [SpeciesThemes.Place]: Instance } = {
		Body = host, -- fills the trunk
		Above = point(host, Vector3.new(host.Position.X, top, host.Position.Z)),
		Feet = point(host, pivot.Position + pivot.UpVector * 0.4),
		Tail = point(tailPart, reach(tailPart, -pivot.LookVector)),
		Mouth = point(mouthPart, reach(mouthPart, pivot.LookVector)),
	}

	local flare: ParticleEmitter? = nil
	for index, spec in theme.ambient do
		if low and index > 1 then
			break
		end
		local ambient = emitter(spec, scale)
		if spec.place == "Mouth" then
			ambient.EmissionDirection = Enum.NormalId.Front
			ambient.SpreadAngle = Vector2.new(14, 14)
		end
		ambient.Parent = parents[spec.place]
		table.insert(extras, ambient)
		flare = flare or ambient
	end
	local breath = emitter(theme.breath, scale)
	breath.Enabled = false
	breath.EmissionDirection = Enum.NormalId.Front
	breath.SpreadAngle = Vector2.new(16, 16)
	breath.Drag = 1.5
	breath.Parent = parents.Mouth
	table.insert(extras, breath)
	local dust = emitter({
		place = "Feet",
		texture = SMOKE,
		colors = theme.dust,
		rate = 0,
		life = 0.8,
		size = 1.4,
		speed = 9,
		rise = 1,
		glow = 0,
		clear = 0.45,
		streak = false,
		grow = true,
	}, scale)
	dust.Enabled = false
	dust.SpreadAngle = Vector2.new(180, 8) -- a flat ring
	dust.EmissionDirection = Enum.NormalId.Front
	dust.Drag = 3
	dust.Parent = parents.Feet
	table.insert(extras, dust)
	return { host = host, low = low, extras = extras, breath = breath, dust = dust, flare = flare }
end

local function deactivate(entry: Entry)
	local effect = entry.effect
	if effect then
		entry.effect = nil
		for _, extra in effect.extras do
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
	for _, entry in entries do
		local effect = entry.effect
		if effect and (effect.low ~= low or not effect.host:IsDescendantOf(entry.model)) then
			deactivate(entry)
		end
		if entry.species == "" then
			entry.species = DinoMoves.speciesOf(entry.model) -- attributes can arrive after the tag
		end
		entry.distance = (entry.model:GetPivot().Position - camera.CFrame.Position).Magnitude
			* (if entry.effect then KEEP_BONUS else 1)
		if entry.distance <= limits.range and SpeciesThemes[entry.species] then
			table.insert(nearby, entry)
		else
			deactivate(entry)
		end
	end
	table.sort(nearby, function(a, b)
		return a.distance < b.distance
	end)
	for index, entry in nearby do
		if index > limits.active then
			deactivate(entry)
		elseif not entry.effect then
			entry.effect = activate(entry, low)
		end
	end
end

local function onCue(model: Model, cue: DinoMoves.Cue)
	local entry = entries[model]
	local effect = if entry then entry.effect else nil
	if not entry or not effect then
		return
	end
	local count = math.ceil((6 + entry.rank * 2) * (if effect.low then 0.4 else 1))
	if cue == "land" then
		effect.dust:Emit(count)
	elseif cue == "flare" then
		if effect.flare then
			effect.flare:Emit(count)
		end
	elseif cue == "roar" then
		effect.breath:Emit(count)
		if entry.rank >= 5 then
			effect.dust:Emit(count) -- the ground shakes
		end
	else -- a breath pours out for about a second
		for _ = 1, 8 do
			if entry.effect ~= effect then
				return
			end
			effect.breath:Emit(math.ceil(count / 4))
			task.wait(0.14)
		end
	end
end

local function track(instance: Instance)
	if entries[instance] or not instance:IsA("Model") then
		return
	end
	local species = DinoMoves.speciesOf(instance)
	local rank = instance:GetAttribute("VfxRank")
	local def = GameConfig.DinoById[species]
	entries[instance] = {
		model = instance,
		species = species,
		rank = if type(rank) == "number" then rank else (def and table.find(GameConfig.RarityOrder, def.rarity)) or 1,
		effect = nil,
		distance = math.huge,
	}
end

local function untrack(instance: Instance)
	local entry = entries[instance]
	if entry then
		entries[instance] = nil
		deactivate(entry)
	end
end

function SpeciesVfx.start()
	DinoMoves.onCue(onCue)
	for _, tag in { "DinoModel", "MountModel" } do
		CollectionService:GetInstanceAddedSignal(tag):Connect(track)
		CollectionService:GetInstanceRemovedSignal(tag):Connect(untrack)
		for _, instance in CollectionService:GetTagged(tag) do
			track(instance)
		end
	end
	while true do
		scan()
		task.wait(SCAN_SECONDS)
	end
end

return SpeciesVfx
