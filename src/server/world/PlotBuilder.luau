--!strict
-- Player bases. A base's own space: origin at ground centre, the arch and yard towards -Z (the front),
-- the dino pen behind. The scenery comes from MapData; this adds what the game uses.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AssetLibrary = require(ReplicatedStorage.Shared.assets.AssetLibrary)
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local BuildKit = require(script.Parent.BuildKit)
local MapPlacer = require(script.Parent.MapPlacer)

local PlotBuilder = {}

local rgb = Color3.fromRGB
local WORLD = GameConfig.World
local HALF_X, HALF_Z = WORLD.plotSize.X / 2, WORLD.plotSize.Z / 2

-- Ids run round the U-shaped hub, so neighbours have neighbouring numbers. `yaw` turns the front
-- towards the plaza.
local SLOTS = {
	{ x = -92, z = 48, yaw = -90 },
	{ x = -92, z = 104, yaw = -90 },
	{ x = -92, z = 160, yaw = -90 },
	{ x = -28, z = 212, yaw = 0 },
	{ x = 28, z = 212, yaw = 0 },
	{ x = 92, z = 160, yaw = 90 },
	{ x = 92, z = 104, yaw = 90 },
	{ x = 92, z = 48, yaw = 90 },
}

-- Positions of the Blender base, in base space.
local PAD_TOP = 0.7
local EGG_PAD = Vector3.new(-16, PAD_TOP, -22)
local TRAINING_PAD = Vector3.new(16, PAD_TOP, -22)
local PEDESTAL_TOP = 3 -- where the egg stands, above the pad
local PEN_CENTRE = Vector3.new(0, 0, 13)
local PEN_SIZE = Vector2.new(32, 28)
local PEN_GATE_Z = -9
local SIGN = Vector3.new(0, 15, -37.2)
local SPAWN = Vector3.new(0, 0, -22)

local MIN_SOLID_SIZE = 1.2
local STONE = rgb(175, 180, 200)
local WHITE = rgb(255, 255, 255)
local COLORS = {
	rgb(255, 90, 90),
	rgb(255, 160, 50),
	rgb(255, 220, 70),
	rgb(90, 215, 100),
	rgb(60, 205, 210),
	rgb(80, 140, 255),
	rgb(170, 100, 255),
	rgb(255, 115, 200),
}

-- Ground CFrame of a base.
function PlotBuilder.slot(index: number): CFrame
	local slot = SLOTS[index]
	return CFrame.new(slot.x, 0, slot.z) * CFrame.Angles(0, math.rad(slot.yaw), 0)
end

-- A plain fence from one local point to another.
local function fence(model: Model, base: CFrame, color: Color3, x0: number, z0: number, x1: number, z1: number)
	local from, to = Vector3.new(x0, 0, z0), Vector3.new(x1, 0, z1)
	local middle = base * CFrame.lookAt((from + to) / 2, to)
	local size = Vector3.new(0.8, 3, (to - from).Magnitude)
	BuildKit.part(model, "Fence", size, middle * CFrame.new(0, 1.5, 0), color)
end

local function standIn(model: Model, base: CFrame, color: Color3)
	BuildKit.decal(model, "Ground", base, WORLD.plotSize.X + 2, WORLD.plotSize.Z, 0.25, rgb(125, 205, 90))
	local x, z = HALF_X - 0.6, HALF_Z - 0.6
	for _, side in { -1, 1 } do
		fence(model, base, color, side * 11, -z, side * x, -z)
		fence(model, base, color, side * x, -z, side * x, z)
		fence(model, base, color, side * 6, PEN_GATE_Z, side * x, PEN_GATE_Z)
		BuildKit.part(model, "ArchPillar", Vector3.new(4, 14, 4), base * CFrame.new(side * 9, 7, -HALF_Z + 1), STONE)
	end
	fence(model, base, color, -x, z, x, z)
	BuildKit.part(model, "ArchBeam", Vector3.new(22, 4, 1.6), base * CFrame.new(0, SIGN.Y, SIGN.Z + 1), color)
	for _, pad in { EGG_PAD, TRAINING_PAD } do
		BuildKit.decal(model, "Pad", base * CFrame.new(pad.X, 0, pad.Z), 14, 14, PAD_TOP, STONE)
	end
