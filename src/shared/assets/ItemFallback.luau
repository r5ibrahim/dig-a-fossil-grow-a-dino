--!strict
-- Part-built dig nodes, loot, traps and the meteor boss. Eggs and hand tools have their own modules.
local PartKit = require(script.Parent.PartKit)

type Kit = PartKit.Kit

local v = Vector3.new
local rgb = Color3.fromRGB
local glow, clear = PartKit.glow, PartKit.clear
local SIDES = PartKit.Sides
local BONE, DARK, WHITE = PartKit.Bone, PartKit.Black, PartKit.White

local ROCK, ROCK_LIGHT, ROCK_DARK = rgb(158, 124, 96), rgb(196, 160, 122), rgb(112, 86, 72)
local AMBER, AMBER_LIGHT = rgb(255, 160, 30), rgb(255, 214, 90)
local STEEL, STEEL_DARK = rgb(205, 216, 228), rgb(92, 102, 122)

local ItemFallback = {}
ItemFallback.builders = {} :: { [string]: () -> Model }

local function define(name: string, welded: boolean, build: (k: Kit) -> ())
	ItemFallback.builders[name] = function()
		local kit = PartKit.new(name, welded)
		build(kit)
		return kit:finish()
	end
end

-- Friendly dino skull looking towards -Z, about 2.4 * scale long (ten parts).
function ItemFallback.skull(k: Kit, center: Vector3, scale: number, pitch: number)
	local base = CFrame.new(center) * CFrame.Angles(math.rad(pitch), 0, 0)
	local function add(shape: PartKit.Shape, size: Vector3, offset: Vector3, color: Color3)
		k:shape(shape, size * scale, base * CFrame.new(offset * scale), color)
	end
	add("Ball", v(1.6, 1.4, 1.5), v(0, 0.2, 0.4), BONE)
	add("Block", v(1.05, 0.65, 1.3), v(0, 0.02, -0.65), BONE)
	add("Block", v(0.95, 0.26, 1.4), v(0, -0.58, -0.45), PartKit.darker(BONE, 0.12))
	for _, side in SIDES do
		add("Ball", v(0.4, 0.56, 0.6), v(side * 0.62, 0.36, 0), DARK)
		add("Ball", v(0.14, 0.18, 0.24), v(side * 0.42, 0.24, -1.2), DARK)
		add("Block", v(0.16, 0.26, 0.2), v(side * 0.36, -0.36, -1.12), WHITE)
	end
	add("Wedge", v(0.3, 0.5, 0.7), v(0, 1, 0.25), PartKit.darker(BONE, 0.12))
end

local function bone(k: Kit, from: Vector3, to: Vector3, thickness: number)
	k:bar("Cylinder", thickness, from, to, BONE)
	for _, tip in { from, to } do
		for _, side in SIDES do
			k:ball(v(1, 1, 1) * thickness * 1.5, tip + v(side * thickness * 0.55, 0, 0), BONE)
		end
	end
end

local function rockBase(k: Kit)
	k:block(v(4.2, 1.7, 3.8), v(0, 0.75, 0.1), ROCK, v(0, 14, 0))
	k:block(v(2.6, 1.7, 2.4), v(-0.9, 1.35, 0.7), ROCK_LIGHT, v(8, 38, 6))
	k:block(v(1.6, 1.2, 1.6), v(1.75, 0.55, -1.1), ROCK_DARK, v(0, 32, 10))
	k:block(v(1.2, 0.9, 1.2), v(-1.9, 0.4, -1.1), ROCK_LIGHT, v(0, 55, 0))
end

define("Node_Fossil_A", false, function(k)
	rockBase(k)
	ItemFallback.skull(k, v(0.35, 2.3, -0.7), 1.25, 12)
	for i = 0, 1 do
		k:bar("Ball", 0.42, v(-1.7 + i * 0.7, 1.9, 0.9), v(-2.1 + i * 0.7, 3.7, -0.1), BONE)
	end
end)

