--!strict
-- Themed parts for the Common to Rare dinos. Builders get a kit that adds to the finished archetype model.
local PartKit = require(script.Parent.PartKit)
local SpeciesKit = require(script.Parent.SpeciesKit)

type Kit = SpeciesKit.Kit
export type Builder = (k: Kit, color: Color3, accent: Color3) -> ()

local v, rgb = Vector3.new, Color3.fromRGB
local put, pair, glow, clear = SpeciesKit.put, SpeciesKit.pair, SpeciesKit.glow, SpeciesKit.clear
local lighter, darker = PartKit.lighter, PartKit.darker
local WHITE, BONE = PartKit.White, PartKit.Bone
local GOLD = rgb(255, 205, 70)

local builders: { [string]: Builder } = {}

-- Common ------------------------------------------------------------------------
-- A stout little raptor with cobbles down its back.
function builders.PebbleRaptor(k, color, accent)
	SpeciesKit.drop(k, "Head", SpeciesKit.isWedge)
	SpeciesKit.widen(k, 1.14)
	local rocks = {
		put(k, "Body", v(0.25, 1, 0.1), "Block", v(0.8, 0.6, 0.75), accent, v(8, 25, 0)),
		put(k, "Body", v(-0.35, 1, 0.65), "Block", v(0.65, 0.55, 0.7), darker(accent, 0.2), v(0, -20, 10)),
		put(k, "Body", v(0.15, 0.9, 1.15), "Block", v(0.55, 0.5, 0.5), lighter(color, 0.25), v(0, 40, 0)),
		put(k, "Head", v(0, 1, 0.15), "Block", v(0.75, 0.5, 0.7), accent, v(0, 30, 6)),
		put(k, "Head", v(0.35, 1, 0.75), "Block", v(0.4, 0.35, 0.4), darker(accent, 0.2), v(0, 10, 0)),
	}
	k:limb("Tail")
	table.insert(rocks, k:block(v(0.8, 0.75, 0.8), v(0, 3.4, 3.35), accent, v(35, 40, 10)))
	for _, rock in rocks do
		rock.Material = Enum.Material.Slate
	end
	pair(k, "Body", v(1, 0.25, -0.35), "Ball", v(0.6, 0.35, 0.6), lighter(color, 0.3))
	SpeciesKit.resize(k, { "Head", "Jaw" }, 1.1)
end

function builders.MossTrike(k, color, _accent)
	local moss, bright = darker(color, 0.35), lighter(color, 0.25)
	local cap, spots = rgb(225, 80, 70), rgb(255, 245, 225)
	SpeciesKit.widen(k, 1.08)
	local patches = {
		put(k, "Body", v(0.2, 1, -0.1), "Ball", v(1.9, 0.5, 1.7), moss, nil, 0.5),
		put(k, "Body", v(-0.5, 0.9, 0.9), "Ball", v(1.4, 0.45, 1.5), bright, nil, 0.5),
		put(k, "Head", v(0, 1, -0.1), "Ball", v(1.1, 0.4, 1), moss, nil, 0.5),
	}
	for _, patch in patches do
		patch.Material = Enum.Material.Grass
	end
	-- Two mushrooms and a toadstool on the frill
	put(k, "Body", v(0.55, 1, 0.35), "Cylinder", v(0.28, 0.8, 0.28), BONE)
	put(k, "Body", v(0.55, 1, 0.35), "Ball", v(1, 0.5, 1), cap, nil, -0.9)
	put(k, "Body", v(-0.4, 1, 0.1), "Cylinder", v(0.2, 0.55, 0.2), BONE)
	put(k, "Body", v(-0.4, 1, 0.1), "Ball", v(0.7, 0.38, 0.7), cap, nil, -0.8)
	put(k, "Body", v(0.55, 1, 0.35), "Ball", v(0.3, 0.12, 0.3), spots, nil, -7.4)
	k:limb("Head")
	k:ball(v(0.8, 0.42, 0.8), v(-0.8, 5.05, -1.6), rgb(255, 190, 90), v(-15, 0, 15))
	k:bar("Ball", 0.2, v(0.5, 4.95, -1.65), v(0.95, 5.75, -1.5), bright)
end

