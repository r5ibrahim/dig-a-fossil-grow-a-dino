--!strict
-- Seventeen eggs, about 4 studs tall. Each tier adds a themed decoration on top of the shared shell.
local GameConfig = require(script.Parent.Parent.GameConfig)
local PartKit = require(script.Parent.PartKit)

type Kit = PartKit.Kit

local v = Vector3.new
local glow = PartKit.glow
local SIDES = PartKit.Sides

local EggFallback = {}
EggFallback.builders = {} :: { [string]: () -> Model }

-- Half width of the shell at a height, so decorations sit on the surface.
local function radiusAt(y: number): number
	local function half(center: number, height: number, width: number): number
		local t = (y - center) / (height / 2)
		return if math.abs(t) >= 1 then 0 else width / 2 * math.sqrt(1 - t * t)
	end
	return math.max(half(2, 4, 2.9), half(1.45, 2.9, 3.1))
end

-- Point on the shell. Yaw 0 is the front (-Z).
local function on(yaw: number, y: number, out: number?): Vector3
	local radius = radiusAt(y) + (out or 0)
	local angle = math.rad(yaw)
	return v(math.sin(angle) * radius, y, -math.cos(angle) * radius)
end

local function spots(k: Kit, color: Color3, count: number, size: number, neon: boolean?)
	for i = 1, count do
		local y = 0.9 + (i * 0.83) % 2.3
		local part = k:ball(v(1, 1, 0.45) * size, on(i * 137.5, y, -0.04), color, v(0, -i * 137.5, 0))
		if neon then
			glow(part)
		end
	end
end

local function band(k: Kit, color: Color3, y: number, height: number, out: number?): BasePart
	return k:cyl(radiusAt(y) * 2 + (out or 0.16), height, v(0, y, 0), color)
end

-- A tilted ring of short bars around the egg.
local function halo(k: Kit, color: Color3, y: number, radius: number, tilt: Vector3)
	local base = CFrame.new(0, y, 0) * CFrame.Angles(math.rad(tilt.X), 0, math.rad(tilt.Z))
	local length = 2 * radius * math.tan(math.pi / 10) + 0.05
	for i = 1, 10 do
		local cframe = base * CFrame.Angles(0, i * math.pi / 5, 0) * CFrame.new(0, 0, -radius)
		glow(k:shape("Block", v(length, 0.2, 0.2), cframe, color))
	end
end

-- Shards leaning outwards around the base.
local function shards(k: Kit, color: Color3, count: number, height: number, neon: boolean?)
	for i = 1, count do
		local yaw = i * 360 / count + 20
		local tall = height * (if i % 2 == 0 then 0.7 else 1)
		local base = CFrame.new(on(yaw, 0.7, 0.15)) * CFrame.Angles(0, -math.rad(yaw), 0) * CFrame.Angles(-0.35, 0, 0)
		local part = k:shape("Wedge", v(0.55, tall, 0.55), base * CFrame.new(0, tall / 2 - 0.7, 0), color)
		if neon then
			glow(part)
		end
	end
end

