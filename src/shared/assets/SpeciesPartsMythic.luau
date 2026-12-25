--!strict
-- Themed parts for the Secret and Celestial dinos, and the riding gear of the mounts.
-- Mounts keep their back clear around z = 0, where the rider sits, and never change the Body root.
local PartKit = require(script.Parent.PartKit)
local SpeciesKit = require(script.Parent.SpeciesKit)

type Kit = SpeciesKit.Kit
type Builder = (k: Kit, color: Color3, accent: Color3) -> ()

local v, rgb = Vector3.new, Color3.fromRGB
local put, pair, glow = SpeciesKit.put, SpeciesKit.pair, SpeciesKit.glow
local lighter, darker = PartKit.lighter, PartKit.darker
local WHITE, BONE = PartKit.White, PartKit.Bone
local GOLD = rgb(255, 205, 70)

local builders: { [string]: Builder } = {}

local function sideName(limb: string, side: number): string
	return limb .. (if side < 0 then "L" else "R")
end

-- Secret ------------------------------------------------------------------------
-- Constellations on its wings, a crescent moon for a crest and a comet for a tail.
function builders.AstralPtero(k, _color, accent)
	local star = rgb(255, 250, 215)
	local points = { v(0.7, 0, 0.7), v(1.5, 0, 0.35), v(2.2, 0, 0.9), v(3.1, 0, 0.3) }
	for _, side in PartKit.Sides do
		k:limb(sideName("Wing", side))
		local tilt = CFrame.new(side * 0.55, 3.03, -0.35) * CFrame.Angles(0, 0, side * math.rad(14))
		local previous: Vector3? = nil
		for index, point in points do
			local at = tilt * (point * v(side, 1, 1))
			local size = if index % 2 == 0 then 0.4 else 0.28
			glow({ k:ball(v(size, 0.16, size), at, star) })
			if previous then
				glow({ k:bar("Block", 0.07, previous, at, accent) })
			end
			previous = at
		end
	end
	-- Crescent moon over the crest
	k:limb("Head")
	for index = -1, 1 do
		local angle = math.rad(index * 55)
		local moon = CFrame.new(0, 6, 0.35) * CFrame.Angles(angle, 0, 0) * CFrame.new(0, 0, 0.7)
		glow({ k:shape("Ball", v(0.28, 1, if index == 0 then 0.5 else 0.34), moon, star) })
	end
	k:limb("Tail")
	glow({ k:ball(v(0.75, 0.75, 0.75), v(0, 1.9, 2.6), WHITE) })
	k:bar("Ball", 0.6, v(0, 1.9, 2.5), v(0, 2.4, 4.6), accent).Transparency = 0.35
	k:bar("Ball", 0.4, v(0, 1.9, 2.5), v(0, 1.6, 4), lighter(accent, 0.4)).Transparency = 0.35
	glow({ put(k, "Body", v(0, 0.3, -1), "Ball", v(0.6, 0.25, 0.6), star) })
end

-- Still falling: chunks of burning meteor, a crater on its brow and debris hanging in the air.
function builders.MeteorRex(k, color, accent)
	local rock, hot = darker(color, 0.45), rgb(255, 200, 110)
	SpeciesKit.widen(k, 1.08)
	SpeciesKit.drop(k, "Body", SpeciesKit.isWedge)
	local rocks = {}
	local function meteor(limb: string, direction: Vector3, size: number, turn: number)
		table.insert(rocks, put(k, limb, direction, "Block", v(1, 1, 1) * size, rock, v(turn, turn * 2, 15), 0.4))
		glow({ put(k, limb, direction, "Ball", v(1.2, 0.35, 1.2) * size, accent, v(turn, 0, 15), 0.1) })
	end
	meteor("Body", v(0, 1, 0.15), 1.7, 30)
	meteor("Body", v(0.3, 1, 0.75), 1.3, -20)
	meteor("Body", v(-0.2, 0.9, 1.3), 1, 40)
	meteor("Head", v(0, 1, 0.2), 1.1, 20)
	for _, side in PartKit.Sides do
		k:limb("Head")
		k:bar("Ball", 0.7, v(side * 0.95, 7.7, -2), v(side * 2, 8.7, -2.6), rock)
		glow({ k:bar("Ball", 0.4, v(side * 1.75, 8.4, -2.4), v(side * 2.1, 9.8, -3.4), hot) })
	end
	k:limb("Body")
	for index = 0, 2 do -- debris in orbit
		local out = CFrame.Angles(0, index / 3 * math.pi * 2 + 0.5, 0) * CFrame.new(0, 6.6 + index * 0.5, -2.9)
		table.insert(rocks, k:shape("Block", v(0.6, 0.6, 0.6), out * CFrame.Angles(index, 1, index), rock))
	end
	glow(pair(k, "Body", v(1, 0.2, 0), "Ball", v(0.22, 0.24, 2.4), accent, v(0, 25, 0)))
	k:limb("Tail")
	table.insert(rocks, k:block(v(1.7, 1.7, 1.7), v(0, 5.4, 5.1), rock, v(45, 25, 45)))
	glow({ k:ball(v(2.1, 0.5, 2.1), v(0, 5.4, 5.1), accent, v(30, 0, 20)) })
	for _, part in rocks do
		part.Material = Enum.Material.Basalt
	end
