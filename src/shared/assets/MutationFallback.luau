--!strict
-- Themes a part-built fossil or amber for its mutation. Used until the Blender version is imported.
-- Static decoration only: the client adds glow and motion on top.
local PartKit = require(script.Parent.PartKit)

type Kit = PartKit.Kit

local v = Vector3.new
local rgb = Color3.fromRGB
local glow, clear = PartKit.glow, PartKit.clear
local SIDES = PartKit.Sides
local WHITE = PartKit.White

type Theme = {
	fossil: Color3,
	socket: Color3, -- eye holes and trapped bugs
	rock: Color3,
	amber: Color3,
	core: Color3, -- glowing heart of the amber
	rockMaterial: Enum.Material?,
	fossilMaterial: Enum.Material?,
}

-- Places decoration relative to the model, because nodes and loot differ in size.
-- unit is the average side; at() takes half widths across, heights up, half depths back.
type Site = {
	unit: number,
	at: (x: number, y: number, z: number) -> Vector3,
}

local GOLD, GOLD_LIGHT, GOLD_DARK = rgb(255, 196, 30), rgb(255, 230, 110), rgb(214, 138, 14)
local GEM, GEM_LIGHT, GEM_DARK = rgb(125, 225, 255), rgb(228, 251, 255), rgb(60, 170, 240)
local COAL, LAVA, LAVA_LIGHT = rgb(48, 34, 42), rgb(255, 92, 20), rgb(255, 180, 45)
local ICE, ICE_DARK, SNOW = rgb(165, 219, 255), rgb(105, 175, 242), rgb(246, 251, 255)
local VOID, VOID_DARK, RIFT, RIFT_LIGHT = rgb(104, 52, 184), rgb(30, 12, 58), rgb(230, 50, 255), rgb(255, 205, 255)
local MOON, STAR, ASTRAL = rgb(255, 240, 185), rgb(255, 226, 90), rgb(95, 112, 245)
local PEARL, HALO = rgb(255, 250, 238), rgb(255, 222, 95)
local NEBULA, PINK, CYAN, SPACE = rgb(180, 62, 255), rgb(255, 120, 215), rgb(80, 230, 255), rgb(36, 18, 80)

local THEMES: { [string]: Theme } = {
	Gold = {
		fossil = GOLD_LIGHT,
		socket = rgb(84, 46, 18),
		rock = rgb(128, 82, 50),
		amber = rgb(255, 170, 25),
		core = GOLD_LIGHT,
	},
	Diamond = {
		fossil = GEM_LIGHT,
		socket = rgb(30, 90, 170),
		rock = rgb(132, 146, 172),
		amber = rgb(255, 196, 90),
		core = GEM_LIGHT,
	},
	Magma = {
		fossil = rgb(98, 74, 82),
		socket = LAVA,
		rock = COAL,
		amber = rgb(255, 110, 20),
		core = LAVA_LIGHT,
		rockMaterial = Enum.Material.Basalt,
	},
	Frozen = {
		fossil = PartKit.Bone,
		socket = rgb(42, 100, 180),
		rock = ICE,
		amber = rgb(255, 184, 70),
		core = SNOW,
		rockMaterial = Enum.Material.Ice,
	},
	Void = {
		fossil = rgb(205, 176, 250),
		socket = VOID_DARK,
		rock = rgb(62, 30, 112),
		amber = rgb(255, 140, 40),
		core = RIFT,
	},
	Astral = {
		fossil = rgb(198, 208, 255),
		socket = rgb(24, 28, 92),
		rock = rgb(70, 84, 205),
		amber = rgb(255, 178, 60),
		core = MOON,
	},
	Divine = {
		fossil = PEARL,
		socket = rgb(150, 92, 16),
		rock = rgb(250, 236, 205),
		amber = rgb(255, 190, 50),
		core = WHITE,
		rockMaterial = Enum.Material.Marble,
	},
	Galaxy = {
		fossil = rgb(255, 170, 240),
		socket = SPACE,
		rock = rgb(84, 36, 170),
		amber = rgb(255, 150, 70),
		core = PINK,
	},
}

local function brightness(color: Color3): number
	return color.R * 0.3 + color.G * 0.59 + color.B * 0.11
end