type Decorate = (k: Kit, color: Color3, accent: Color3) -> ()
local decorate: { Decorate } = {
	function(k, _, a) -- Stone: chips and cracks
		spots(k, a, 9, 0.7)
		k:block(v(0.8, 0.4, 0.8), v(1.2, 0.2, -1.1), a, v(0, 30, 0))
	end,
	function(k, _, a) -- Moss: soft cap and tufts
		k:ball(v(2.3, 1, 2.3), v(0, 3.55, 0), a)
		for i = 1, 5 do
			k:ball(v(0.8, 0.95, 0.5), on(i * 72, 2.95, -0.05), a, v(0, -i * 72, 0))
		end
		spots(k, PartKit.lighter(a, 0.35), 7, 0.5)
	end,
	function(k, _, a) -- Amber: glowing flecks
		band(k, a, 1.45, 0.35)
		spots(k, a, 9, 0.6, true)
	end,
	function(k, c, a) -- Fern: leaves hugging the shell
		for i = 1, 6 do
			k:ball(
				v(0.75, 2, 0.25),
				on(i * 60, 1.4, 0.02),
				if i % 2 == 0 then a else PartKit.darker(c, 0.3),
				v(0, -i * 60, 0)
			)
		end
		k:ball(v(0.35, 1.1, 0.8), v(0, 4.1, 0.15), a, v(35, 0, 0))
	end,
	function(k, _, a) -- Raptor: stripes and a feather crest
		band(k, a, 1.1, 0.28)
		band(k, a, 1.95, 0.28)
		band(k, a, 2.8, 0.28)
		for i = -1, 1 do
			k:ball(v(0.35, 1.4, 0.5), v(i * 0.35, 4.2, 0), a, v(0, 0, -i * 25))
		end
	end,
	function(k, c, a) -- Trike: frill and three horns
		k:cyl(3.7, 0.3, v(0, 2.7, 0.75), a, v(78, 0, 0))
		k:cyl(3, 0.32, v(0, 2.7, 0.68), PartKit.darker(c, 0.3), v(78, 0, 0))
		for _, side in SIDES do
			k:bar("Ball", 0.5, v(side * 0.6, 2.6, -1), v(side * 0.95, 3.9, -2), PartKit.Bone)
		end
		k:bar("Ball", 0.45, v(0, 1.8, -1.2), v(0, 2.5, -2.1), PartKit.Bone)
	end,
	function(k, _, a) -- Stego: row of back plates
		spots(k, a, 8, 0.55)
		k:plate(v(0.35, 1.1, 1.5), v(0, 4.25, 0), a)
		k:plate(v(0.35, 1, 1.3), v(0, 3.5, 1.35), a, v(50, 0, 0))
		k:plate(v(0.35, 0.9, 1.2), v(0, 2.3, 1.85), a, v(82, 0, 0))
		k:plate(v(0.35, 1, 1.3), v(0, 3.5, -1.35), a, v(-50, 0, 0))
	end,
	function(k, _, a) -- Ptero: little wings and a crest
		band(k, a, 1.2, 0.3)
		for _, side in SIDES do
			k:ball(v(1.9, 0.9, 0.3), v(side * 2, 2.5, 0.2), a, v(0, 0, side * 32))
			k:ball(v(1.4, 0.65, 0.3), v(side * 1.8, 1.95, 0.2), PartKit.White, v(0, 0, side * 8))
		end
		k:ball(v(0.35, 0.8, 1.7), v(0, 4.1, 0.4), a, v(30, 0, 0))
	end,
	function(k, c, a) -- Spino: tall sail
		k:ball(v(0.3, 4.4, 3.9), v(0, 2.9, 0.75), a)
		for i = -1, 1 do
			k:bar(
				"Ball",
				0.42,
				v(0, 2.6, 0.5 + i * 0.4),
				v(0, 4.95 - math.abs(i) * 0.4, 0.75 + i),
				PartKit.darker(c, 0.35)
			)
		end
		spots(k, a, 8, 0.5)
	end,
	function(k, _, a) -- T-Rex: toothy belt and a crown of spikes
		band(k, a, 1.75, 0.5)
		for i = 1, 8 do
			k:wedge(v(0.42, 0.55, 0.3), on(i * 45, 1.25, 0.05), PartKit.White, v(180, i * 45, 0))
		end
		for i = 1, 4 do
			local yaw = i * 90 + 45
			k:wedge(v(0.4, 0.9, 0.5), on(yaw, 3.65, 0.05), a, v(0, -yaw, 0))
		end
	end,
	function(k, _, a) -- Frost: icicles and a snow cap
		k:ball(v(2.2, 1, 2.2), v(0, 3.6, 0), PartKit.White)
		shards(k, a, 7, 2)
		spots(k, PartKit.White, 8, 0.45)
	end,
	function(k, _, a) -- Magma: glowing seams over cooled rock
		for i = 1, 6 do
			local yaw = i * 60
			glow(k:block(v(0.22, 1.5, 0.4), on(yaw, 1.6, -0.12), a, v(0, -yaw, if i % 2 == 0 then 28 else -28)))
		end
		glow(band(k, a, 2.65, 0.2, 0.1))
		glow(k:ball(v(1.5, 0.6, 1.5), v(0, 3.8, 0), a))
		shards(k, PartKit.Black, 6, 1.4)
	end,
	function(k, _, a) -- Crystal: gem cluster growing around it
		shards(k, a, 8, 2.3, true)
		for _, part in k:pyramid(v(1.1, 1.4, 1.1), v(0, 4.35, 0), a) do
			glow(part)
		end
		spots(k, PartKit.White, 4, 0.35, true)
	end,
	function(k, _, a) -- Obsidian: black blades with violet light
		shards(k, PartKit.Black, 8, 2.6)
		glow(band(k, a, 1.9, 0.18))
		glow(band(k, a, 2.9, 0.18))
		for i = 1, 3 do
			k:plate(v(0.3, 1.5, 0.7), v(0, 4.25, (i - 2) * 0.55), a, v((i - 2) * 25, 0, 0))
		end
	end,
	function(k, _, a) -- Void: orbit ring, moons and horns
		halo(k, a, 1.9, 2.15, v(18, 0, 12))
		glow(k:ball(v(1, 1, 1) * 0.6, v(2, 2.9, -0.9), a))
		glow(k:ball(v(1, 1, 1) * 0.42, v(-2, 1.2, -1.1), a))
		for _, side in SIDES do
			k:bar("Ball", 0.6, v(side * 0.6, 3.2, 0), v(side * 1.7, 4.9, 0.1), a)
		end
		spots(k, a, 8, 0.42, true)
	end,
	function(k, _, a) -- Astral: crossed star orbits
		halo(k, a, 2, 2.15, v(28, 0, 0))
		halo(k, PartKit.White, 2, 2.35, v(-20, 0, 32))
		spots(k, PartKit.White, 9, 0.28, true)
		glow(k:block(v(0.7, 0.7, 0.7), v(0, 4.45, 0), a, v(45, 45, 0)))
	end,
	function(k, _, a) -- Celestial: crown, wings and a halo
		halo(k, a, 4.7, 1.15, v(10, 0, 0))
		band(k, a, 1.5, 0.45)
		glow(k:block(v(0.75, 0.75, 0.3), v(0, 1.5, -1.6), PartKit.lighter(a, 0.5), v(0, 0, 45)))
		for i = 1, 6 do
			local yaw = i * 60
			k:wedge(v(0.5, 0.95, 0.4), on(yaw, 3.45, 0.05), a, v(0, -yaw, 0))
		end
		for _, side in SIDES do
			for i = 1, 3 do
				local color = if i == 1 then a else PartKit.White
				local tip = v(side * (3.1 - i * 0.35), 4.3 - i * 0.85, 0.9)
				k:bar("Ball", 0.62, v(side * 1.2, 2.3 - i * 0.2, 0.4), tip, color)
			end
		end
	end,
}

local function build(tier: number): Model
	local def = GameConfig.Eggs[tier]
	local kit = PartKit.new("Egg_" .. tier, true)
	kit:ball(v(3.1, 2.9, 3.1), v(0, 1.45, 0), def.color)
	kit:ball(v(2.9, 4, 2.9), v(0, 2, 0), def.color)
	local extra = decorate[tier]
	if extra then
		extra(kit, def.color, def.accent)
	else
		spots(kit, def.accent, 6, 0.6)
	end
	return kit:finish()
end

for tier in GameConfig.Eggs do
	EggFallback.builders["Egg_" .. tier] = function()
		return build(tier)
	end
end

return EggFallback