end

-- Celestial ---------------------------------------------------------------------
-- Halo, feathered wings, gold armour and its own small planets.
function builders.CelestialTitan(k, _color, accent)
	local feather = rgb(255, 250, 235)
	SpeciesKit.drop(k, "Body", function(part)
		return part.Material == Enum.Material.Neon
	end)
	k:limb("Head")
	for index = 0, 5 do
		local around = CFrame.new(0, 12, -3.5) * CFrame.Angles(math.rad(-10), index / 6 * math.pi * 2, 0)
		glow({ k:shape("Ball", v(1.75, 0.24, 0.34), around * CFrame.new(0, 0, -1.4), accent) })
	end
	for _, side in PartKit.Sides do
		SpeciesKit.addLimb(k, sideName("Wing", side), v(side * 1.5, 5.9, 0.6), function()
			k:bar("Ball", 1.15, v(side * 1.2, 5.7, 0.5), v(side * 4.6, 9, 1.4), accent)
			k:bar("Ball", 1, v(side * 1.7, 6, 0.7), v(side * 5.4, 7.4, 2.4), feather)
			k:bar("Ball", 0.9, v(side * 1.6, 5.8, 1), v(side * 4.6, 5.9, 3), WHITE)
		end)
	end
	local armour = pair(k, "Body", v(1, 0.55, -0.55), "Ball", v(1.7, 0.7, 1.8), GOLD)
	table.insert(armour, put(k, "Body", v(0, 0.1, -1), "Ball", v(2.2, 0.6, 1.9), GOLD))
	for _, part in armour do
		part.Material = Enum.Material.Metal
	end
	-- Planets hang above the back; the middle one has a ring
	k:limb("Body")
	k:ball(v(1.1, 1.1, 1.1), v(0, 8.1, 1.4), rgb(255, 170, 110))
	k:shape("Cylinder", v(0.08, 1.9, 1.9), CFrame.new(0, 8.1, 1.4) * CFrame.Angles(0.35, 0, 1.3), accent)
	k:ball(v(0.65, 0.65, 0.65), v(1.5, 8.7, 3), rgb(120, 200, 255))
	k:limb("Tail")
	k:block(v(1.1, 1.1, 0.3), v(0, 3.7, 5.9), GOLD, v(0, 0, 45))
	k:block(v(1.1, 1.1, 0.3), v(0, 3.7, 5.9), GOLD)
end

-- Mounts ------------------------------------------------------------------------
local function saddle(k: Kit, leather: Color3, blanket: Color3, trim: Color3, width: number)
	local body = k.roots.Body
	local forward = -(body.CFrame.Position.Z / body.Size.Y * 2)
	local up = v(0, 1, forward)
	put(k, "Body", up, "Ball", v(width, 0.3, 2.2), blanket, nil, 0.6)
	put(k, "Body", up, "Ball", v(width * 0.72, 0.36, 1.5), leather, nil, 0.4)
	put(k, "Body", v(0, 1, forward + 0.75), "Ball", v(width * 0.6, 0.6, 0.4), trim, nil, 0.4)
	pair(k, "Body", v(1, 0.1, 0.45), "Block", v(0.75, 0.45, 0.8), leather, nil, 0.25) -- saddlebags
end

