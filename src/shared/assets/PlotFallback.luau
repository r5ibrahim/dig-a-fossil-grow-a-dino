--!strict
-- Part-built pieces for player plots: incubator, pen fence and gate, training boulder.
local PartKit = require(script.Parent.PartKit)

type Kit = PartKit.Kit

local v = Vector3.new
local rgb = Color3.fromRGB
local glow = PartKit.glow
local BONE, WHITE = PartKit.Bone, PartKit.White
local BARK, WOOD = rgb(140, 88, 52), rgb(196, 134, 76)
local STONE, STONE_DARK, GOLD = rgb(128, 122, 138), rgb(84, 80, 98), rgb(255, 206, 76)

local PlotFallback = {}
PlotFallback.builders = {} :: { [string]: () -> Model }

local function define(name: string, build: (k: Kit) -> ())
	PlotFallback.builders[name] = function()
		local kit = PartKit.new(name)
		build(kit)
		return kit:finish()
	end
end

define("IncubatorPedestal", function(k)
	k:cyl(9, 0.5, v(0, 0.25, 0), rgb(92, 82, 130))
	glow(k:cyl(7.9, 0.5, v(0, 0.32, 0), rgb(255, 176, 60)))
	k:cyl(7.4, 0.8, v(0, 0.4, 0), rgb(240, 232, 214))
	k:cyl(4.4, 1, v(0, 0.5, 0), rgb(255, 196, 90))
	for i = 1, 10 do -- straw nest
		local turn = CFrame.Angles(0, i * math.pi / 5, 0)
		local straw = if i % 2 == 0 then rgb(222, 170, 84) else rgb(190, 134, 62)
		k:shape("Ball", v(1.8, 0.8, 0.8), turn * CFrame.new(0, 1.05, -2.1) * CFrame.Angles(0, 0.25, 0.12), straw)
	end
	for i = 1, 4 do -- heat lamps on curved tusks
		local angle = i * math.pi / 2 + math.pi / 4
		local out = v(math.cos(angle), 0, math.sin(angle))
		k:bar("Ball", 0.9, out * 4 + v(0, 0.4, 0), out * 4.3 + v(0, 4, 0), BONE)
		glow(k:ball(v(0.8, 0.8, 0.8), out * 4.2 + v(0, 4, 0), rgb(255, 150, 60)))
	end
	k.model:SetAttribute("TopY", 1) -- height an egg should stand at
end)

local function fencePost(k: Kit, x: number, height: number)
	k:cyl(0.8, height, v(x, height / 2, 0), WOOD)
	k:ball(v(1.1, 0.8, 1.1), v(x, height, 0), BONE)
end

define("PenFence", function(k)
	-- Rails span all eight studs; posts sit inside so neighbouring pieces join cleanly
	for i = 0, 1 do
		k:block(v(8, 0.5, 0.35), v(0, 1.2 + i * 1.3, 0), if i == 0 then BARK else WOOD)
	end
	fencePost(k, -2, 3.4)
	fencePost(k, 2, 3.4)
end)

define("PenGate", function(k)
	fencePost(k, -3.6, 7)
	fencePost(k, 3.6, 7)
	k:bar("Ball", 1.1, v(-4.4, 6.4, 0), v(0.4, 8, 0), BONE)
	k:bar("Ball", 1.1, v(4.4, 6.4, 0), v(-0.4, 8, 0), BONE)
	k:block(v(3.4, 1.5, 0.4), v(0, 6.2, 0), WOOD)
	k:ball(v(0.9, 0.8, 0.3), v(0, 6, -0.2), GOLD) -- footprint
	for i = -1, 1 do
		k:ball(v(0.35, 0.5, 0.3), v(i * 0.4, 6.6 - math.abs(i) * 0.12, -0.2), GOLD)
	end
end)

define("TrainingBoulder", function(k)
	k:block(v(5, 4.6, 4.8), v(0, 2.3, 0), STONE, v(0, 15, 0))
	k:block(v(4.4, 4.4, 4.4), v(0.3, 2.6, 0.2), rgb(152, 146, 162), v(20, 50, 14))
	k:block(v(2, 1.6, 2), v(-2.4, 0.7, -1.6), STONE_DARK, v(0, 35, 8))
	k:cyl(2.6, 0.3, v(0, 2.6, -3.5), WHITE, v(90, 0, 0)) -- target painted on the front
	k:cyl(1.9, 0.34, v(0, 2.6, -3.5), rgb(240, 72, 66), v(90, 0, 0))
	k:cyl(1.1, 0.38, v(0, 2.6, -3.5), WHITE, v(90, 0, 0))
	k:cyl(0.5, 0.42, v(0, 2.6, -3.5), rgb(240, 72, 66), v(90, 0, 0))
end)

return PlotFallback
