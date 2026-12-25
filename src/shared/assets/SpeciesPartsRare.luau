--!strict
-- Themed parts for the Epic, Legendary and Mythic dinos.
local PartKit = require(script.Parent.PartKit)
local SpeciesKit = require(script.Parent.SpeciesKit)

type Kit = SpeciesKit.Kit
type Builder = (k: Kit, color: Color3, accent: Color3) -> ()

local v, rgb = Vector3.new, Color3.fromRGB
local put, pair, glow, clear = SpeciesKit.put, SpeciesKit.pair, SpeciesKit.glow, SpeciesKit.clear
local lighter, darker = PartKit.lighter, PartKit.darker
local WHITE = PartKit.White
local GOLD = rgb(255, 200, 60)

local builders: { [string]: Builder } = {}

local function sideName(limb: string, side: number): string
	return limb .. (if side < 0 then "L" else "R")
end

-- Epic --------------------------------------------------------------------------
-- Half fish: fins on every limb, a tail fluke, gills and a row of glowing spots.
function builders.RiverSpino(k, color, accent)
	local fin, spot = accent:Lerp(rgb(255, 170, 110), 0.35), rgb(120, 255, 240)
	SpeciesKit.widen(k, 0.92)
	for _, side in PartKit.Sides do
		k:limb(sideName("Arm", side))
		k:bar("Ball", 0.5, v(side * 0.95, 2.4, -1.3), v(side * 1.75, 2.7, -0.3), fin)
		k:limb(sideName("Leg", side))
		k:bar("Ball", 0.55, v(side * 1.1, 1.6, 0.7), v(side * 1.6, 1.9, 1.9), fin)
		k:limb("Head")
		k:bar("Ball", 0.4, v(side * 0.5, 4.1, -1.5), v(side * 1.35, 4.7, -0.6), fin) -- cheek fins
		k:bar("Ball", 0.12, v(side * 0.35, 3.8, -3.4), v(side * 0.85, 3.2, -4.2), lighter(color, 0.4)) -- whiskers
	end
	for index, z in { -0.7, 0, 0.7 } do
		local size = 0.42 - index * 0.05
		glow(pair(k, "Body", v(1, 0.25, z), "Ball", v(size, 0.14, size), spot))
	end
	k:limb("Tail")
	k:bar("Ball", 0.55, v(0, 2.9, 2.9), v(0, 4.2, 4.3), fin)
	k:bar("Ball", 0.5, v(0, 2.9, 2.9), v(0, 1.9, 4.1), fin)
	k:ball(v(0.2, 0.7, 1), v(0, 3.7, 2), darker(fin, 0.15), v(-10, 0, 0))
end

-- King of the pen: crown, spiked collar, cape and gold arm rings.
function builders.TyrantRex(k, _color, accent)
	local crown, ruby = CFrame.new(0, 8.25, -1.9) * CFrame.Angles(math.rad(-6), 0, 0), rgb(235, 40, 70)
	local gold = {}
	k:limb("Head")
	table.insert(gold, k:shape("Cylinder", v(0.5, 1.7, 1.7), crown * CFrame.Angles(0, 0, math.pi / 2), GOLD))
	for index = 0, 4 do
		local around = crown * CFrame.Angles(0, index / 5 * math.pi * 2, 0) * CFrame.new(0, 0, -0.72)
		table.insert(gold, k:shape("Ball", v(0.36, 1.35, 0.3), around * CFrame.new(0, 0.45, 0), GOLD))
		if index % 2 == 0 then
			glow({ k:shape("Ball", v(0.3, 0.3, 0.3), around * CFrame.new(0, 0, -0.12), ruby) })
		end
	end
	k:bar("Ball", 0.16, v(1.2, 7.9, -3), v(1.2, 6.7, -3.2), lighter(accent, 0.5)) -- old scar
	for _, part in gold do
		part.Material = Enum.Material.Metal
	end
	-- Cape over the hips, with a fur trim
	SpeciesKit.drop(k, "Body", SpeciesKit.isWedge)
	put(k, "Body", v(0, 1, 0.45), "Ball", v(3.1, 0.7, 3.4), rgb(170, 30, 50), nil, 0.45)
	put(k, "Body", v(0, 1, 0), "Ball", v(3, 0.75, 0.9), rgb(255, 245, 230), nil, 0.4)
	for index = -1, 1 do
		local lean = v(-20, 0, 0)
		put(k, "Body", v(index * 0.7, -0.05, -1), "Ball", v(0.4, 1.1, 0.4), PartKit.Bone, lean, 0.3)
	end
	for _, side in PartKit.Sides do
		local limb = sideName("Arm", side)
		k:limb(limb)
		k:shape("Cylinder", v(0.2, 0.6, 0.6), k.roots[limb].CFrame * CFrame.Angles(0, math.pi / 2, 0), GOLD)
	end
	SpeciesKit.resize(k, { "Head", "Jaw" }, 1.08)
end

