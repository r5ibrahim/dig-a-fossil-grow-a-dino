--!strict
-- The 17 dig zones: contiguous floors, entrance arches, cliffs, terrain accents and scattered props.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local Types = require(ReplicatedStorage.Shared.Types)
local AssetLibrary = require(ReplicatedStorage.Shared.assets.AssetLibrary)
local BuildKit = require(script.Parent.BuildKit)
local ZoneAccents = require(script.Parent.ZoneAccents)

local ZoneBuilder = {}

local rgb = Color3.fromRGB
local WORLD = GameConfig.World
local HALF_WIDTH, HALF_DEPTH = WORLD.width / 2, WORLD.zoneDepth / 2
local ENTRY_Z = 47
local ARCH_Z = HALF_DEPTH - 3
local CLIFF_INSET = 5 -- the Blender cliffs start a little closer in than the part-built ones
local LANDMARK_X, LANDMARK_Z = 172, -4 -- where every Map_Zone piece has its two landmarks
local WHITE = rgb(255, 255, 255)

local SUFFIXES = { "", "K", "M", "B", "T" }
local function abbreviate(value: number): string
	local step = 1
	while value >= 1000 and step < #SUFFIXES do
		value /= 1000
		step += 1
	end
	return (string.format("%.1f", value):gsub("%.0$", "")) .. SUFFIXES[step]
end

local function buildFloor(ctx: ZoneAccents.Context)
	local ground = ctx.def.ground
	local folder, center, random = ctx.folder, ctx.center, ctx.random
	BuildKit.part(folder, "Floor", Vector3.new(WORLD.width, 4, WORLD.zoneDepth), center * CFrame.new(0, -2, 0), ground)
	local bridge = center * CFrame.new(0, -2, HALF_DEPTH + WORLD.zoneGap / 2)
	BuildKit.part(
		folder,
		"Bridge",
		Vector3.new(WORLD.width, 4, WORLD.zoneGap),
		bridge,
		BuildKit.shade(ctx.def.accent, -0.15)
	)
	BuildKit.decal(folder, "Lane", center, 28, WORLD.zoneDepth, 0.04, BuildKit.shade(ground, 0.22))
	for index = 1, 7 do
		local diameter = random:NextNumber(24, 46)
		local tint = BuildKit.shade(ground, if index % 2 == 0 then 0.12 else -0.12)
		BuildKit.disc(
			folder,
			"Patch",
			ZoneAccents.flatSpot(ctx, diameter / 2),
			diameter,
			ZoneAccents.nextLayer(ctx),
			tint
		)
	end
end

local function buildCliffs(ctx: ZoneAccents.Context)
	local random = ctx.random
	local count = 6
	local length = WORLD.zoneDepth / count
	local function cliff(position: CFrame, size: Vector3)
		local color = BuildKit.shade(ctx.def.ground, random:NextNumber(-0.4, -0.15))
		BuildKit.part(ctx.folder, "Cliff", size, ctx.center * position * CFrame.new(0, size.Y / 2 - 1, 0), color)
	end
	for _, side in { -1, 1 } do
		for index = 1, count do
			local z = -HALF_DEPTH + (index - 0.5) * length
			local size = Vector3.new(random:NextNumber(7, 13), random:NextNumber(9, 24), length)
			cliff(CFrame.new(side * (HALF_WIDTH - size.X / 2 + 3), 0, z), size)
		end
	end
	if ctx.def.id == #GameConfig.Zones then
		for column = -5, 5 do
			local size = Vector3.new(WORLD.width / 11, random:NextNumber(16, 34), random:NextNumber(4, 6))
			cliff(CFrame.new(column * size.X, 0, -HALF_DEPTH + size.Z / 2 - 1), size)
		end
	end
end