define("Node_Fossil_B", false, function(k)
	rockBase(k)
	-- Ammonite: coils stepping towards the player
	local tilt = v(78, 0, 0)
	k:cyl(3, 0.7, v(0.3, 2.3, -0.6), BONE, tilt)
	k:cyl(2.2, 0.75, v(0.4, 2.25, -0.75), rgb(222, 178, 122), tilt)
	k:cyl(1.45, 0.75, v(0.5, 2.2, -0.92), BONE, tilt)
	k:cyl(0.7, 0.75, v(0.55, 2.15, -1.08), rgb(222, 178, 122), tilt)
	bone(k, v(-2, 2.1, -0.4), v(-1.4, 3.6, 0.9), 0.4)
end)

local function amberChunk(k: Kit, size: Vector3, position: Vector3, rot: Vector3, color: Color3)
	clear(k:block(size, position, color, rot), 0.2)
	glow(k:block(size * 0.55, position, AMBER_LIGHT, rot))
end

define("Node_Amber_A", false, function(k)
	k:block(v(4.2, 1.2, 3.8), v(0, 0.5, 0.1), ROCK_DARK, v(0, 14, 0))
	k:block(v(1.7, 1, 1.6), v(-1.7, 0.45, -1), ROCK, v(0, 42, 0))
	amberChunk(k, v(1.7, 3.4, 1.7), v(0.1, 2, 0.1), v(6, 30, -5), AMBER)
	amberChunk(k, v(1.2, 2.3, 1.2), v(1.35, 1.6, -0.4), v(0, 12, -26), AMBER_LIGHT)
	amberChunk(k, v(1.2, 2.1, 1.2), v(-1.25, 1.5, 0.3), v(8, 50, 28), AMBER)
	amberChunk(k, v(0.8, 1.3, 0.8), v(0.4, 1.3, -1.35), v(-24, 20, 0), AMBER_LIGHT)
end)

define("Node_Amber_B", false, function(k)
	k:block(v(4.2, 1.1, 3.8), v(0, 0.45, 0.1), ROCK_DARK, v(0, 20, 0))
	k:block(v(1.4, 0.9, 1.4), v(1.8, 0.4, -1), ROCK, v(0, 42, 0))
	clear(k:ball(v(3.7, 3.7, 3.3), v(0, 2.2, 0), AMBER), 0.35)
	glow(k:ball(v(1.6, 0.9, 0.4), v(-0.6, 3.35, -1.1), AMBER_LIGHT, v(30, 25, 20)))
	-- A trapped bug
	k:ball(v(0.7, 1.1, 0.7), v(0, 2, -0.5), DARK)
	k:ball(v(0.6, 0.5, 0.5), v(0, 2.75, -0.55), DARK)
	for _, side in SIDES do
		k:ball(v(0.9, 0.45, 0.16), v(side * 0.65, 2.3, -0.4), WHITE, v(0, 0, side * 25))
		k:block(v(0.8, 0.12, 0.12), v(side * 0.55, 1.7, -0.5), DARK, v(0, 0, side * -20))
	end
	amberChunk(k, v(1, 1.7, 1), v(-1.7, 1.2, -0.5), v(0, 20, 24), AMBER_LIGHT)
end)

define("Loot_Fossil", true, function(k)
	ItemFallback.skull(k, v(0, 0.85, 0), 1, 0)
end)

define("Loot_Amber", true, function(k)
	k:ball(v(0.45, 0.7, 0.45), v(0, 1.2, 0), DARK)
	clear(k:block(v(1.6, 1.1, 1.6), v(0, 1.2, 0), AMBER, v(0, 45, 0)), 0.25)
	for _, part in k:pyramid(v(1.6, 0.8, 1.6), v(0, 2.15, 0), AMBER_LIGHT, v(0, 45, 0)) do
		clear(part, 0.1)
	end
	for _, part in k:pyramid(v(1.6, 0.65, 1.6), v(0, 0.33, 0), AMBER, v(180, 45, 0)) do
		clear(part, 0.1)
	end
end)

