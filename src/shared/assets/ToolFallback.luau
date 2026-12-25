--!strict
-- Part-built hand tools and the bone club. Grip at the origin, shaft along +Y, striking edge towards -Z.
local PartKit = require(script.Parent.PartKit)

type Kit = PartKit.Kit

local v = Vector3.new
local rgb = Color3.fromRGB
local glow = PartKit.glow
local SIDES = PartKit.Sides
local BONE, WHITE = PartKit.Bone, PartKit.White
local WOOD, WOOD_DARK = rgb(186, 122, 66), rgb(130, 80, 44)
local STEEL, STEEL_DARK = rgb(205, 216, 228), rgb(92, 102, 122)

local ToolFallback = {}
ToolFallback.builders = {} :: { [string]: () -> Model }

local function tool(name: string, build: (k: Kit) -> ())
	ToolFallback.builders[name] = function()
		local kit = PartKit.new(name, true)
		kit:limb("Handle")
		build(kit)
		return kit:finish()
	end
end

tool("Tool_WoodenShovel", function(k)
	k:cyl(0.3, 4, v(0, 1, 0), WOOD)
	k:block(v(1, 0.28, 0.32), v(0, -1.05, 0), WOOD_DARK)
	k:block(v(0.45, 0.6, 0.4), v(0, 2.7, 0), WOOD_DARK)
	k:block(v(1.3, 1.2, 0.22), v(0, 3.45, 0), rgb(214, 150, 88))
	k:wedge(v(0.22, 0.65, 0.65), v(0.325, 4.37, 0), rgb(214, 150, 88), v(0, -90, 0))
	k:wedge(v(0.22, 0.65, 0.65), v(-0.325, 4.37, 0), rgb(214, 150, 88), v(0, 90, 0))
end)

local function pick(k: Kit, shaft: Color3, head: Color3, collar: Color3, reach: number)
	k:cyl(0.32, 4, v(0, 1, 0), shaft)
	k:cyl(0.42, 0.8, v(0, 0, 0), collar)
	k:block(v(0.6, 0.75, 0.9), v(0, 2.85, 0), collar)
	k:bar("Ball", 0.62, v(0, 3.05, 0.1), v(0, 2.45, -reach), head)
	k:bar("Ball", 0.62, v(0, 3.05, -0.1), v(0, 2.45, reach), head)
end

tool("Tool_StonePick", function(k)
	pick(k, WOOD, rgb(150, 156, 168), WOOD_DARK, 1.6)
	k:ball(v(0.5, 0.5, 0.5), v(0, 3.25, 0), rgb(118, 124, 138))
end)

tool("Tool_IronPick", function(k)
	pick(k, rgb(196, 62, 58), STEEL, STEEL_DARK, 1.95)
	k:cyl(0.44, 0.25, v(0, -0.95, 0), STEEL_DARK)
	k:ball(v(0.75, 0.35, 0.35), v(0, 2.9, 0), rgb(255, 205, 70))
end)

-- Tapering stack of discs pointing along +Y.
local function drillTip(k: Kit, y: number, width: number, steps: number, colors: { Color3 })
	for i = 1, steps do
		local color = colors[(i - 1) % #colors + 1]
		k:cyl(width * (1 - (i - 1) / steps * 0.85), 0.36, v(0, y + (i - 0.5) * 0.34, 0), color)
	end
end

tool("Tool_BoneDrill", function(k)
	k:cyl(0.42, 1.8, v(0, 0, 0), BONE)
	for _, side in SIDES do
		k:ball(v(0.55, 0.55, 0.55), v(side * 0.24, -1, 0), BONE)
	end
	k:ball(v(1.35, 1.7, 1.35), v(0, 1.5, 0), rgb(226, 92, 70))
	k:cyl(1.4, 0.3, v(0, 2.05, 0), STEEL_DARK)
	k:block(v(0.3, 0.8, 0.5), v(0, 1.4, 0.75), rgb(255, 205, 70))
	drillTip(k, 2.2, 1.2, 5, { BONE, rgb(214, 190, 150) })
end)

tool("Tool_LaserExcavator", function(k)
	local cyan = rgb(70, 240, 255)
	k:cyl(0.42, 1.6, v(0, 0, 0), STEEL_DARK)
	k:block(v(0.95, 1.9, 1.2), v(0, 1.6, 0), WHITE)
	k:block(v(1.05, 0.4, 1.3), v(0, 1.2, 0), rgb(90, 110, 255))
	glow(k:block(v(1.02, 0.9, 0.3), v(0, 1.85, -0.2), cyan))
	k:cyl(0.6, 0.9, v(0, 2.9, 0), STEEL_DARK)
	for i = 1, 2 do
		glow(k:cyl(1.1 - i * 0.18, 0.16, v(0, 2.55 + i * 0.35, 0), cyan))
	end
	glow(k:ball(v(0.62, 0.62, 0.62), v(0, 3.5, 0), cyan))
	for _, side in SIDES do
		k:wedge(v(0.16, 1.1, 0.6), v(side * 0.72, 1.6, 0), rgb(90, 110, 255), v(0, side * -90, 0))
	end
end)

tool("Tool_CosmicJackhammer", function(k)
	local violet, pink = rgb(96, 50, 190), rgb(255, 110, 240)
	k:cyl(0.4, 2.2, v(0, 0, 0), STEEL_DARK, v(0, 0, 90))
	k:cyl(0.7, 0.6, v(0, 0.35, 0), STEEL_DARK)
	k:cyl(1.4, 1.8, v(0, 1.5, 0), violet)
	for i = 0, 2 do
		glow(k:cyl(1.5, 0.14, v(0, 0.85 + i * 0.65, 0), if i == 1 then rgb(120, 235, 255) else pink))
	end
	for _, side in SIDES do
		glow(k:ball(v(0.55, 0.55, 0.55), v(side * 1.1, 0, 0), pink))
		k:block(v(0.3, 1.5, 0.45), v(side * 0.8, 1.5, 0), rgb(255, 215, 90))
	end
	glow(k:block(v(0.6, 0.6, 0.2), v(0, 1.5, -0.72), rgb(255, 240, 150), v(0, 0, 45)))
	drillTip(k, 2.4, 0.95, 5, { STEEL, pink })
end)

tool("BoneClub", function(k)
	k:bar("Cylinder", 0.42, v(0, -0.8, 0), v(0, 2.4, 0), BONE)
	k:cyl(0.52, 0.9, v(0, 0, 0), rgb(190, 80, 60))
	k:ball(v(1, 2.4, 1), v(0, 2.2, 0), BONE)
	for _, side in SIDES do
		k:ball(v(1, 1, 1), v(side * 0.42, 3.35, 0), BONE)
		k:ball(v(0.45, 0.45, 0.45), v(side * 0.2, -0.9, 0), BONE)
	end
end)

return ToolFallback