-- Keeps the light and dark steps of the plain model while swapping its colours.
local function recolour(part: BasePart, theme: Theme)
	local level = brightness(part.Color)
	if part.Material == Enum.Material.Neon then
		part.Color = theme.core
	elseif part.Transparency > 0 then
		part.Color = PartKit.lighter(theme.amber, math.clamp((level - 0.68) * 3, 0, 0.3))
	elseif level < 0.15 then
		part.Color = theme.socket
	elseif level > 0.67 then
		part.Color = PartKit.darker(theme.fossil, math.clamp((0.93 - level) * 1.2, 0, 0.3))
		part.Material = theme.fossilMaterial or part.Material
	else
		local shift = (level - 0.5) * 1.6
		part.Color = if shift > 0 then PartKit.lighter(theme.rock, shift) else PartKit.darker(theme.rock, -shift)
		part.Material = theme.rockMaterial or part.Material
	end
end

-- Motifs --------------------------------------------------------------------
-- Leans away from the middle, like a crystal growing out of the ground.
local function spike(k: Kit, base: Vector3, lean: Vector3, length: number, width: number, color: Color3): BasePart
	local up = (Vector3.yAxis + lean).Unit
	local frame = CFrame.lookAt(base + up * length * 0.35, base + up * length, Vector3.xAxis)
	return k:shape("Block", v(width, width, length), frame * CFrame.Angles(0, 0, math.pi / 4), color)
end

-- Four-pointed star facing the front (two parts).
local function star(k: Kit, position: Vector3, size: number, color: Color3, tilt: number)
	glow(k:ball(v(size * 0.26, size, size * 0.2), position, color, v(0, 0, tilt)))
	glow(k:ball(v(size, size * 0.26, size * 0.2), position, color, v(0, 0, tilt)))
end

local function gold(k: Kit, site: Site)
	local u, at = site.unit, site.at
	for i, spot in { at(-0.85, 0.08, -0.7), at(0.95, 0.09, 0.25), at(-0.8, 0.1, 0.75) } do
		k:block(v(0.24, 0.18, 0.2) * u, spot, if i == 2 then GOLD_LIGHT else GOLD, v(18 * i, 40 * i, 14))
	end
	k:cyl(u * 0.24, u * 0.05, at(0.72, 0.03, -0.9), GOLD_DARK)
	k:cyl(u * 0.24, u * 0.05, at(0.76, 0.03, -0.9) + v(0, u * 0.055, 0), GOLD_LIGHT)
	k:cyl(u * 0.24, u * 0.05, at(-0.3, 0.1, -1.08), GOLD_LIGHT, v(68, 0, 12))
	-- Crown
	local top = at(0, 1, 0)
	k:cyl(u * 0.36, u * 0.1, top, GOLD_DARK)
	for i = 0, 3 do
		local angle = i * math.pi / 2 + math.pi / 4
		local offset = v(math.cos(angle), 0, math.sin(angle)) * u * 0.14
		spike(k, top + offset, offset / u, u * 0.2, u * 0.07, GOLD)
	end
end

local function diamond(k: Kit, site: Site)
	local u, at = site.unit, site.at
	-- A cut diamond floats on top: flat crown, pointed belly
	local top = at(0, 1.05, 0) + v(0, u * 0.18, 0)
	clear(k:block(v(0.36, 0.09, 0.36) * u, top + v(0, u * 0.045, 0), GEM_LIGHT, v(0, 45, 0)), 0.05)
	for i, part in k:pyramid(v(0.36, 0.26, 0.36) * u, top - v(0, u * 0.13, 0), GEM, v(180, 45, 0)) do
		part.Color = if i % 2 == 0 then GEM else GEM_DARK
		clear(part, 0.05)
	end
	for i, spot in { at(-0.74, 0, -0.5), at(0.74, 0, -0.5), at(-0.6, 0, 0.65), at(0.6, 0, 0.65) } do
		local lean = v(math.sign(spot.X) * 0.35, 0, math.sign(spot.Z) * 0.2)
		local length = u * (if i > 2 then 0.8 else 0.42)
		clear(spike(k, spot, lean, length, u * 0.14, if i % 2 == 0 then GEM else GEM_DARK), 0.1)
	end
	for _, side in SIDES do
		clear(k:block(v(0.13, 0.13, 0.13) * u, at(side * 0.45, 0.07, -0.95), GEM_LIGHT, v(45, 0, 35)), 0.05)
	end
end