function builders.AmberRaptor(k, _color, accent)
	SpeciesKit.drop(k, "Head", SpeciesKit.isWedge)
	local resin, deep = rgb(255, 190, 60), rgb(255, 140, 20)
	clear({
		put(k, "Body", v(0, 1, 0.05), "Ball", v(0.9, 1, 0.95), resin),
		put(k, "Body", v(0.3, 1, 0.75), "Ball", v(0.7, 0.75, 0.7), deep),
		put(k, "Body", v(-0.3, 0.9, 1.2), "Ball", v(0.5, 0.55, 0.5), resin),
		put(k, "Head", v(0, 1, 0.1), "Ball", v(0.65, 0.95, 0.8), resin, v(25, 0, 0)),
	}, 0.3)
	-- The fossil fly caught in the biggest lump
	put(k, "Body", v(0, 1, 0.05), "Ball", v(0.2, 0.2, 0.45), PartKit.Black, v(0, 35, 0), -0.8)
	clear(pair(k, "Leg", v(1, 0.4, 0), "Ball", v(0.45, 0.4, 0.55), deep), 0.25)
	k:limb("Tail")
	clear({ k:ball(v(0.85, 0.85, 1.1), v(0, 3.45, 3.4), resin, v(15, 0, 0)) }, 0.3)
	put(k, "Body", v(0, 0.2, -1), "Ball", v(1, 0.3, 0.7), accent, nil, 0.5)
end

-- Uncommon ----------------------------------------------------------------------
-- Fern fronds stand where the plates were.
function builders.FernStego(k, color, accent)
	SpeciesKit.drop(k, "Body", SpeciesKit.isWedge)
	local shades = { darker(color, 0.25), lighter(color, 0.2) }
	for index, z in { -0.75, -0.2, 0.4, 1 } do
		local tall = if index == 2 or index == 3 then 2.3 else 1.7
		local shade = shades[index % 2 + 1]
		pair(k, "Body", v(0.22, 1, z), "Ball", v(0.75, tall, 0.22), shade, v(12, 25, -22), 0.12)
	end
	put(k, "Head", v(0.1, 1, 0.3), "Ball", v(0.3, 1, 0.16), shades[2], v(10, 0, -20), 0.1)
	put(k, "Head", v(-0.1, 1, 0.3), "Ball", v(0.3, 0.8, 0.16), shades[1], v(10, 0, 25), 0.1)
	put(k, "Head", v(0, 1, 0.1), "Ball", v(0.32, 0.32, 0.32), accent)
	k:limb("Tail")
	k:bar("Ball", 0.4, v(0, 2.4, 3.2), v(-0.7, 3, 4.3), shades[2])
	k:bar("Ball", 0.4, v(0, 2.4, 3.2), v(0.7, 3, 4.3), shades[1])
end

-- Slim, with long swept feathers.
function builders.SwiftRaptor(k, color, accent)
	SpeciesKit.drop(k, "Head", SpeciesKit.isWedge)
	SpeciesKit.widen(k, 0.86)
	local pale = lighter(color, 0.5)
	k:limb("Head")
	k:bar("Ball", 0.34, v(0, 4.8, -1.7), v(0, 5.9, 0.3), accent)
	k:bar("Ball", 0.3, v(0, 4.7, -1.3), v(0.28, 5.3, 0.55), pale)
	k:bar("Ball", 0.3, v(0, 4.7, -1.3), v(-0.28, 5.3, 0.55), pale)
	for _, side in PartKit.Sides do
		k:limb(if side < 0 then "ArmL" else "ArmR")
		k:bar("Ball", 0.32, v(side * 0.8, 2.6, -1.1), v(side * 1.5, 2.9, 0.6), accent)
		k:bar("Ball", 0.28, v(side * 0.8, 2.4, -1.2), v(side * 1.35, 2.3, 0.3), pale)
		k:limb("Tail")
		k:bar("Ball", 0.36, v(0, 3.2, 2.9), v(side * 0.85, 3.7, 4.4), accent)
	end
	k:bar("Ball", 0.4, v(0, 3.3, 2.9), v(0, 4.1, 4.7), pale)
	pair(k, "Leg", v(0.6, -0.2, 1), "Wedge", v(0.14, 0.7, 0.6), accent, v(20, 0, 0))
end

