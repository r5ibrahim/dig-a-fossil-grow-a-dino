--!strict
-- Part-built zone scenery. Props stay cheap (about ten parts) because zones scatter many of them.
local ItemFallback = require(script.Parent.ItemFallback)
local PartKit = require(script.Parent.PartKit)

type Kit = PartKit.Kit

local v = Vector3.new
local rgb = Color3.fromRGB
local glow = PartKit.glow
local SIDES = PartKit.Sides
local BONE, WHITE = PartKit.Bone, PartKit.White
local BARK, WOOD = rgb(140, 88, 52), rgb(196, 134, 76)
local LEAF, LEAF_DARK, LIME = rgb(72, 186, 84), rgb(40, 140, 76), rgb(150, 226, 82)
local STONE, STONE_DARK = rgb(128, 122, 138), rgb(84, 80, 98)
local LAVA, GOLD = rgb(255, 100, 24), rgb(255, 206, 76)

local PropFallback = {}
PropFallback.builders = {} :: { [string]: () -> Model }

local function define(name: string, build: (k: Kit) -> ())
	PropFallback.builders[name] = function()
		local kit = PartKit.new(name)
		build(kit)
		return kit:finish()
	end
end

local function glowAll(parts: { BasePart })
	for _, part in parts do
		glow(part)
	end
end

-- Crystal column with a pointed top (five parts).
local function crystal(k: Kit, width: number, height: number, base: Vector3, rot: Vector3, color: Color3, neon: boolean)
	local turn = CFrame.Angles(math.rad(rot.X), math.rad(rot.Y), math.rad(rot.Z))
	local tip = width * 1.2
	local column = k:block(v(width, height, width), base + turn * v(0, height / 2, 0), color, rot)
	local top =
		k:pyramid(v(width, tip, width), base + turn * v(0, height + tip / 2, 0), PartKit.lighter(color, 0.3), rot)
	if neon then
		glow(column)
		glowAll(top)
	end
end

define("Prop_AmberTree", function(k)
	k:bar("Cylinder", 1.4, v(0, 0, 0), v(0.4, 6.5, 0), BARK)
	k:bar("Cylinder", 0.7, v(0.2, 4, 0), v(-2.4, 6.8, -0.4), BARK)
	k:ball(v(7, 5, 7), v(0.6, 8.8, 0), rgb(255, 158, 42))
	k:ball(v(4.6, 3.6, 4.6), v(-2.8, 7.6, -0.4), rgb(255, 188, 66))
	k:ball(v(4.4, 3.4, 4.4), v(1.4, 11, 0.4), rgb(255, 212, 96))
	for i = 1, 3 do -- dripping sap
		glow(k:ball(v(0.6, 1, 0.6), v(math.cos(i * 2) * 2.6, 6.2, math.sin(i * 2) * 2.6), GOLD))
	end
end)

define("Prop_MeadowBush", function(k)
	k:ball(v(3.6, 2.8, 3.2), v(0, 1.2, 0), LEAF)
	k:ball(v(2.6, 2.1, 2.4), v(1.5, 0.9, 0.3), LIME)
	k:ball(v(2.4, 1.9, 2.4), v(-1.5, 0.8, 0.2), LEAF_DARK)
	for i = 1, 5 do
		local angle = i * 1.26
		k:ball(
			v(0.55, 0.55, 0.55),
			v(math.cos(angle) * 1.3, 2.05, math.sin(angle) * 1.1),
			if i % 2 == 0 then WHITE else GOLD
		)
	end
end)

define("Prop_TarBubble", function(k)
	local tar, shine = rgb(42, 34, 48), rgb(112, 92, 128)
	k:cyl(7, 0.3, v(0, 0.15, 0), tar)
	k:cyl(4, 0.28, v(2.6, 0.14, 1.6), tar)
	for _, bubble in { v(0, 2.6, 0), v(2.2, 1.6, 1.2), v(-1.8, 1.4, -1.3) } do
		local size = bubble.Y
		k:ball(v(size, size, size), v(bubble.X, size * 0.28, bubble.Z), tar)
		k:ball(v(1, 1, 1) * size * 0.24, v(bubble.X - size * 0.2, size * 0.66, bubble.Z - size * 0.22), shine)
	end
end)