-- Legendary ---------------------------------------------------------------------
-- Ice spikes along the spine, snow on its back, icicles under its jaw.
function builders.FrostRex(k, color, accent)
	local ice, snow = rgb(150, 215, 255), rgb(250, 253, 255)
	SpeciesKit.drop(k, "Body", SpeciesKit.isWedge)
	put(k, "Body", v(0, 1, 0.5), "Ball", v(2.7, 0.7, 3), snow, nil, 0.5)
	local spikes = {}
	for index, z in { 0.1, 0.55, 1.05 } do
		local tall = 2.8 - index * 0.45
		table.insert(spikes, put(k, "Body", v(0, 1, z), "Ball", v(0.75, tall, 0.75), ice, v(24, 0, 0)))
		for _, part in pair(k, "Body", v(0.5, 1, z), "Ball", v(0.5, tall * 0.65, 0.5), ice, v(20, 0, -14)) do
			table.insert(spikes, part)
		end
	end
	k:limb("Tail")
	table.insert(spikes, k:bar("Ball", 0.55, v(0, 5, 3.3), v(0, 6.7, 4), ice))
	table.insert(spikes, k:bar("Ball", 0.6, v(0, 5, 4.4), v(0, 6, 6), ice))
	k:limb("Jaw")
	for index = -1, 1 do -- frozen beard
		local x = index * 0.5
		local tip = v(x, if index == 0 then 4 else 4.5, -3.5)
		table.insert(spikes, k:bar("Ball", 0.36, v(x, 5.6, -3.4), tip, ice))
	end
	for _, spike in spikes do
		spike.Material = Enum.Material.Glass
		spike.Transparency = 0.12
	end
	put(k, "Head", v(0, 1, 0.1), "Ball", v(2, 0.55, 1.8), snow, nil, 0.45)
	k:limb("Head")
	for _, side in PartKit.Sides do
		glow({ k:bar("Ball", 0.4, v(side * 0.9, 7.8, -1.9), v(side * 1.7, 9.4, -1.2), accent:Lerp(color, 0.4)) })
	end
end

-- Black rock over glowing seams, molten horns and a burning tail club.
function builders.MagmaRex(k, color, accent)
	local hot, rock = rgb(255, 190, 60), darker(color, 0.35)
	SpeciesKit.widen(k, 1.1)
	SpeciesKit.drop(k, "Body", SpeciesKit.isWedge)
	for index, z in { 0.1, 0.6, 1.2 } do
		local size = 1.35 - index * 0.2
		put(k, "Body", v(0, 1, z), "Block", v(size, size, size), rock, v(20, 45, 0), 0.4).Material =
			Enum.Material.Basalt
		glow({ put(k, "Body", v(0, 1, z), "Ball", v(size * 0.8, 0.5, size * 0.8), hot, v(20, 0, 0), -size * 0.95) })
	end
	glow(pair(k, "Body", v(1, 0.45, -0.1), "Ball", v(0.22, 0.24, 2), accent, v(0, 25, 0)))
	glow(pair(k, "Body", v(1, -0.05, 0.5), "Ball", v(0.2, 0.24, 1.7), accent, v(0, -30, 0)))
	glow({ put(k, "Body", v(0, 0.15, -1), "Ball", v(1.4, 0.35, 1.2), hot) })
	k:limb("Head")
	for _, side in PartKit.Sides do
		k:bar("Ball", 0.75, v(side * 0.9, 7.6, -1.9), v(side * 1.9, 9, -2), rock)
		glow({ k:bar("Ball", 0.42, v(side * 1.6, 8.6, -2), v(side * 2, 9.9, -2.7), accent) })
	end
	k:limb("Jaw")
	glow({ k:ball(v(1.3, 0.3, 2), v(0, 6, -3), hot, v(-8, 0, 0)) })
	k:limb("Tail")
	k:block(v(1.3, 1.3, 1.3), v(0, 5.4, 5), rock, v(45, 20, 45)).Material = Enum.Material.Basalt
	glow({ k:ball(v(1.55, 0.5, 1.55), v(0, 5.4, 5), accent, v(25, 0, 20)) })
end