define("BearTrap", false, function(k)
	k:cyl(4.6, 0.25, v(0, 0.13, 0), STEEL_DARK)
	k:cyl(3.7, 0.3, v(0, 0.16, 0), rgb(70, 62, 66))
	k:cyl(1.5, 0.3, v(0, 0.35, 0), rgb(235, 70, 60))
	for i = 1, 12 do
		local spin = CFrame.Angles(0, i * math.pi / 6, 0)
		k:shape("Wedge", v(0.55, 1, 0.45), spin * CFrame.new(0, 0.6, -2) * CFrame.Angles(-0.3, 0, 0), STEEL)
	end
	for _, side in SIDES do
		k:block(v(0.8, 0.45, 1), v(side * 2.5, 0.25, 0), rgb(255, 190, 60))
	end
end)

define("TarTrap", false, function(k)
	local tar, shine = rgb(38, 30, 44), rgb(96, 78, 112)
	k:cyl(6, 0.2, v(0, 0.1, 0), tar)
	for i, size in { 3, 2.4, 2.8, 2.2 } do
		local angle = i * 1.7
		k:cyl(size, 0.18, v(math.cos(angle) * 2.6, 0.09, math.sin(angle) * 2.6), tar)
	end
	for i, size in { 1.3, 0.9, 1.1, 0.7 } do
		local angle = i * 2.1
		k:ball(v(size, size, size), v(math.cos(angle) * 1.6, 0.2, math.sin(angle) * 1.5), tar)
		k:ball(
			v(1, 1, 1) * size * 0.3,
			v(math.cos(angle) * 1.6, 0.2 + size * 0.42, math.sin(angle) * 1.5 - 0.15),
			shine
		)
	end
end)

define("Boss_MeteorFossil", false, function(k)
	local crust, crustDark, hot = rgb(98, 72, 104), rgb(62, 46, 74), rgb(255, 110, 190)
	k:block(v(15, 12, 14), v(0, 6, 1.5), crust, v(0, 18, 0))
	k:block(v(12, 11, 12), v(-2.5, 7.8, 2.5), crustDark, v(16, 48, 12))
	k:block(v(11, 10, 11), v(3.6, 8, 2.5), crust, v(-12, 30, -20))
	k:block(v(7, 5, 7), v(-7, 2.3, -2), crust, v(0, 35, 8))
	k:block(v(6.5, 4.4, 6.5), v(7.3, 2, -2.5), crustDark, v(0, -28, -6))
	ItemFallback.skull(k, v(0, 9.6, -8.6), 5.6, 6)
	for _, side in SIDES do
		glow(k:ball(v(1.3, 1.8, 1.8), v(side * 4.1, 11.9, -9.6), hot)) -- burning eyes
		k:bar("Ball", 2, v(side * 3, 14.6, -5.5), v(side * 6.5, 21, -8.5), BONE)
		for i = 0, 2 do -- ribs hugging the rock
			local z = -3 + i * 4
			k:bar("Ball", 1.3, v(side * 5, 15.5 - i, z), v(side * 11.3, 9.5, z), BONE)
			k:bar("Ball", 1.2, v(side * 11.2, 10.5, z), v(side * 9.5, 2.5, z - 1), BONE)
		end
		glow(k:block(v(0.7, 7, 0.7), v(side * 6.2, 6, -6), hot, v(0, 0, side * 24)))
		glow(k:block(v(0.6, 5, 0.6), v(side * 3.4, 2.8, -6.6), hot, v(0, 0, side * -30)))
	end
	for i = 0, 3 do -- crystals along the spine
		local height = 5.5 - math.abs(i - 1.5)
		for _, part in
			k:pyramid(v(2.4, height, 2.4), v((i % 2 - 0.5) * 3, 15.5 + height / 2 - i * 0.5, -1.5 + i * 3), hot)
		do
			glow(part)
		end
	end
end)

return ItemFallback
