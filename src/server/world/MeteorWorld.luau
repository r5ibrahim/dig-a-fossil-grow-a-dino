--!strict
-- The live side of meteor placement: what gets rolled for a new meteor and what is in its way.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local MapPlacer = require(script.Parent.MapPlacer)
local MeteorLayout = require(script.Parent.MeteorLayout)
local MeteorSpots = require(script.Parent.MeteorSpots)

local MeteorWorld = {}

local PLAYER_CLEARANCE = 3 -- a meteor never appears closer than this to a player
local ITEM_CLEARANCE = 2 -- or to loot and traps lying on the ground
local PROP_CLEARANCE = 4.5 -- room to walk past the side props

local props: { [number]: { MeteorLayout.Obstacle } } = {}

function MeteorWorld.rules(): MeteorSpots.Rules
	local sizes = {}
	for index, def in GameConfig.Sizes do
		sizes[index] = def.meteorScale
	end
	return { sizes = sizes, maxRadius = GameConfig.Meteors.maxRadius }
end

function MeteorWorld.rollMutation(random: Random): string
	local weights = {}
	for index, def in GameConfig.Mutations do
		weights[index] = def.weight
	end
	return GameConfig.Mutations[GameConfig.rollIndex(weights, random)].id
end

-- An index into GameConfig.Sizes.
function MeteorWorld.rollSize(random: Random): number
	local weights = {}
	for index, def in GameConfig.Sizes do
		weights[index] = def.weight
	end
	return GameConfig.rollIndex(weights, random)
end

local function propsOf(zoneId: number): { MeteorLayout.Obstacle }
	local obstacles = props[zoneId]
	if not obstacles then
		obstacles = MeteorLayout.around(MapPlacer.boxes(MapPlacer.stageName(zoneId)), PROP_CLEARANCE)
		props[zoneId] = obstacles
	end
	return obstacles :: { MeteorLayout.Obstacle }
end

-- Everything a new meteor has to stay away from right now: side props, players, loot, traps, and
-- `reserved` ground (the boss).
function MeteorWorld.obstacles(zoneId: number, reserved: MeteorLayout.Obstacle?): { MeteorLayout.Obstacle }
	local centre = GameConfig.zoneCenterZ(zoneId)
	local obstacles = table.clone(propsOf(zoneId))
	local function avoid(position: Vector3, clearance: number)
		table.insert(obstacles, { x = position.X, z = position.Z - centre, r = 0, clearance = clearance })
	end
	for _, player in Players:GetPlayers() do
		local character = player.Character
		if character then
			avoid(character:GetPivot().Position, PLAYER_CLEARANCE)
		end
	end
	local world = Workspace:WaitForChild("World")
	for _, name in { "Drops", "Traps" } do
		local folder = world:FindFirstChild(name)
		for _, item in if folder then folder:GetChildren() else {} do
			if item:IsA("PVInstance") then
				avoid(item:GetPivot().Position, ITEM_CLEARANCE)
			end
		end
	end
	if reserved then
		table.insert(obstacles, reserved)
	end
	return obstacles
end

return MeteorWorld
