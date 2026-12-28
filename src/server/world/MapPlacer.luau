--!strict
-- Builds an area from MapData: the imported models where Blender put them, and invisible collision
-- for them. Missing models are skipped, so the caller can draw simple stand-ins.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AssetLibrary = require(ReplicatedStorage.Shared.assets.AssetLibrary)
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local MapData = require(script.Parent.MapData)
local MeteorLayout = require(script.Parent.MeteorLayout)

export type Area = {
	-- True if an imported model whose name contains `word` was placed.
	has: (word: string) -> boolean,
}

local MapPlacer = {}

local SHADOW_SIZE = 6 -- smaller pieces cast no shadow
local FLAT = { "Floor", "Ground" } -- ground pieces never cast shadows
local OVERHEAD = 6 -- solids that start above this do not block the way

local stages: { [number]: MeteorLayout.Stage } = {}

local function isFlat(name: string): boolean
	for _, word in FLAT do
		if string.find(name, word, 1, true) then
			return true
		end
	end
	return false
end

-- An invisible anchored box that players and rays collide with.
function MapPlacer.solid(parent: Instance, size: Vector3, cframe: CFrame): Part
	local part = Instance.new("Part")
	part.Name = "Solid"
	part.Anchored = true
	part.Size = size
	part.CFrame = cframe
	part.Transparency = 1
	part.CanTouch = false
	part.CastShadow = false
	part.Parent = parent
	return part
end

-- Collision that comes with every copy of an asset.
function MapPlacer.solidsOf(asset: string): { MapData.Solid }
	local solids: { MapData.Solid }? = MapData.Solids[asset]
	return solids or {}
end

local function localCFrame(pos: Vector3, rot: number): CFrame
	return CFrame.new(pos) * CFrame.Angles(0, math.rad(rot), 0)
end

local function placeModel(parent: Instance, place: MapData.Place, origin: CFrame)
	local model = AssetLibrary.get(place.asset)
	if place.scale ~= 1 then
		model:ScaleTo(model:GetScale() * place.scale)
	end
	local ground = origin * localCFrame(place.pos, place.rot)
	model:PivotTo(ground)
	local flat = isFlat(place.asset)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			item.Anchored = true
			item.CanCollide = false
			item.CanTouch = false
			item.CanQuery = false
			local size = item.Size
			item.CastShadow = not flat
				and item.Material ~= Enum.Material.Neon
				and math.max(size.X, size.Y, size.Z) >= SHADOW_SIZE
		end
	end
	for _, solid in MapPlacer.solidsOf(place.asset) do
		local offset = localCFrame(solid.pos * place.scale, solid.rot)
		MapPlacer.solid(model, solid.size * place.scale, ground * offset)
	end
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model.Parent = parent
end

-- `origin` is where the area's own space sits in the world: see MapData.
function MapPlacer.build(parent: Instance, areaName: string, origin: CFrame): Area
	local placed: { string } = {}
	local area = MapData.Areas[areaName]
	if area then
		for _, place in area.places do
			if AssetLibrary.hasImported(place.asset) then
				placeModel(parent, place, origin)
				table.insert(placed, place.asset)
			end
		end
		-- The area's own solids belong to its models, so they only exist along with them.
		if #placed > 0 then
			local folder = Instance.new("Folder")
			folder.Name = "Solids"
			for _, solid in area.solids do
				MapPlacer.solid(folder, solid.size, origin * localCFrame(solid.pos, solid.rot))
			end
			folder.Parent = parent
		end
	end
	return {
		has = function(word: string): boolean
			for _, name in placed do
				if string.find(name, word, 1, true) then
					return true
				end
			end
			return false
		end,
	}
end

-- The solids of an area as seen from above, in area space, for keeping meteors and loot clear of them.
function MapPlacer.boxes(areaName: string): { MeteorLayout.Box }
	local boxes: { MeteorLayout.Box } = {}
	local area = MapData.Areas[areaName]
	if not area then
		return boxes
	end
	local function add(pos: Vector3, size: Vector3, rot: number)
		if pos.Y - size.Y / 2 < OVERHEAD then
			table.insert(boxes, { x = pos.X, z = pos.Z, hx = size.X / 2, hz = size.Z / 2, rot = math.rad(rot) })
		end
	end
	for _, solid in area.solids do
		add(solid.pos, solid.size, solid.rot)
	end
	for _, place in area.places do
		for _, solid in MapPlacer.solidsOf(place.asset) do
			local frame = localCFrame(place.pos, place.rot)
			add(frame:PointToWorldSpace(solid.pos * place.scale), solid.size * place.scale, place.rot + solid.rot)
		end
	end
	return boxes
end

function MapPlacer.stageName(zoneId: number): string
	return string.format("Stage%02d", zoneId)
end

-- The ground plan of a zone, in zone space, for placing meteors and whatever lies between them.
function MapPlacer.stage(zoneId: number): MeteorLayout.Stage
	local cached = stages[zoneId]
	if cached then
		return cached
	end
	local world, meteors = GameConfig.World, GameConfig.Meteors
	local trail: { MeteorLayout.Point } = {}
	local area = MapData.Areas[MapPlacer.stageName(zoneId)]
	if area then
		for _, point in area.trail do
			table.insert(trail, { x = point.X, z = point.Z })
		end
	end
	local stage = MeteorLayout.stage({
		width = world.stageWidth,
		depth = world.zoneDepth,
		zoneGap = world.zoneGap,
		gap = meteors.gap,
		trailWidth = meteors.trailWidth,
		trail = trail,
		closedEnd = zoneId == #GameConfig.Zones,
	})
	stages[zoneId] = stage
	return stage
end

return MapPlacer
