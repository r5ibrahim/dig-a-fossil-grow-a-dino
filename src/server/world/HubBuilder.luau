--!strict
-- Safe hub: plaza, monument, paths, Safe Line, boundary walls and the barriers around the whole map.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AssetLibrary = require(ReplicatedStorage.Shared.assets.AssetLibrary)
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local BuildKit = require(script.Parent.BuildKit)
local PlotBuilder = require(script.Parent.PlotBuilder)

local HubBuilder = {}

local rgb = Color3.fromRGB
local WORLD = GameConfig.World
local HALF_WIDTH = WORLD.width / 2
local STREET_Z = (PlotBuilder.NearRowFrontZ + PlotBuilder.FarRowFrontZ) / 2
local STREET_DEPTH = 26
local PLAZA_DIAMETER = 64
local MONUMENT_Z = PlotBuilder.FarRowFrontZ + 38
local BARRIER_HEIGHT = 160
local BARRIER_LENGTH = 1000 -- a part cannot be longer than 2048 studs

-- The Map_Hub piece also covers the hills behind the walls (z 0 to 336), so its centre is not the hub's centre
local MAP_CENTER_Z = 168
local FOUNTAIN_Z = 257
local MAP_REPLACES: { [string]: boolean } = {
	PlazaRim = true,
	PlazaFloor = true,
	PlazaRing = true,
	PlazaCore = true,
	Flower = true,
}
local MAP_COVERS: { [string]: boolean } = { -- turned invisible, still solid
	LampPost = true,
	MonumentStep = true,
	MonumentBase = true,
	MonumentPillar = true,
	Wall = true,
	WallPost = true,
}

local GRASS = rgb(110, 205, 85)
local PATH = rgb(245, 215, 150)
local STONE = rgb(235, 225, 205)
local STONE_DARK = rgb(190, 170, 145)
local BONE = rgb(255, 246, 220)
local AMBER = rgb(255, 170, 40)
local WHITE = rgb(255, 255, 255)
local SAFE_GREEN = rgb(45, 180, 85)
local DANGER_RED = rgb(225, 45, 55)
local FLOWERS = { rgb(255, 105, 150), rgb(255, 225, 80), rgb(150, 110, 255), WHITE }

local function buildGround(hub: Instance)
	BuildKit.part(
		hub,
		"Grass",
		Vector3.new(WORLD.width, 4, WORLD.hubDepth),
		CFrame.new(0, -2, WORLD.hubDepth / 2),
		GRASS
	)
	BuildKit.decal(hub, "Street", CFrame.new(0, 0, STREET_Z), WORLD.width - 16, STREET_DEPTH, 0.1, PATH)
	local laneDepth = STREET_Z - STREET_DEPTH / 2
	BuildKit.decal(hub, "Lane", CFrame.new(0, 0, laneDepth / 2), 26, laneDepth, 0.1, PATH)
	local northStart = STREET_Z + STREET_DEPTH / 2
	BuildKit.decal(
		hub,
		"MonumentPath",
		CFrame.new(0, 0, (northStart + MONUMENT_Z) / 2),
		20,
		MONUMENT_Z - northStart,
		0.1,
		PATH
	)
	for index = 1, WORLD.plotCount do
		local front = PlotBuilder.slot(index) * CFrame.new(0, 0, -WORLD.plotSize.Z / 2)
		local depth = math.abs(front.Z - STREET_Z) - STREET_DEPTH / 2
		BuildKit.decal(hub, "PlotPath", front * CFrame.new(0, 0, -depth / 2), 12, depth, 0.1, PATH)
	end
end

local function buildPlaza(hub: Instance)
	local center = CFrame.new(0, 0, STREET_Z)
	BuildKit.disc(hub, "PlazaRim", center, PLAZA_DIAMETER, 0.16, STONE_DARK)
	BuildKit.disc(hub, "PlazaFloor", center, PLAZA_DIAMETER - 5, 0.22, STONE)
	BuildKit.disc(hub, "PlazaRing", center, 34, 0.28, AMBER)
	BuildKit.disc(hub, "PlazaCore", center, 29, 0.34, BONE)

	local spawnPad = Instance.new("SpawnLocation")
	spawnPad.Name = "HubSpawn"
	spawnPad.Anchored = true
	spawnPad.Neutral = true
	spawnPad.Duration = 0
	spawnPad.Size = Vector3.new(16, 1, 16)
	spawnPad.CFrame = center -- faces -Z, down the lane towards the zones
	spawnPad.Color = rgb(90, 220, 255)
	spawnPad.Material = Enum.Material.SmoothPlastic
	spawnPad.CastShadow = false
	spawnPad.Parent = hub

	for _, corner in
		{ Vector3.new(-21, 0, -19), Vector3.new(21, 0, -19), Vector3.new(-21, 0, 19), Vector3.new(21, 0, 19) }
	do
		local spot = center * CFrame.new(corner)
		BuildKit.part(hub, "LampPost", Vector3.new(1.2, 9, 1.2), spot * CFrame.new(0, 4.5, 0), rgb(110, 75, 55))
		BuildKit.part(hub, "LampGlow", Vector3.new(2.6, 2.6, 2.6), spot * CFrame.new(0, 10, 0), AMBER, {
			material = Enum.Material.Neon,
			collide = false,
		})
	end
