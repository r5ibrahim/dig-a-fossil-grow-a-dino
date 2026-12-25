--!strict
-- The local stand-ins for a hatch scene: a copy of the egg that can crack and a copy of the dino.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetLibrary = require(Shared:WaitForChild("assets"):WaitForChild("AssetLibrary"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ModelRig = require(script.Parent:WaitForChild("ModelRig"))
local Types = require(Shared:WaitForChild("Types"))

export type Egg = { rig: ModelRig.Rig, cracks: { BasePart } }
export type Dino = { rig: ModelRig.Rig, scale: number, coat: Highlight, clear: number } -- clear: the coat's final fill

local HatchCast = {}
local CRACKS = 6
local SEGMENTS = 3
local WHITE = Color3.new(1, 1, 1)

local function newCoat(color: Color3, fill: number, outline: number): Highlight
	local coat = Instance.new("Highlight")
	coat.DepthMode = Enum.HighlightDepthMode.Occluded
	coat.FillColor = color
	coat.FillTransparency = fill
	coat.OutlineColor = color:Lerp(WHITE, 0.4)
	coat.OutlineTransparency = outline
	return coat
end

-- Glowing zigzags on the shell, invisible until HatchScene shows them one by one.
local function addCracks(model: Model, color: Color3): { BasePart }
	local cracks: { BasePart } = {}
	local root = model.PrimaryPart
	if not root then
		return cracks
	end
	local radius = math.clamp(math.max(root.Size.X, root.Size.Z) / 2, 1, 2.4)
	local half = math.max(root.Size.Y, 3.8) / 2
	local function onShell(yaw: number, y: number): Vector3
		local share = math.clamp((y - half) / half, -0.95, 0.95)
		local out = radius * math.sqrt(1 - share * share) + 0.03
		return Vector3.new(math.sin(yaw) * out, y, -math.cos(yaw) * out)
	end
	for index = 1, CRACKS do
		local yaw, y = index * 2.4, half * (0.75 + index % 3 * 0.3)
		local from = onShell(yaw, y)
		for segment = 1, SEGMENTS do
			yaw += if segment % 2 == 0 then -0.28 else 0.36
			y += half * 0.2
			local to = onShell(yaw, y)
			local part = Instance.new("Part")
			part.Name = "Crack"
			part.Material = Enum.Material.Neon
			part.Color = color:Lerp(WHITE, 0.5)
			part.CastShadow = false
			part.Transparency = 1
			part.Size = Vector3.new(0.16, 0.12, (to - from).Magnitude + 0.06)
			part.CFrame = model:GetPivot() * CFrame.lookAt((from + to) / 2, to)
			part.Parent = model
			table.insert(cracks, part)
			from = to
		end
	end
	return cracks
end

function HatchCast.egg(tier: number, mutation: string, color: Color3): Egg?
	local model = AssetLibrary.egg(tier)
	local cracks = addCracks(model, color)
	local rig = ModelRig.puppet(model)
	if not rig then
		model:Destroy()
		return nil
	end
	if mutation ~= "Normal" then
		newCoat(GameConfig.mutation(mutation).color, 0.6, 0.3).Parent = model
	end
	return { rig = rig, cracks = cracks }
end

-- Fitted to a size that suits the scene: rarer and bigger dinos stand taller.
function HatchCast.dino(def: Types.DinoDef, record: Types.DinoRecord, rank: number, color: Color3): Dino?
	local model = AssetLibrary.dino(def.archetype, def.color, def.accent, def.id)
	local rig = ModelRig.puppet(model)
	if not rig then
		model:Destroy()
		return nil
	end
	local wanted = (5.5 + rank * 0.55) * GameConfig.size(record.size).scale ^ 0.5
	local mutated = record.mutation ~= "Normal"
	local coat = newCoat(if mutated then GameConfig.mutation(record.mutation).color else color, 0, 0.1)
	coat.Parent = model
	return {
		rig = rig,
		scale = wanted / math.max(rig.size.X, rig.size.Y, rig.size.Z),
		coat = coat,
		clear = if mutated then 0.65 else 1,
	}
end

return HatchCast
