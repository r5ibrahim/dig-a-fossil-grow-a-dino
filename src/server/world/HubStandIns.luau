--!strict
-- Plain block scenery for the hub, used piece by piece while the Blender models are not imported.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AssetLibrary = require(ReplicatedStorage.Shared.assets.AssetLibrary)
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local BuildKit = require(script.Parent.BuildKit)

local HubStandIns = {}

local rgb = Color3.fromRGB
local WORLD = GameConfig.World
local HALF_WIDTH = WORLD.hubWidth / 2
local CENTRE_Z = 96
local CLIFF_HEIGHT = 32
local CLIFF_FRONT = 20 -- depth of the cliffs on either side of the lane

local PATH = rgb(245, 215, 150)
local ROCK = rgb(205, 135, 85)
local STONE = rgb(175, 180, 200)
local WOOD = rgb(150, 95, 55)
local AMBER = rgb(255, 170, 40)

function HubStandIns.paths(hub: Instance)
	BuildKit.decal(hub, "Path", CFrame.new(0, 0, 36), 20, 72, 0.1, PATH)
	BuildKit.disc(hub, "Plaza", CFrame.new(0, 0, CENTRE_Z), 64, 0.14, PATH)
	BuildKit.decal(hub, "Path", CFrame.new(0, 0, 160), 20, 80, 0.1, PATH)
end

function HubStandIns.cliffs(hub: Instance)
	local function cliff(x: number, z: number, width: number, depth: number)
		local size = Vector3.new(width, CLIFF_HEIGHT, depth)
		BuildKit.part(hub, "Cliff", size, CFrame.new(x, CLIFF_HEIGHT / 2, z), ROCK)
	end
	local thick = WORLD.wallDepth
	local laneHalf = WORLD.stageWidth / 2
	for _, side in { -1, 1 } do
		cliff(side * (HALF_WIDTH + thick / 2), WORLD.hubDepth / 2, thick, WORLD.hubDepth)
		cliff(side * (laneHalf + HALF_WIDTH) / 2, CLIFF_FRONT / 2, HALF_WIDTH - laneHalf, CLIFF_FRONT)
	end
	cliff(0, WORLD.hubDepth - 2 + thick / 2, WORLD.hubWidth + thick * 2, thick)
end

function HubStandIns.gate(hub: Instance)
	for _, side in { -1, 1 } do
		BuildKit.part(hub, "GatePost", Vector3.new(8, 30, 8), CFrame.new(side * 31.5, 15, 24), WOOD)
	end
	BuildKit.part(hub, "GateBeam", Vector3.new(72, 4, 4), CFrame.new(0, 27, 24), WOOD)
	BuildKit.part(hub, "GateBoard", Vector3.new(24, 7, 1.2), CFrame.new(0, 20, 24), WOOD, { collide = false })
end

-- `side` is -1 or 1; the stall stands against it and faces the middle.
function HubStandIns.stall(hub: Instance, side: number, z: number)
	local x = side * 49
	BuildKit.part(hub, "StallCounter", Vector3.new(9, 5, 14), CFrame.new(x, 2.5, z), WOOD)
	for _, dz in { -7, 7 } do
		BuildKit.part(hub, "StallPost", Vector3.new(1.2, 16, 1.2), CFrame.new(x - side * 4, 8, z + dz), WOOD)
	end
	BuildKit.part(hub, "StallAwning", Vector3.new(12, 1.2, 18), CFrame.new(x, 16.6, z), AMBER, { collide = false })
end

function HubStandIns.frame(hub: Instance, side: number, pad: Vector3)
	for _, dx in { -6, 6 } do
		BuildKit.part(hub, "FramePost", Vector3.new(3, 16, 3), CFrame.new(side * 49 + dx, 8, 7), STONE)
	end
	BuildKit.part(hub, "FrameTop", Vector3.new(16, 3, 3), CFrame.new(side * 49, 17, 7), STONE)
	BuildKit.decal(hub, "FramePad", CFrame.new(pad), 9, 9, 0.3, rgb(140, 255, 158), Enum.Material.Neon)
end

function HubStandIns.centrepiece(hub: Instance)
	local ground = CFrame.new(0, 0, CENTRE_Z)
	local base = BuildKit.part(
		hub,
		"CentreRock",
		Vector3.new(6, 36, 36),
		ground * CFrame.new(0, 3, 0) * CFrame.Angles(0, 0, math.pi / 2),
		ROCK,
		{ shape = Enum.PartType.Cylinder }
	)
	base.CastShadow = false
	local statue = AssetLibrary.dino("TRex", rgb(255, 246, 220), AMBER)
	statue.Name = "MonumentDino"
	local extents = statue:GetExtentsSize()
	local scale = math.min(28 / extents.Y, 30 / extents.X, 34 / extents.Z)
	statue:ScaleTo(statue:GetScale() * scale)
	statue:PivotTo(ground * CFrame.new(0, 6, 0))
	for _, item in statue:GetDescendants() do
		if item:IsA("BasePart") then
			item.Anchored = true
			item.CanCollide = false
			item.CanQuery = false
			item.CanTouch = false
		end
	end
	statue.Parent = hub
end

return HubStandIns