define("Prop_BoneRibs", function(k)
	k:bar("Ball", 1, v(0, 0.4, -4.5), v(0, 0.4, 4.5), BONE)
	for i = -1, 1 do
		local tall = 5 - math.abs(i)
		for _, side in SIDES do
			k:bar("Ball", 0.75, v(side * 0.4, 0.2, i * 2.6), v(side * 2.6, tall * 0.65, i * 2.6), BONE)
			k:bar("Ball", 0.6, v(side * 2.5, tall * 0.5, i * 2.6), v(side * 1.1, tall + 0.4, i * 2.6), BONE)
		end
	end
end)

define("Prop_GiantFern", function(k)
	k:ball(v(2, 1.8, 2), v(0, 0.6, 0), LEAF_DARK)
	for i = 1, 7 do
		local turn = CFrame.Angles(0, i * math.pi * 2 / 7, 0)
		local color = if i % 2 == 0 then LEAF else LIME
		k:shape("Ball", v(1.9, 0.4, 6.4), turn * CFrame.new(0, 2.7, -2.4) * CFrame.Angles(0.75, 0, 0), color)
		k:shape("Ball", v(1.4, 0.36, 4), turn * CFrame.new(0, 4.4, -5.9) * CFrame.Angles(-0.25, 0, 0), color)
	end
end)

define("Prop_JungleTree", function(k)
	k:cyl(1.8, 10, v(0, 5, 0), BARK)
	for i = 1, 3 do
		local turn = CFrame.Angles(0, i * math.pi * 2 / 3, 0)
		k:shape("Wedge", v(0.7, 2.2, 2), turn * CFrame.new(0, 1.1, -1.4), BARK)
	end
	k:ball(v(9, 3.6, 9), v(0, 10, 0), LEAF_DARK)
	k:ball(v(7, 3.2, 7), v(0.4, 12, 0.2), LEAF)
	k:ball(v(4.4, 2.6, 4.4), v(0, 13.8, 0), LIME)
	k:cyl(0.25, 4, v(3, 7.6, -1.6), LEAF)
end)

define("Prop_MiniVolcano", function(k)
	for i = 0, 3 do
		k:cyl(9 - i * 1.8, 1.7, v(0, 0.85 + i * 1.6, 0), if i % 2 == 0 then rgb(98, 66, 66) else rgb(122, 80, 74))
	end
	glow(k:cyl(2.6, 0.3, v(0, 6.65, 0), LAVA))
	glow(k:ball(v(1.1, 1.1, 1.1), v(0.3, 7.3, 0), GOLD))
	for i = 1, 3 do
		local turn = CFrame.Angles(0, i * 2.1, 0)
		glow(k:shape("Block", v(0.7, 6.4, 0.4), turn * CFrame.new(0, 3.7, -3.1) * CFrame.Angles(0.52, 0, 0), LAVA))
	end
end)

define("Prop_LavaRock", function(k)
	local rock = rgb(82, 56, 60)
	k:block(v(3.8, 3, 3.4), v(0, 1.2, 0), rock, v(8, 20, 10))
	k:block(v(2.4, 2, 2.4), v(1.9, 0.7, -0.8), rgb(106, 70, 70), v(0, 48, -12))
	glow(k:block(v(3.5, 0.35, 3.75), v(0, 1.5, 0), LAVA, v(8, 20, 24)))
	glow(k:block(v(0.35, 2.1, 2.5), v(1.9, 0.75, -0.8), GOLD, v(0, 48, -12)))
end)

define("Prop_IceSpike", function(k)
	local ice = rgb(142, 214, 255)
	crystal(k, 2, 5, v(0, -0.3, 0), v(0, 20, 5), ice, false)
	crystal(k, 1.4, 2.8, v(1.4, -0.3, -0.5), v(0, 45, -22), rgb(190, 234, 255), false)
	k:ball(v(5, 1.1, 4.6), v(0.2, 0.2, 0), WHITE)
end)