function builders.Mount_Raptor(k, color, accent)
	SpeciesKit.drop(k, "Head", SpeciesKit.isWedge)
	saddle(k, rgb(140, 85, 50), rgb(230, 80, 70), accent, 1.35)
	k:limb("Head")
	k:bar("Ball", 0.34, v(0, 4.9, -1.7), v(0, 6, -0.6), accent)
	k:bar("Ball", 0.3, v(0, 4.8, -1.4), v(0, 5.6, -0.1), darker(color, 0.25))
	k:cyl(1.05, 0.16, v(0, 4.15, -2.6), rgb(140, 85, 50), v(90, 0, 0)) -- bridle
	pair(k, "Leg", v(1, 0.3, 0), "Ball", v(0.5, 0.25, 0.5), accent)
end

function builders.Mount_Triceratops(k, color, accent)
	saddle(k, rgb(120, 70, 45), rgb(255, 205, 80), GOLD, 2)
	k:limb("Head")
	for index = -1, 1 do
		local angle = math.rad(index * 55)
		k:ball(
			v(0.5, 0.5, 0.5),
			v(math.sin(angle) * 1.6, 3.45 + math.cos(angle) * 1.45, -1.2 - math.cos(angle) * 0.6),
			GOLD
		)
	end
	for _, side in PartKit.Sides do
		k:limb("Head")
		k:ball(v(0.42, 0.42, 0.42), v(side * 0.82, 4.35, -3.15), GOLD)
		-- War banners behind the rider
		k:limb("Body")
		k:bar("Cylinder", 0.14, v(side * 0.9, 3.4, 2), v(side * 1.1, 6.2, 2.4), BONE)
		k:block(v(0.1, 1.1, 1.2), v(side * 1.08, 5.5, 2.95), if side < 0 then rgb(235, 75, 75) else color)
	end
	put(k, "Body", v(0, 0.1, 1), "Ball", v(1.2, 0.3, 1.2), accent)
end

function builders.Mount_Pterodactyl(k, color, accent)
	saddle(k, rgb(95, 65, 60), rgb(60, 90, 150), GOLD, 1.2)
	k:limb("Head")
	k:bar("Ball", 0.4, v(0, 5.2, 0.6), v(0, 5.7, 1.4), accent)
	k:cyl(1.42, 0.2, v(0, 3.95, -1.3), rgb(95, 65, 60), v(75, 0, 0)) -- goggle strap
	for _, side in PartKit.Sides do
		k:limb("Head")
		k:shape("Cylinder", v(0.25, 0.95, 0.95), CFrame.new(side * 0.52, 3.9, -1.4), GOLD)
		k:limb(sideName("Wing", side))
		k:ball(v(2, 0.1, 0.4), v(side * 2, 3.4, 0.2), accent, v(0, side * -18, side * 14))
		glow({ k:ball(v(0.45, 0.45, 0.45), v(side * 4.35, 3.9, -0.35), accent) })
		k:limb("Tail")
		k:bar("Ball", 0.4, v(0, 1.95, 2.1), v(side * 0.8, 2.1, 3.6), if side < 0 then accent else lighter(color, 0.4))
	end
end

function builders.Mount_InfernalRex(k, color, accent)
	local hot, rock = rgb(255, 190, 60), darker(color, 0.45)
	SpeciesKit.drop(k, "Body", SpeciesKit.isWedge)
	saddle(k, rock, rgb(120, 20, 25), hot, 2.3)
	k:limb("Head")
	for index = -1, 1 do -- burning crown
		glow({ k:bar("Ball", 0.5, v(index * 0.6, 7.9, -2), v(index, 9.6 - math.abs(index) * 0.5, -1.5), accent) })
	end
	for _, side in PartKit.Sides do
		k:bar("Ball", 0.8, v(side * 1, 7.5, -2), v(side * 2.1, 8.6, -2.8), rock)
		glow({ k:bar("Ball", 0.4, v(side * 1.85, 8.3, -2.6), v(side * 2.1, 9.4, -3.6), hot) })
	end
	k:limb("Jaw")
	glow({ k:ball(v(1.3, 0.3, 2), v(0, 6, -3), hot, v(-8, 0, 0)) })
	glow(pair(k, "Body", v(1, 0, -0.1), "Ball", v(0.2, 0.24, 2.2), accent, v(0, 28, 0)))
	k:limb("Tail")
	for index = 0, 2 do
		local z = 2.5 + index * 0.9
		k:bar("Ball", 0.5, v(0, 4.9 + index * 0.15, z), v(0, 6.3 - index * 0.1, z + 0.7), rock)
	end
	glow({ k:ball(v(0.9, 0.9, 1.4), v(0, 5.4, 5), accent, v(15, 0, 0)) })
end

return builders