end

-- The egg pedestal or training boulder, standing on its pad.
local function placeProp(model: Model, asset: string, ground: CFrame): Model
	local imported = AssetLibrary.hasImported(asset)
	local visual = BuildKit.asset(model, asset, ground)
	if imported then
		for _, solid in MapPlacer.solidsOf(asset) do
			local offset = CFrame.new(solid.pos) * CFrame.Angles(0, math.rad(solid.rot), 0)
			MapPlacer.solid(visual, solid.size, ground * offset)
		end
	else
		for _, item in visual:GetDescendants() do
			if item:IsA("BasePart") and math.min(item.Size.X, item.Size.Y, item.Size.Z) >= MIN_SOLID_SIZE then
				item.CanCollide = true
				item.CanQuery = true
			end
		end
	end
	return visual
end

local function buildStation(
	model: Model,
	base: CFrame,
	index: number,
	name: string,
	tag: string,
	asset: string,
	pad: Vector3
)
	local ground = base * CFrame.new(pad)
	-- The pad stands a little above the floor; this lets players step onto it.
	MapPlacer.solid(model, Vector3.new(14, 0.6, 14), ground * CFrame.new(0, -0.3, 0))
	local visual = placeProp(model, asset, ground)
	local anchor = BuildKit.anchor(model, name, Vector3.new(6, 6, 6), ground)
	anchor:SetAttribute("PlotIndex", index)
	anchor:SetAttribute("TopY", visual:GetAttribute("TopY") or PEDESTAL_TOP)
	CollectionService:AddTag(anchor, tag)
end

local function buildPlot(parent: Instance, index: number)
	local base = PlotBuilder.slot(index)
	local color = COLORS[(index - 1) % #COLORS + 1]
	local model = Instance.new("Model")
	model.Name = "Plot_" .. index
	model:SetAttribute("PlotIndex", index)
	model:SetAttribute("OwnerUserId", 0)

	local footprint = BuildKit.anchor(model, "Base", Vector3.new(WORLD.plotSize.X, 1, WORLD.plotSize.Z), base)
	model.PrimaryPart = footprint

	local area = MapPlacer.build(model, "Base", base)
	if not area.has("Base_Fence") then
		standIn(model, base, color)
	end

	-- PenArea is a flat slab whose top is exactly y = 0: the dinos walk on it.
	BuildKit.part(
		model,
		"PenArea",
		Vector3.new(PEN_SIZE.X, 0.2, PEN_SIZE.Y),
		base * CFrame.new(PEN_CENTRE + Vector3.new(0, -0.1, 0)),
		WHITE,
		{ transparency = 1, collide = false }
	)
	buildStation(model, base, index, "IncubatorAnchor", "Incubator", "IncubatorPedestal", EGG_PAD)
	buildStation(model, base, index, "TrainingAnchor", "TrainingBoulder", "TrainingBoulder", TRAINING_PAD)

	-- PlotService writes the owner's name on it
	BuildKit.sign(model, "Sign", 17, 3, base * CFrame.new(SIGN), {
		{ text = "Empty Base", color = WHITE, height = 1 },
	}, if area.has("Base_Arch") then nil else BuildKit.shade(color, -0.3))
	-- Faces the pen, so players arrive looking at their dinos
	BuildKit.anchor(model, "Spawn", Vector3.new(6, 1, 6), base * CFrame.new(SPAWN) * CFrame.Angles(0, math.pi, 0))
	model.Parent = parent
end

function PlotBuilder.build(parent: Instance)
	for index = 1, WORLD.plotCount do
		buildPlot(parent, index)
	end
end

return PlotBuilder