define("Prop_FrozenMammothTusk", function(k)
	PartKit.clear(k:block(v(5, 3, 3.6), v(0, 1.3, 0.6), rgb(150, 218, 255), v(4, 12, 5)), 0.25)
	for _, side in SIDES do
		k:bar("Ball", 1.2, v(side * 1.1, 1, 0.4), v(side * 2.7, 2.6, -2.8), BONE)
		k:bar("Ball", 0.95, v(side * 2.6, 2.1, -2.2), v(side * 1.9, 5.4, -4), BONE)
	end
	k:ball(v(6.4, 1, 5), v(0, 0.2, 0.4), WHITE)
end)

define("Prop_MeteorShard", function(k)
	local rock = rgb(104, 78, 110)
	k:cyl(7, 0.35, v(0, 0.17, 0), rgb(78, 56, 84))
	k:block(v(2.6, 5.4, 2.4), v(0, 2.3, 0), rock, v(16, 25, 22))
	k:block(v(1.7, 2.2, 1.7), v(-1.8, 0.8, -1), rgb(132, 100, 136), v(0, 40, -14))
	glow(k:block(v(2.75, 0.4, 2.55), v(-0.3, 3, 0.2), rgb(255, 120, 200), v(16, 25, 40)))
	glow(k:block(v(0.4, 3.6, 2.5), v(0, 2.3, 0), rgb(255, 120, 200), v(16, 25, 22)))
end)

define("Prop_CrystalCluster", function(k)
	crystal(k, 1.6, 4.4, v(0, -0.3, 0), v(0, 25, 4), rgb(90, 245, 226), true)
	crystal(k, 1.2, 2.8, v(-0.9, -0.3, -0.2), v(6, 10, 30), rgb(178, 110, 255), true)
	k:block(v(4, 1, 3.4), v(0, 0.3, 0), rgb(94, 78, 148), v(0, 18, 0))
	k:block(v(1.4, 2.8, 1.4), v(1.4, 1.2, 0.3), rgb(255, 130, 232), v(-6, 35, -28))
end)

define("Prop_Mushroom", function(k)
	local cap = rgb(255, 84, 112)
	k:cyl(1.7, 4.6, v(0, 2.3, 0), rgb(255, 238, 214))
	k:ball(v(6.4, 3.6, 6.4), v(0, 5, 0), cap)
	k:cyl(5.6, 0.4, v(0, 4.3, 0), rgb(255, 214, 200))
	for i = 1, 5 do
		local angle = i * 1.26
		k:ball(v(1.2, 0.8, 1.2), v(math.cos(angle) * 1.9, 6.25, math.sin(angle) * 1.9), WHITE)
	end
	k:cyl(0.7, 1.7, v(2.2, 0.85, -1), rgb(255, 238, 214))
	k:ball(v(2.3, 1.4, 2.3), v(2.2, 1.9, -1), cap)
end)

define("Prop_ObsidianSpire", function(k)
	local glass = rgb(48, 40, 66)
	crystal(k, 2.4, 7.5, v(0, -0.3, 0), v(0, 30, 3), glass, false)
	crystal(k, 1.5, 3.6, v(-1.2, -0.3, -0.6), v(4, 10, 20), rgb(70, 56, 96), false)
	glow(k:block(v(2.5, 0.3, 2.5), v(-0.15, 3.4, 0), rgb(182, 84, 255), v(0, 30, 3)))
	glow(k:block(v(2.5, 0.3, 2.5), v(-0.3, 5.4, 0), rgb(182, 84, 255), v(0, 30, 3)))
end)

define("Prop_DinoSkull", function(k)
	k:ball(v(8, 1, 8), v(0, 0.1, 0), rgb(244, 214, 146))
	ItemFallback.skull(k, v(0, 2.7, 0), 3.4, 8)
end)

