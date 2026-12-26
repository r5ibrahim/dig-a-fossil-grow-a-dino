--!strict
-- The 17 meteor stages, one narrow lane each: the Blender scenery from MapData, the floor, the banner
-- text and the parts the game uses. Plain block scenery stands in while models are missing.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Format = require(ReplicatedStorage.Shared.Format)
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local Types = require(ReplicatedStorage.Shared.Types)
local BuildKit = require(script.Parent.BuildKit)
local MapPlacer = require(script.Parent.MapPlacer)
local MeteorLayout = require(script.Parent.MeteorLayout)

local ZoneBuilder = {}

local rgb = Color3.fromRGB
local WORLD = GameConfig.World
local HALF_LANE = WORLD.stageWidth / 2
local HALF_DEPTH = WORLD.zoneDepth / 2
local FRONT = HALF_DEPTH + WORLD.zoneGap -- the gap before a zone belongs to it
local WALL_HEIGHT = 18
local ENTRY_Z = 56
local BANNER_Z = 48
local BANNER_POLE_X = 34
local BANNER_TEXT = Vector3.new(5.5, 24.3, 49.9) -- on the cloth, facing the hub
local WHITE = rgb(255, 255, 255)

local function buildFloor(folder: Instance, def: Types.ZoneDef, center: CFrame, hidden: boolean)
	local width = WORLD.stageWidth + WORLD.wallDepth * 2
	local middle = center * CFrame.new(0, 0, (FRONT - HALF_DEPTH) / 2)
	BuildKit.floor(folder, "Floor", width, FRONT + HALF_DEPTH, middle, def.ground, hidden)
end

local function buildWalls(folder: Instance, def: Types.ZoneDef, center: CFrame, area: MapPlacer.Area)
	local color = BuildKit.shade(def.ground, -0.3)
	local depth = FRONT + HALF_DEPTH
	local x = HALF_LANE + WORLD.wallDepth / 2
	for _, side in { -1, 1 } do
		if not area.has(if side < 0 then "_WallL" else "_WallR") then
			local at = center * CFrame.new(side * x, WALL_HEIGHT / 2, (FRONT - HALF_DEPTH) / 2)
			BuildKit.part(folder, "Wall", Vector3.new(WORLD.wallDepth, WALL_HEIGHT, depth), at, color)
		end
	end
	if def.id == #GameConfig.Zones and not area.has("_EndWall") then
		local size = Vector3.new(WORLD.stageWidth + WORLD.wallDepth * 2, WALL_HEIGHT, WORLD.wallDepth)
		local at = center * CFrame.new(0, WALL_HEIGHT / 2, -HALF_DEPTH - WORLD.wallDepth / 2)
		BuildKit.part(folder, "Wall", size, at, color)
	end
end

local function buildBanner(folder: Instance, def: Types.ZoneDef, center: CFrame, area: MapPlacer.Area)
	local standIn = not area.has("_Banner")
	if standIn then
		for _, side in { -1, 1 } do
			local at = center * CFrame.new(side * BANNER_POLE_X, 16, BANNER_Z)
			BuildKit.part(folder, "BannerPole", Vector3.new(3, 32, 3), at, rgb(150, 95, 55))
		end
	end
	local requirement = if def.strengthReq > 0
		then `{Format.number(def.strengthReq)} strength required`
		else "Open to everyone"
	local at = center * CFrame.new(BANNER_TEXT)
	-- Turned round so that the front of the board looks back towards the hub.
	BuildKit.sign(folder, "BannerText", 42, 7, at * CFrame.Angles(0, math.pi, 0), {
		{ text = `Zone {def.id} - {def.name}`, color = BuildKit.shade(def.accent, 0.5), height = 0.64 },
		{ text = requirement, color = WHITE, height = 0.34 },
	}, if standIn then rgb(45, 35, 60) else nil)
end

local function buildZone(parent: Instance, def: Types.ZoneDef)
	local folder = Instance.new("Folder")
	folder.Name = "Zone_" .. def.id
	local center = CFrame.new(0, 0, GameConfig.zoneCenterZ(def.id))
	local area = MapPlacer.build(folder, MapPlacer.stageName(def.id), center)
	local stage = MapPlacer.stage(def.id)

	buildFloor(folder, def, center, area.has("_Floor"))
	buildWalls(folder, def, center, area)
	buildBanner(folder, def, center, area)

	-- Where meteors stand. Its top is at y = 0.
	local size = Vector3.new(stage.maxX - stage.minX, 1, stage.maxZ - stage.minZ)
	local middle = center * CFrame.new((stage.minX + stage.maxX) / 2, -0.5, (stage.minZ + stage.maxZ) / 2)
	BuildKit.part(folder, "SpawnArea", size, middle, WHITE, { transparency = 1, collide = false })
	local entry = center * CFrame.new(MeteorLayout.trailX(stage, ENTRY_Z), 0, ENTRY_Z)
	BuildKit.anchor(folder, "Entry", Vector3.new(8, 1, 8), entry)
	folder.Parent = parent
end

function ZoneBuilder.build(parent: Instance)
	for _, def in GameConfig.Zones do
		buildZone(parent, def)
	end
end

return ZoneBuilder