end

local function buildMonument(hub: Instance)
	local ground = CFrame.new(0, 0, MONUMENT_Z)
	BuildKit.part(hub, "MonumentStep", Vector3.new(38, 2, 46), ground * CFrame.new(0, 1, 0), STONE_DARK)
	BuildKit.part(hub, "MonumentBase", Vector3.new(32, 6, 40), ground * CFrame.new(0, 3, 0), STONE)
	local plaque = BuildKit.part(
		hub,
		"MonumentPlaque",
		Vector3.new(26, 3.4, 0.6),
		ground * CFrame.new(0, 4, -20.2),
		rgb(120, 70, 40)
	)
	BuildKit.text(plaque, Enum.NormalId.Front, { { text = "DIG  •  HATCH  •  STEAL", color = AMBER, height = 1 } })

	local statue = AssetLibrary.dino("TRex", BONE, AMBER)
	statue.Name = "MonumentDino"
	local extents = statue:GetExtentsSize()
	local scale = math.min(30 / extents.Y, 34 / extents.X, 44 / extents.Z)
	BuildKit.place(hub, statue, ground * CFrame.new(0, 6, 0), scale)

	for _, x in { -17, 17 } do
		for _, z in { -21, 21 } do
			BuildKit.part(hub, "MonumentPillar", Vector3.new(3, 10, 3), ground * CFrame.new(x, 5, z), STONE)
			BuildKit.part(
				hub,
				"MonumentAmber",
				Vector3.new(3, 3, 3),
				ground * CFrame.new(x, 12, z) * CFrame.Angles(0.6, 0.6, 0),
				AMBER,
				{
					material = Enum.Material.Neon,
					collide = false,
				}
			)
		end
	end
end

-- A gantry over the line. Each side names what lies ahead and what lies behind the reader.
local function buildSafeSign(hub: Instance, x: number, width: number, boardHeight: number, bottom: number)
	local top = bottom + boardHeight
	for _, side in { -1, 1 } do
		local postX = x + side * (width / 2 + 1.5)
		BuildKit.part(hub, "SafePost", Vector3.new(3, top + 1, 3), CFrame.new(postX, (top + 1) / 2, 0), WHITE)
		BuildKit.part(hub, "SafePostBase", Vector3.new(5, 3, 5), CFrame.new(postX, 1.5, 0), rgb(255, 205, 60))
	end
	local size = Vector3.new(width, boardHeight, 1)
	local y = bottom + boardHeight / 2
	local danger = BuildKit.part(hub, "DangerSign", size, CFrame.new(x, y, 0.5), DANGER_RED)
	BuildKit.text(danger, Enum.NormalId.Back, {
		{ text = "DANGER: STEAL ZONE", color = WHITE, height = 0.66 },
		{ text = "You are in the SAFE ZONE", color = rgb(150, 255, 170), height = 0.3 },
	})
	local safe = BuildKit.part(hub, "SafeSign", size, CFrame.new(x, y, -0.5), SAFE_GREEN)
	BuildKit.text(safe, Enum.NormalId.Front, {
		{ text = "SAFE ZONE", color = WHITE, height = 0.66 },
		{ text = "You are in the DANGER: STEAL ZONE", color = rgb(255, 215, 90), height = 0.3 },
	})
end

local function buildSafeLine(hub: Instance)
	local line = CFrame.new(0, 0, WORLD.safeLineZ)
	BuildKit.decal(hub, "SafeLineEdge", line, WORLD.width, 9, 0.18, rgb(120, 225, 255))
	BuildKit.decal(hub, "SafeLine", line, WORLD.width, 5, 0.26, WHITE, Enum.Material.Neon)
	BuildKit.part(hub, "SafeLineGlow", Vector3.new(WORLD.width, 5, 0.3), line * CFrame.new(0, 2.5, 0), WHITE, {
		material = Enum.Material.Neon,
		transparency = 0.88,
		collide = false,
	})
	buildSafeSign(hub, 0, 64, 13, 30) -- high enough to clear the first zone arch behind it
	buildSafeSign(hub, -135, 48, 10, 13)
	buildSafeSign(hub, 135, 48, 10, 13)
end