local function magma(k: Kit, site: Site)
	local u, at = site.unit, site.at
	local pool = k:cyl(u * 1.2, u * 0.04, at(0, 0, 0) + v(0, u * 0.02, 0), LAVA)
	pool.Material = Enum.Material.CrackedLava
	-- Basalt slabs, each split by a glowing seam
	for i, spot in { at(-0.78, 0, -0.5), at(0.8, 0, -0.4), at(-0.62, 0, 0.7), at(0.65, 0, 0.7) } do
		local rot = v(0, 35 * i, if spot.X < 0 then 16 else -16)
		local size = v(0.26, 0.34, 0.24) * u
		local center = spot + v(0, size.Y * 0.42, 0)
		k:block(size, center, COAL, rot).Material = Enum.Material.Basalt
		glow(k:block(v(size.X * 0.16, size.Y * 1.02, size.Z * 1.06), center, LAVA, rot))
	end
	for i, spot in { at(-0.4, 1.08, 0.1), at(0.35, 1.16, 0), at(0, 1.02, 0.4) } do
		glow(k:block(v(1, 1, 1) * u * (0.05 + 0.015 * i), spot, if i == 2 then LAVA_LIGHT else LAVA, v(45, 20 * i, 35)))
	end
end

local function frozen(k: Kit, site: Site)
	local u, at = site.unit, site.at
	-- Snow cap with short icicles, high enough to leave the face clear
	local top = at(0, 0.93, 0.08)
	k:ball(v(0.5, 0.2, 0.46) * u, top, SNOW)
	for i = 0, 4 do
		local angle = math.rad(-90 + (i - 2) * 62)
		local spot = top + v(math.cos(angle) * 0.22, 0, math.sin(angle) * 0.2) * u
		local length = u * (if i % 2 == 0 then 0.15 else 0.22)
		k:bar("Ball", u * 0.065, spot + v(0, u * 0.04, 0), spot - v(0, length, 0), if i % 2 == 0 then ICE else ICE_DARK)
	end
	for i, spot in { at(-0.74, 0, -0.45), at(0.74, 0, -0.45), at(-0.6, 0, 0.65), at(0.6, 0, 0.65) } do
		local lean = v(math.sign(spot.X) * 0.25, 0, math.sign(spot.Z) * 0.15)
		local ice = spike(k, spot, lean, u * (0.36 + 0.1 * i), u * 0.17, if i % 2 == 0 then ICE else ICE_DARK)
		clear(ice, 0.15).Material = Enum.Material.Ice
	end
	k:ball(v(1.2, 0.1, 1.15) * u, at(0, 0.01, 0), SNOW)
end

local function void(k: Kit, site: Site)
	local u, at = site.unit, site.at
	-- A tear in space stands behind the find
	local rift = at(0, 0.72, 0.75)
	k:ball(v(0.85, 1.16, 0.08) * u, rift, VOID_DARK, v(0, 0, -10))
	k:ball(v(0.56, 0.92, 0.12) * u, rift, VOID, v(0, 0, -10))
	glow(k:ball(v(0.24, 0.74, 0.16) * u, rift, RIFT, v(0, 0, -10)))
	glow(k:ball(v(0.09, 0.46, 0.2) * u, rift, RIFT_LIGHT, v(0, 0, -10)))
	local orbit = CFrame.new(at(0, 0.55, 0)) * CFrame.Angles(math.rad(-14), 0, math.rad(12))
	for i = 0, 7 do -- the gap in the ring keeps the front clear
		local frame = orbit * CFrame.Angles(0, math.rad(48 + i * 38), 0) * CFrame.new(0, 0, -0.66 * u)
		local size = v(0.09, 0.26 + 0.07 * (i % 3), 0.09) * u
		k:shape(
			"Block",
			size,
			frame * CFrame.Angles(math.rad(18), math.pi / 4, 0),
			if i % 2 == 0 then VOID else VOID_DARK
		)
	end
end