define("Prop_CoralFossil", function(k)
	local coral, pale = rgb(255, 128, 106), rgb(255, 186, 150)
	k:ball(v(4, 1.4, 3.6), v(0, 0.4, 0), rgb(232, 210, 170))
	for i, tip in { v(-2, 4.6, 0.3), v(0.3, 5.8, 0), v(2.2, 4.2, -0.4) } do
		local color = if i == 2 then pale else coral
		k:bar("Cylinder", 0.9, v(tip.X * 0.3, 0.4, tip.Z), tip, color)
		k:ball(v(1.5, 1.5, 1.5), tip, color)
		k:bar("Cylinder", 0.55, tip * 0.6, tip * 0.75 + v(1, 0.5, -0.8), color)
	end
end)

define("Prop_PalmTree", function(k)
	k:bar("Cylinder", 1.2, v(0, 0, 0), v(0.6, 4.2, 0), WOOD)
	k:bar("Cylinder", 1, v(0.6, 4, 0), v(1.8, 8.6, 0), WOOD)
	for i = 1, 7 do
		local turn = CFrame.new(1.8, 8.8, 0) * CFrame.Angles(0, i * math.pi * 2 / 7, 0)
		local color = if i % 2 == 0 then LEAF else LEAF_DARK
		k:shape("Ball", v(1.5, 0.35, 5), turn * CFrame.new(0, -0.2, -2.3) * CFrame.Angles(-0.32, 0, 0), color)
	end
	for i = 1, 2 do
		k:ball(v(1, 1, 1), v(1.6 + i * 0.4, 8.2, i * 1.1 - 1.7), BARK)
	end
end)

define("Prop_FloatingRock", function(k)
	k:cyl(6, 1, v(0, 6, 0), LEAF)
	k:cyl(5.6, 1.4, v(0, 5, 0), STONE)
	k:cyl(3.8, 1.5, v(0.2, 3.8, 0), STONE_DARK)
	k:cyl(1.9, 1.5, v(0.1, 2.6, 0.1), STONE)
	k:block(v(1.6, 1.8, 1.4), v(1, 7, 0.4), STONE, v(0, 30, 8))
	glow(k:ball(v(0.8, 0.8, 0.8), v(0.1, 1.3, 0.1), rgb(140, 226, 255)))
end)

define("Prop_StarObelisk", function(k)
	local navy = rgb(78, 84, 168)
	k:block(v(4, 0.8, 4), v(0, 0.4, 0), GOLD)
	k:block(v(2.4, 7, 2.4), v(0, 4.2, 0), navy)
	k:pyramid(v(2.8, 1.8, 2.8), v(0, 8.6, 0), GOLD)
	for i = 0, 2 do
		glow(k:block(v(0.7, 0.7, 2.6), v(0, 2.4 + i * 1.8, 0), rgb(170, 234, 255), v(0, 0, 45)))
	end
	for i = 0, 1 do -- eight-pointed star
		glow(k:block(v(1.3, 1.3, 0.4), v(0, 10.4, 0), rgb(255, 240, 150), v(0, 0, i * 45)))
	end
end)

define("Prop_NebulaPlanet", function(k)
	local ring = rgb(255, 214, 110)
	k:cyl(3, 0.5, v(0, 0.25, 0), rgb(92, 52, 150))
	glow(k:cyl(0.4, 2.6, v(0, 1.6, 0), rgb(140, 226, 255)))
	k:ball(v(4.4, 4.4, 4.4), v(0, 5.2, 0), rgb(214, 92, 232))
	k:ball(v(4.5, 0.7, 4.5), v(0, 5.7, 0), rgb(255, 156, 240), v(14, 0, 10))
	local tilt = CFrame.new(0, 5.2, 0) * CFrame.Angles(math.rad(14), 0, math.rad(18))
	for i = 1, 8 do
		local turn = CFrame.Angles(0, i * math.pi / 4, 0)
		k:shape("Block", v(2.75, 0.2, 0.8), tilt * turn * CFrame.new(0, 0, -3.1), ring)
	end
	glow(k:ball(v(0.9, 0.9, 0.9), v(2.6, 7.6, -1), WHITE))
end)

return PropFallback