local function buildWalls(hub: Instance)
	local depth = WORLD.hubDepth
	local wall = rgb(215, 165, 110)
	local post = rgb(170, 115, 75)
	for _, side in { -1, 1 } do
		local x = side * (HALF_WIDTH - 1.5)
		BuildKit.part(hub, "Wall", Vector3.new(3, 6, depth), CFrame.new(x, 3, depth / 2), wall)
		for z = 2, depth, (depth - 4) / 6 do
			BuildKit.part(hub, "WallPost", Vector3.new(4, 9, 4), CFrame.new(x, 4.5, z), post)
		end
	end
	BuildKit.part(hub, "Wall", Vector3.new(WORLD.width, 6, 3), CFrame.new(0, 3, depth - 1.5), wall)
	for column = -4, 4 do
		BuildKit.part(hub, "WallPost", Vector3.new(4, 9, 4), CFrame.new(column * 46, 4.5, depth - 2), post)
	end
end

local function buildBarriers(hub: Instance)
	local folder = Instance.new("Folder")
	folder.Name = "Barriers"
	folder.Parent = hub
	local options: BuildKit.PartOptions = { transparency = 1 }
	local farZ = GameConfig.zoneCenterZ(#GameConfig.Zones) - WORLD.zoneDepth / 2
	local y = BARRIER_HEIGHT / 2 - 5
	for _, side in { -1, 1 } do
		local z = WORLD.hubDepth
		while z > farZ do
			local length = math.min(BARRIER_LENGTH, z - farZ)
			local position = CFrame.new(side * (HALF_WIDTH + 2), y, z - length / 2)
			BuildKit.part(folder, "Barrier", Vector3.new(4, BARRIER_HEIGHT, length), position, WHITE, options)
			z -= length
		end
	end
	for _, z in { WORLD.hubDepth + 2, farZ - 2 } do
		local size = Vector3.new(WORLD.width + 8, BARRIER_HEIGHT, 4)
		BuildKit.part(folder, "Barrier", size, CFrame.new(0, y, z), WHITE, options)
	end
end

local function buildDecor(hub: Instance)
	local random = Random.new(4207)
	local function prop(name: string, x: number, z: number, scale: number)
		local turn = CFrame.Angles(0, random:NextNumber(0, math.pi * 2), 0)
		BuildKit.asset(hub, "Prop_" .. name, CFrame.new(x, 0, z) * turn, scale, true)
	end
	for _, side in { -1, 1 } do
		prop("AmberTree", side * 205, STREET_Z - 24, 1.1)
		prop("AmberTree", side * 205, STREET_Z + 24, 1)
		prop("AmberTree", side * 17, WORLD.hubDepth - 11, 1)
		prop("GiantFern", side * 118, STREET_Z - 24, 0.8)
		prop("GiantFern", side * 118, STREET_Z + 24, 0.8)
		prop("BoneRibs", side * 90, 11, 0.8)
		for _, z in { 24, 52, 80, 104 } do
			prop("MeadowBush", side * 19, z, 0.7)
		end
	end
	for _ = 1, 36 do
		local side = if random:NextNumber() < 0.5 then -1 else 1
		local position = CFrame.new(side * random:NextNumber(24, 208), 0.6, random:NextNumber(7, 18))
		local color = FLOWERS[random:NextInteger(1, #FLOWERS)]
		BuildKit.part(hub, "Flower", Vector3.new(1.4, 1.2, 1.4), position, color, { collide = false })
	end
end

-- Dresses the hub with the Blender scenery, if imported. Anything with collision or text under it stays.
local function applyMapPiece(hub: Instance)
	if not AssetLibrary.hasImported("Map_Hub") then
		return
	end
	for _, child in hub:GetChildren() do
		if MAP_REPLACES[child.Name] then
			child:Destroy()
		elseif MAP_COVERS[child.Name] and child:IsA("BasePart") then
			child.Transparency = 1
			child.CastShadow = false
		end
	end
	BuildKit.asset(hub, "Map_Hub", CFrame.new(0, 0, MAP_CENTER_Z), 1, false)
	-- The scenery itself has no collision, so give its fountain some
	BuildKit.part(
		hub,
		"FountainWall",
		Vector3.new(17, 9, 17),
		CFrame.new(0, 4.5, FOUNTAIN_Z),
		WHITE,
		{ transparency = 1 }
	)
end

function HubBuilder.build(parent: Instance)
	local hub = Instance.new("Folder")
	hub.Name = "Hub"
	buildGround(hub)
	buildPlaza(hub)
	buildMonument(hub)
	buildSafeLine(hub)
	buildWalls(hub)
	buildBarriers(hub)
	buildDecor(hub)
	applyMapPiece(hub)
	hub.Parent = parent
end

return HubBuilder