-- Rare --------------------------------------------------------------------------
-- A walking fortress: studded frill, shoulder shields and capped horns.
function builders.ShieldTrike(k, color, accent)
	local steel = rgb(200, 212, 235)
	k:limb("Head")
	for index = -2, 2 do
		local angle = math.rad(index * 38)
		local out = v(math.sin(angle) * 1.6, math.cos(angle) * 1.55, 0)
		k:ball(v(0.42, 0.42, 0.42), v(out.X, 3.45 + out.Y * 0.93, -1.2 - out.Y * 0.38), GOLD)
	end
	put(k, "Head", v(0, 0.75, -1), "Cylinder", v(0.8, 0.25, 0.8), GOLD)
	for _, part in pair(k, "Body", v(1, 0.35, -0.45), "Cylinder", v(1.7, 0.3, 1.7), steel) do
		part.Material = Enum.Material.Metal
	end
	pair(k, "Body", v(1, 0.35, -0.45), "Ball", v(0.6, 0.4, 0.6), GOLD, nil, 0.05)
	pair(k, "Body", v(1, 0.5, 0.6), "Cylinder", v(1.3, 0.28, 1.3), color:Lerp(WHITE, 0.25))
	pair(k, "Body", v(1, 0.5, 0.6), "Ball", v(0.45, 0.34, 0.45), accent, nil, 0.05)
	put(k, "Body", v(0, 1, 0.05), "Block", v(0.7, 0.3, 1.3), steel, nil, 0.45)
	put(k, "Body", v(0, 1, 0.85), "Block", v(0.6, 0.3, 1.2), steel, nil, 0.45)
	k:limb("Tail")
	k:ball(v(0.85, 0.8, 0.85), v(0, 1.9, 3.5), steel)
end

-- A setting sun rises from its back.
function builders.SunsetStego(k, _color, accent)
	SpeciesKit.drop(k, "Body", SpeciesKit.isWedge)
	local colors = { rgb(255, 120, 60), accent }
	local center = CFrame.new(0, 3.95, 0.1)
	k:limb("Body")
	k:shape("Cylinder", v(0.4, 2.5, 2.5), center, accent)
	glow({ k:shape("Cylinder", v(0.5, 1.4, 1.4), center * CFrame.new(0, 0.35, 0), rgb(255, 225, 120)) })
	for index = -3, 3 do
		local ray = center * CFrame.Angles(math.rad(index * 27), 0, 0) * CFrame.new(0, 1.65, 0)
		k:shape("Ball", v(0.3, if index % 2 == 0 then 1.7 else 1.2, 0.55), ray, colors[index % 2 + 1])
	end
	put(k, "Head", v(0, 1, 0), "Ball", v(0.6, 0.22, 0.6), accent)
	k:limb("Tail")
	for index = -1, 1 do
		local tip = v(0, 2.9 + math.cos(index) * 0.9, 3 + math.sin(index) * 0.9)
		k:bar("Ball", 0.36, v(0, 2.5, 3), tip, colors[(index + 1) % 2 + 1])
	end
end

-- Cloud collar, cloud wing tips and a little sun on its crest.
function builders.SkyPtero(k, _color, accent)
	local cloud, shade = WHITE, rgb(225, 238, 255)
	put(k, "Body", v(0, 0.9, -1), "Ball", v(1.5, 0.9, 1), cloud, nil, 0.5)
	pair(k, "Body", v(0.8, 0.5, -1), "Ball", v(0.95, 0.8, 0.9), shade, nil, 0.45)
	for _, side in PartKit.Sides do
		k:limb(if side < 0 then "WingL" else "WingR")
		k:ball(v(1.1, 0.75, 1), v(side * 4.3, 3.85, -0.2), cloud)
		k:ball(v(0.8, 0.6, 0.8), v(side * 3.65, 3.75, 0.3), shade)
		k:ball(v(1.5, 0.1, 0.35), v(side * 1.7, 3.3, 0.4), WHITE, v(0, side * -20, side * 14))
		k:limb(if side < 0 then "LegL" else "LegR")
		k:ball(v(0.65, 0.45, 0.65), v(side * 0.5, 0.6, 0.25), cloud)
	end
	k:limb("Head")
	glow({ k:ball(v(0.7, 0.7, 0.7), v(0, 5.3, 0.75), rgb(255, 225, 110)) })
	k:limb("Tail")
	k:bar("Ball", 0.45, v(0, 2, 2), v(0.45, 2.3, 3.4), accent)
	k:bar("Ball", 0.45, v(0, 2, 2), v(-0.45, 2.1, 3.3), WHITE)
end

return builders