local function buildArch(ctx: ZoneAccents.Context)
	local def, folder = ctx.def, ctx.folder
	local arch = ctx.center * CFrame.new(0, 0, ARCH_Z)
	local stone = BuildKit.shade(def.ground, -0.3)
	for _, side in { -1, 1 } do
		local x = side * 23
		BuildKit.part(folder, "ArchBase", Vector3.new(8, 4, 6), arch * CFrame.new(x, 2, 0), BuildKit.shade(stone, -0.2))
		BuildKit.part(folder, "ArchPillar", Vector3.new(5, 18, 4), arch * CFrame.new(x, 9, 0), stone)
		BuildKit.part(
			folder,
			"ArchGem",
			Vector3.new(3.5, 6, 3.5),
			arch * CFrame.new(x, 25, 0) * CFrame.Angles(0, math.pi / 4, 0),
			def.accent,
			{
				material = Enum.Material.Neon,
				collide = false,
			}
		)
	end
	BuildKit.part(folder, "ArchBeam", Vector3.new(54, 4, 5), arch * CFrame.new(0, 20, 0), stone)
	local requirement = if def.strengthReq > 0
		then abbreviate(def.strengthReq) .. " STRENGTH REQUIRED"
		else "OPEN TO EVERYONE"
	local board =
		BuildKit.part(folder, "ArchSign", Vector3.new(40, 9, 1.5), arch * CFrame.new(0, 22, 2.4), rgb(45, 35, 60))
	local back =
		BuildKit.part(folder, "ArchSign", Vector3.new(40, 9, 1.5), arch * CFrame.new(0, 22, -2.4), rgb(45, 35, 60))
	local lines = {
		{ text = def.id .. ". " .. def.name, color = BuildKit.shade(def.accent, 0.35), height = 0.6 },
		{ text = requirement, color = WHITE, height = 0.36 },
	}
	BuildKit.text(board, Enum.NormalId.Back, lines)
	BuildKit.text(back, Enum.NormalId.Front, lines)
end

local function scatterProps(ctx: ZoneAccents.Context)
	local random = ctx.random
	local props = ctx.def.props
	local target = random:NextInteger(12, 16)
	for index = 1, target do
		local scale = random:NextNumber(0.8, 1.5)
		local site = ZoneAccents.findSite(ctx, 5 * scale, false)
		if site then
			local spot = ctx.center
				* CFrame.new(site.x, 0, site.z)
				* CFrame.Angles(0, random:NextNumber(0, math.pi * 2), 0)
			BuildKit.asset(ctx.folder, "Prop_" .. props[(index - 1) % #props + 1], spot, scale, true)
		end
	end
end

-- Swaps the part-built scenery for the Blender map piece, if imported. Cliffs stay as invisible walls.
local function applyMapPiece(ctx: ZoneAccents.Context)
	local name = "Map_Zone_" .. ctx.def.id
	if not AssetLibrary.hasImported(name) then
		return
	end
	for _, child in ctx.folder:GetChildren() do
		if child.Name == "Cliff" and child:IsA("BasePart") then
			child.Transparency = 1
			local inward = if child.Position.X < 0 then CLIFF_INSET else -CLIFF_INSET
			child.CFrame += Vector3.new(inward, 0, 0) -- out to the foot of the visible cliff
		elseif child.Name ~= "Floor" and child.Name ~= "Bridge" then
			child:Destroy()
		end
	end
	BuildKit.asset(ctx.folder, name, ctx.center, 1, false)

	-- The scenery has no collision of its own. Block the two landmarks and keep props off them.
	table.clear(ctx.sites)
	for _, side in { -1, 1 } do
		table.insert(ctx.sites, { x = side * LANDMARK_X, z = LANDMARK_Z, radius = 30 })
		local wall = CFrame.new(side * LANDMARK_X, 15, LANDMARK_Z)
		BuildKit.part(
			ctx.folder,
			"LandmarkWall",
			Vector3.new(26, 30, 26),
			ctx.center * wall,
			WHITE,
			{ transparency = 1 }
		)
	end
end

local function buildZone(parent: Instance, def: Types.ZoneDef)
	local folder = Instance.new("Folder")
	folder.Name = "Zone_" .. def.id
	local ctx: ZoneAccents.Context = {
		folder = folder,
		def = def,
		center = CFrame.new(0, 0, GameConfig.zoneCenterZ(def.id)),
		random = Random.new(9000 + def.id),
		sites = {},
		layer = 0.05,
	}
	buildFloor(ctx)
	buildCliffs(ctx)
	ZoneAccents.build(ctx)
	applyMapPiece(ctx)
	buildArch(ctx)
	scatterProps(ctx)

	local spawnSize = Vector3.new(ZoneAccents.SpawnHalfWidth * 2, 1, ZoneAccents.SpawnFront - ZoneAccents.SpawnBack)
	local spawnCenter = ctx.center * CFrame.new(0, -0.5, (ZoneAccents.SpawnFront + ZoneAccents.SpawnBack) / 2)
	BuildKit.part(folder, "SpawnArea", spawnSize, spawnCenter, WHITE, { transparency = 1, collide = false })
	BuildKit.anchor(folder, "Entry", Vector3.new(8, 1, 8), ctx.center * CFrame.new(0, 0, ENTRY_Z))
	folder.Parent = parent
end

function ZoneBuilder.build(parent: Instance)
	for _, def in GameConfig.Zones do
		buildZone(parent, def)
	end
end

return ZoneBuilder