local function astral(k: Kit, site: Site)
	local u, at = site.unit, site.at
	-- Crescent moon cradling the find: five overlapping pieces, thick in the middle
	local center = at(0.1, 0.62, 0.6)
	local previous: Vector3? = nil
	for i = 0, 5 do
		local angle = math.rad(-115 + i * 46)
		local point = center + v(math.cos(angle), math.sin(angle), 0) * u * 0.62
		if previous then
			local along = point - previous
			local thickness = u * (0.3 - 0.085 * math.abs(i - 3))
			k:bar("Ball", thickness, previous - along * 0.35, point + along * 0.35, MOON)
		end
		previous = point
	end
	star(k, at(-0.6, 1, 0.3), u * 0.3, STAR, 10)
	star(k, at(-0.1, 1.2, 0.5), u * 0.2, WHITE, 0)
	star(k, at(-0.8, 0.14, -0.85), u * 0.2, STAR, -12)
	k:ball(v(0.14, 0.14, 0.14) * u, at(0.85, 0.08, -0.75), ASTRAL)
end

local function divine(k: Kit, site: Site)
	local u, at = site.unit, site.at
	local halo = CFrame.new(at(0, 1.12, 0)) * CFrame.Angles(math.rad(-16), 0, 0)
	for i = 0, 5 do
		local from = halo * CFrame.Angles(0, i * math.pi / 3, 0) * v(0, 0, -0.27 * u)
		local to = halo * CFrame.Angles(0, (i + 1) * math.pi / 3, 0) * v(0, 0, -0.27 * u)
		local along = (to - from) * 0.08
		glow(k:bar("Cylinder", u * 0.05, from - along, to + along, HALO))
	end
	for _, side in SIDES do
		local shoulder = at(side * 0.55, 0.55, 0.45)
		for i, angle in { 28, 58, 90 } do -- feathers fanning out from the shoulder
			local length = u * (0.76 - 0.12 * (i - 1))
			local frame = CFrame.new(shoulder + v(0, 0, 0.03 * u * i))
				* CFrame.Angles(0, 0, math.rad(-side * angle))
				* CFrame.new(0, length * 0.45, 0)
			k:shape("Ball", v(0.24 * u, length, 0.07 * u), frame, if i == 3 then GOLD_LIGHT else PEARL)
		end
	end
end

local function galaxy(k: Kit, site: Site)
	local u, at = site.unit, site.at
	-- Planet ring sweeping round the find, low at the front
	local ring = CFrame.new(at(0, 0.5, 0)) * CFrame.Angles(math.rad(-20), 0, math.rad(12))
	local radius, count = 0.74 * u, 7
	local length = 2.12 * radius * math.tan(math.pi / count)
	for i = 1, count do
		local frame = ring * CFrame.Angles(0, i * 2 * math.pi / count, 0) * CFrame.new(0, 0, -radius)
		k:shape("Block", v(length, 0.035 * u, 0.17 * u), frame, if i % 2 == 0 then CYAN else PINK)
	end
	-- Two spiral arms on the ground
	for i, color in { NEBULA, PINK } do
		local frame = CFrame.new(at(0, 0.02, 0)) * CFrame.Angles(0, i * math.pi, 0)
		k:shape(
			"Ball",
			v(1.25, 0.09, 0.5) * u,
			frame * CFrame.new(0.1 * u, 0, -0.4 * u) * CFrame.Angles(0, 0.4, 0),
			color
		)
	end
	star(k, at(-0.5, 1.1, 0.2), u * 0.32, STAR, 12)
	k:ball(v(0.2, 0.2, 0.2) * u, at(0.7, 1.02, 0.4), CYAN)
end

local DECORATORS: { [string]: (k: Kit, site: Site) -> () } = {
	Gold = gold,
	Diamond = diamond,
	Magma = magma,
	Frozen = frozen,
	Void = void,
	Astral = astral,
	Divine = divine,
	Galaxy = galaxy,
}

local MutationFallback = {}

function MutationFallback.decorate(model: Model, _kind: string, mutation: string)
	local theme, build = THEMES[mutation], DECORATORS[mutation]
	if not (theme and build) then
		return
	end
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			recolour(item, theme)
		end
	end

	local extents = model:GetExtentsSize()
	local kit = PartKit.new("Decoration")
	build(kit, {
		unit = (extents.X + extents.Y + extents.Z) / 3,
		at = function(x, y, z)
			return v(x * extents.X / 2, y * extents.Y, z * extents.Z / 2)
		end,
	})
	local pivot = model:GetPivot()
	for _, part in kit.model:GetChildren() do
		if part:IsA("BasePart") then
			part.Name = "MutationDetail"
			part.CFrame = pivot * part.CFrame
			part.CanTouch = false
			part.CastShadow = false
			part.Parent = model
		end
	end
	kit.model:Destroy()
end

return MutationFallback