-- The sail is a fan of crystal shards.
function builders.CrystalSpino(k, color, accent)
	SpeciesKit.drop(k, "Body", function(part)
		return part.Size.X < 0.5
	end)
	local violet = lighter(color, 0.35)
	for index = -3, 3 do
		local tall = 3.6 - math.abs(index) * 0.55
		local shade = if index % 2 == 0 then accent else violet
		local frame = CFrame.new(0, 3.2, 0.35) * CFrame.Angles(math.rad(index * 15), 0, math.rad(index % 2 * 8 - 4))
		k:limb("Body")
		local shard = k:shape("Block", v(0.5, tall, 0.62), frame * CFrame.new(0, tall / 2, 0), shade)
		shard.Material = Enum.Material.Glass
		shard.Transparency = 0.15
		if index % 2 == 0 then -- lit from inside
			glow({ k:shape("Block", v(0.2, tall * 0.8, 0.25), frame * CFrame.new(0, tall / 2, 0), WHITE) })
		end
	end
	local gems = pair(k, "Body", v(1, 0.55, -0.6), "Block", v(0.55, 1.3, 0.55), accent, v(10, 45, -15))
	k:limb("Head")
	table.insert(gems, k:block(v(0.4, 1.7, 0.4), v(0, 5, -1.7), accent, v(-25, 45, 0)))
	table.insert(gems, k:block(v(0.3, 0.9, 0.3), v(0, 4.5, -3), violet, v(-20, 45, 0)))
	k:limb("Tail")
	table.insert(gems, k:block(v(0.45, 1.6, 0.45), v(0, 3.6, 2.6), violet, v(25, 45, 0)))
	table.insert(gems, k:block(v(0.6, 0.6, 1.9), v(0, 3, 3.7), accent, v(-10, 0, 45)))
	clear(gems, 0.12)
	for _, gem in gems do
		gem.Material = Enum.Material.Glass
	end
end

-- Mythic ------------------------------------------------------------------------
-- Volcanic glass blades with violet light in the cracks.
function builders.ObsidianTrike(k, color, accent)
	local glass = darker(color, 0.5)
	local blades = {}
	k:limb("Head")
	for index = -2, 2 do -- shards fanned round the frill, which leans forward
		local angle = math.rad(index * 34)
		local radial = v(math.sin(angle), math.cos(angle) * 0.93, -math.cos(angle) * 0.38)
		local base = v(0, 3.5, -1.05) + radial * 1.45
		local tip = base + radial * (1.9 - math.abs(index) * 0.25) + v(0, 0, 0.35)
		table.insert(blades, k:bar("Ball", 0.62, base, tip, glass))
		glow({ k:ball(v(0.24, 0.24, 0.24), base - radial * 0.15 + v(0, -0.1, -0.24), accent) })
	end
	for _, side in PartKit.Sides do -- horn sheaths
		table.insert(blades, k:bar("Ball", 0.6, v(side * 0.6, 3.3, -2), v(side * 1, 5.3, -4), glass))
	end
	for index, z in { 0, 0.6, 1.2 } do
		local tall = 1.9 - index * 0.25
		for _, part in pair(k, "Body", v(0.35, 1, z), "Wedge", v(0.26, tall, 0.9), glass, v(22, 0, -20)) do
			table.insert(blades, part)
		end
	end
	k:limb("Tail")
	table.insert(blades, k:bar("Ball", 0.6, v(0, 2, 3.1), v(0, 2.6, 4.8), glass))
	for _, blade in blades do
		blade.Material = Enum.Material.Glass
		blade.Reflectance = 0.12
	end
	glow(pair(k, "Body", v(1, 0.2, 0.1), "Ball", v(0.16, 0.2, 2.2), accent, v(0, 18, 0)))
end

-- Eyes in the dark, a black hole on its back and shards that never quite touch it.
function builders.VoidTitan(k, color, accent)
	local shell, pale = darker(color, 0.55), rgb(255, 170, 255)
	SpeciesKit.drop(k, "Body", function(part)
		return part.Material == Enum.Material.Neon
	end)
	local hole = CFrame.new(0, 7.5, 1) * CFrame.Angles(math.rad(18), 0, math.rad(12))
	k:limb("Body")
	k:shape("Ball", v(1.7, 1.7, 1.7), hole, Color3.new())
	glow({ k:shape("Cylinder", v(0.1, 3.3, 3.3), hole * CFrame.Angles(0, 0, math.pi / 2), accent) })
	k:shape("Cylinder", v(0.14, 2.5, 2.5), hole * CFrame.Angles(0, 0, math.pi / 2), Color3.new())
	for index = 0, 4 do
		local out = CFrame.Angles(0, index / 5 * math.pi * 2, 0) * CFrame.new(0, 7 + index % 2 * 0.8, -2.5)
		k:shape("Wedge", v(0.4, 1.4, 0.7), CFrame.new(0, 0, 1) * out * CFrame.Angles(0.3, index, 0.2), shell)
	end
	for _, direction in { v(1, 0.5, -0.5), v(1, 0.15, 0.35) } do -- watching eyes
		glow(pair(k, "Body", direction, "Ball", v(0.75, 0.3, 0.45), pale))
		pair(k, "Body", direction, "Ball", v(0.2, 0.2, 0.4), PartKit.Black, nil, -0.4)
	end
	k:limb("Head")
	k:bar("Ball", 0.6, v(0, 10, -3.5), v(0, 12, -2.6), shell)
	glow({ k:ball(v(0.5, 0.3, 0.6), v(0, 10.2, -4.2), pale) }) -- third eye
	k:limb("Tail")
	k:bar("Ball", 0.7, v(0, 3.6, 5), v(0, 4.6, 6.9), shell)
end

return builders
