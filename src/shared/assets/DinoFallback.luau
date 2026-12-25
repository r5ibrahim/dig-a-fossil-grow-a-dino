--!strict
-- Part-built dinosaurs, one builder per archetype. Limb roots pivot at their joint so clients can swing them.
local PartKit = require(script.Parent.PartKit)

type Kit = PartKit.Kit
type Palette = { main: Color3, accent: Color3, belly: Color3, dark: Color3 }

local v = Vector3.new
local SIDES = PartKit.Sides

local DinoFallback = {}

local function sideName(side: number): string
	return if side < 0 then "L" else "R"
end

-- Bird-like leg: thigh, shin and a big foot (three parts a side).
local function bipedLegs(k: Kit, p: Palette, x: number, hipY: number, z: number, girth: number)
	for _, side in SIDES do
		k:limb("Leg" .. sideName(side), v(side * x, hipY, z))
		k:ball(v(girth, hipY * 0.72, girth * 1.4), v(side * x, hipY * 0.72, z), p.dark, v(-12, 0, 0))
		k:bar("Cylinder", girth * 0.55, v(side * x, hipY * 0.5, z + girth * 0.3), v(side * x, 0.2, z), p.dark)
		k:wedge(v(girth * 0.95, girth * 0.45, girth * 1.35), v(side * x, girth * 0.225, z - girth * 0.3), p.accent)
	end
end

-- Pillar leg with a rounded foot (two parts a leg).
local function pillarLegs(k: Kit, p: Palette, x: number, hipY: number, frontZ: number, backZ: number, girth: number)
	for row, z in { frontZ, backZ } do
		local prefix = if row == 1 then "LegF" else "LegB"
		for _, side in SIDES do
			k:limb(prefix .. sideName(side), v(side * x, hipY, z))
			k:cyl(girth, hipY - girth * 0.3, v(side * x, hipY / 2 + girth * 0.15, z), p.dark)
			k:ball(v(girth * 1.25, girth * 0.6, girth * 1.35), v(side * x, girth * 0.3, z - girth * 0.12), p.accent)
		end
	end
end

local function smallArms(k: Kit, p: Palette, x: number, y: number, z: number, size: number)
	for _, side in SIDES do
		k:limb("Arm" .. sideName(side), v(side * x, y, z))
		k:bar("Ball", size * 0.45, v(side * x, y + size * 0.1, z), v(side * x, y - size * 0.7, z - size * 0.7), p.dark)
		k:ball(v(1, 1, 1) * size * 0.4, v(side * x, y - size * 0.65, z - size * 0.75), p.accent)
	end
end

local builders: { [string]: (k: Kit, p: Palette) -> () } = {}

function builders.Raptor(k, p)
	k:limb("Body")
	k:ball(v(1.9, 1.9, 2.9), v(0, 2.6, 0.1), p.main, v(8, 0, 0))
	k:ball(v(1.55, 1.5, 2.5), v(0, 2.32, -0.1), p.belly, v(8, 0, 0))
	k:ball(v(1.86, 1.86, 0.34), v(0, 2.62, 0.45), p.accent)
	k:ball(v(1.6, 1.6, 0.3), v(0, 2.6, 0.92), p.accent)
	k:limb("Head", v(0, 3.1, -0.8))
	k:ball(v(1.6, 1.5, 1.7), v(0, 4.35, -1.55), p.main)
	k:ball(v(1.15, 0.85, 1.6), v(0, 4.2, -2.35), p.main)
	k:bar("Ball", 1.15, v(0, 2.6, -0.5), v(0, 4.5, -1.5), p.main)
	k:eyes(0.66, 4.6, -1.75, 0.68)
	k:wedge(v(0.22, 0.8, 1), v(0, 5.15, -1.35), p.accent, v(-12, 0, 0))
	k:wedge(v(0.2, 0.6, 0.8), v(0, 4.85, -0.85), p.accent, v(-40, 0, 0))
	k:limb("Jaw", v(0, 3.95, -1.6))
	k:ball(v(1, 0.5, 1.5), v(0, 3.78, -2.15), p.belly)
	k:limb("Tail", v(0, 2.7, 1.1))
	k:bar("Ball", 1.15, v(0, 2.55, 0.7), v(0, 3.05, 2.9), p.main)
	k:bar("Ball", 0.62, v(0, 2.9, 2.2), v(0, 3.4, 3.3), p.accent)
	bipedLegs(k, p, 0.72, 2.3, 0.35, 0.8)
	smallArms(k, p, 0.72, 2.6, -0.95, 0.85)
end

function builders.TRex(k, p)
	k:limb("Body")
	k:ball(v(3.3, 3.5, 4.8), v(0, 4.3, 0.3), p.main, v(14, 0, 0))
	k:ball(v(2.8, 2.9, 4.1), v(0, 3.92, -0.05), p.belly, v(14, 0, 0))
	for i = 0, 1 do
		k:wedge(v(0.4, 0.95, 1.2), v(0, 6.1 - i * 0.35, 0.1 + i * 1.25), p.accent, v(-16 - i * 8, 0, 0))
	end
	k:limb("Head", v(0, 5.4, -1.2))
	k:ball(v(2.8, 2.6, 2.9), v(0, 6.9, -2.2), p.main)
	k:ball(v(2.35, 1.55, 3), v(0, 6.6, -3.2), p.main)
	k:bar("Ball", 2.4, v(0, 4.3, -0.2), v(0, 7, -2.2), p.main)
	k:eyes(1.16, 7.3, -2.65, 0.95)
	for _, side in SIDES do
		k:ball(v(0.5, 0.34, 1.15), v(side * 1.08, 7.82, -2.7), p.accent, v(-16, 0, 0))
		k:wedge(v(0.26, 0.42, 0.3), v(side * 0.5, 6.02, -4.05), PartKit.White, v(180, 0, 0))
	end
	k:limb("Jaw", v(0, 6, -2.2))
	k:ball(v(1.9, 0.75, 2.7), v(0, 5.75, -2.95), p.belly, v(-8, 0, 0))
	k:limb("Tail", v(0, 4.4, 2))
	k:bar("Ball", 2.1, v(0, 4.1, 1.3), v(0, 4.8, 4.3), p.main)
	k:bar("Ball", 1.05, v(0, 4.6, 3.3), v(0, 5.3, 4.9), p.accent)
	bipedLegs(k, p, 1.3, 3.7, 0.7, 1.45)
	smallArms(k, p, 1.25, 4.5, -1.6, 1)
end

function builders.Spino(k, p)
	k:limb("Body")
	k:ball(v(2.1, 2.2, 3.7), v(0, 2.75, 0.2), p.main, v(6, 0, 0))
	k:ball(v(1.75, 1.75, 3.2), v(0, 2.45, 0.05), p.belly, v(6, 0, 0))
	k:ball(v(0.3, 4.2, 3.5), v(0, 3.7, 0.35), p.accent)
	for i = -1, 1 do
		local top = v(0, 5.55 - math.abs(i) * 0.5, 0.35 + i * 0.95)
		k:bar("Ball", 0.42, v(0, 3.2, 0.35 + i * 0.6), top, p.dark)
	end
	k:limb("Head", v(0, 3.2, -1.2))
	k:ball(v(1.45, 1.35, 1.6), v(0, 4, -1.8), p.main)
	k:ball(v(0.95, 0.7, 2.2), v(0, 3.85, -2.75), p.main)
	k:ball(v(0.8, 0.5, 0.6), v(0, 4.05, -3.55), p.accent)
	k:bar("Ball", 1.2, v(0, 2.7, -0.7), v(0, 4.1, -1.8), p.main)
	k:eyes(0.6, 4.35, -1.95, 0.62)
	k:limb("Jaw", v(0, 3.6, -1.8))
	k:ball(v(0.8, 0.42, 2), v(0, 3.45, -2.6), p.belly)
	k:limb("Tail", v(0, 2.8, 1.5))
	k:bar("Ball", 1.35, v(0, 2.7, 1.1), v(0, 2.9, 3.2), p.main)
	k:ball(v(0.25, 1.1, 1.5), v(0, 3.15, 2.75), p.accent)
	bipedLegs(k, p, 0.85, 2.3, 0.5, 0.9)
	smallArms(k, p, 0.9, 2.7, -1.2, 1.1)
end

function builders.Trike(k, p)
	k:limb("Body")
	k:ball(v(3, 2.7, 4), v(0, 2.55, 0.7), p.main)
	k:ball(v(2.6, 2.1, 3.5), v(0, 2.15, 0.65), p.belly)
	k:limb("Head", v(0, 2.8, -0.9))
	k:ball(v(2, 1.8, 2.1), v(0, 2.6, -1.85), p.main)
	k:cyl(3.5, 0.35, v(0, 3.5, -1.05), p.accent, v(68, 0, 0))
	k:cyl(2.75, 0.35, v(0, 3.45, -1.17), p.dark, v(68, 0, 0))
	k:ball(v(1.1, 1, 1.1), v(0, 2.35, -2.75), p.accent)
	for _, side in SIDES do
		k:bar("Ball", 0.46, v(side * 0.55, 3.1, -1.8), v(side * 0.85, 4.5, -3.3), PartKit.Bone)
	end
	k:bar("Ball", 0.42, v(0, 2.6, -2.8), v(0, 3.6, -3.2), PartKit.Bone)
	k:eyes(0.88, 2.8, -2.15, 0.7)
	k:limb("Jaw", v(0, 2, -1.7))
	k:ball(v(1, 0.5, 1.4), v(0, 1.8, -2.35), p.belly)
	k:limb("Tail", v(0, 2.6, 2.3))
	k:bar("Ball", 1.1, v(0, 2.6, 2), v(0, 1.9, 3.5), p.main)
	pillarLegs(k, p, 0.95, 1.7, -0.4, 1.8, 0.95)
end

function builders.Stego(k, p)
	k:limb("Body")
	k:ball(v(2.6, 2.7, 4), v(0, 2.6, 0.2), p.main)
	k:ball(v(2.25, 2.1, 3.5), v(0, 2.2, 0.15), p.belly)
	local heights = { 1.1, 1.5, 1.45, 1 }
	for i, height in heights do
		local z = -1.35 + (i - 1) * 0.95
		k:plate(v(0.34, height, 1.35), v(0, 3.5 + height / 2 - math.abs(z - 0.1) * 0.35, z), p.accent, v(-z * 12, 0, 0))
	end
	k:limb("Head", v(0, 2.3, -1.5))
	k:ball(v(1.35, 1.25, 1.9), v(0, 2.2, -2.3), p.main)
	k:eyes(0.55, 2.45, -2.45, 0.62)
	k:limb("Jaw", v(0, 1.9, -2.1))
	k:ball(v(0.95, 0.5, 1.4), v(0, 1.75, -2.45), p.belly)
	k:limb("Tail", v(0, 2.6, 1.8))
	k:bar("Ball", 1.15, v(0, 2.6, 1.4), v(0, 2.4, 3.5), p.main)
	for _, side in SIDES do
		k:bar("Ball", 0.34, v(side * 0.1, 2.45, 2.9), v(side * 1, 3.3, 3.4), PartKit.Bone)
	end
	pillarLegs(k, p, 0.85, 1.7, -0.9, 1.3, 0.85)
end

function builders.Ptero(k, p)
	k:limb("Body")
	k:ball(v(1.6, 1.6, 2.5), v(0, 2.4, 0.2), p.main, v(20, 0, 0))
	k:ball(v(1.3, 1.3, 2.1), v(0, 2.18, 0.05), p.belly, v(20, 0, 0))
	k:limb("Head", v(0, 2.9, -0.7))
	k:ball(v(1.4, 1.3, 1.5), v(0, 3.7, -1.2), p.main)
	k:bar("Ball", 0.75, v(0, 3.7, -1.2), v(0, 3.4, -3.3), p.accent)
	k:bar("Ball", 0.62, v(0, 3.9, -1.1), v(0, 5.3, 0.7), p.accent)
	k:bar("Ball", 0.9, v(0, 2.6, -0.4), v(0, 3.8, -1.2), p.main)
	k:eyes(0.58, 3.9, -1.4, 0.62)
	k:limb("Jaw", v(0, 3.35, -1.3))
	k:bar("Ball", 0.5, v(0, 3.3, -1.1), v(0, 3.05, -2.8), p.belly)
	k:limb("Tail", v(0, 2.2, 1.2))
	k:bar("Ball", 0.55, v(0, 2.1, 0.9), v(0, 1.9, 2.4), p.dark)
	for _, side in SIDES do
		k:limb("Wing" .. sideName(side), v(side * 0.6, 2.9, -0.3))
		-- Flat triangles: full chord at the body, a straight leading edge
		local tilt = CFrame.new(side * 0.55, 2.9, -0.35) * CFrame.Angles(0, 0, side * math.rad(14))
		local flat = CFrame.fromMatrix(Vector3.zero, v(0, side, 0), v(side, 0, 0), v(0, 0, -1))
		k:shape("Wedge", v(0.16, 4, 2.6), tilt * CFrame.new(side * 2, 0, 1.3) * flat, p.accent)
		k:shape("Wedge", v(0.2, 2.6, 1.6), tilt * CFrame.new(side * 1.3, 0, 0.8) * flat, p.main)
		k:shape("Cylinder", v(4.1, 0.36, 0.36), tilt * CFrame.new(side * 2, 0, 0), p.dark)
		k:shape("Ball", v(1, 1, 1) * 0.55, tilt * CFrame.new(side * 2.6, 0.05, -0.1), PartKit.Bone)
	end
	for _, side in SIDES do
		k:limb("Leg" .. sideName(side), v(side * 0.45, 1.8, 0.6))
		k:bar("Cylinder", 0.36, v(side * 0.45, 1.8, 0.6), v(side * 0.5, 0.2, 0.3), p.dark)
		k:wedge(v(0.65, 0.3, 1), v(side * 0.5, 0.15, 0.05), p.accent)
	end
end

function builders.Titan(k, p)
	k:limb("Body")
	k:ball(v(4.1, 3.9, 5.6), v(0, 4.5, 0.9), p.main)
	k:ball(v(3.6, 3.1, 5), v(0, 3.95, 0.85), p.belly)
	for i, size in { 1.2, 1.5, 1.1 } do -- glowing back crystals
		local z = -0.5 + (i - 1) * 1.35
		PartKit.glow(k:block(v(0.6, size, size), v(0, 6.45 - math.abs(i - 2) * 0.25, z), p.accent, v(45, 0, 0)))
	end
	k:limb("Head", v(0, 5.4, -1.2))
	k:ball(v(2.1, 1.9, 2.3), v(0, 9.3, -3.7), p.main)
	k:ball(v(1.6, 1.15, 1.6), v(0, 9, -4.6), p.main)
	k:bar("Ball", 2.3, v(0, 4.3, -0.4), v(0, 7.9, -3), p.main)
	k:bar("Ball", 1.7, v(0, 6.2, -2.2), v(0, 9.8, -3.6), p.main)
	k:eyes(0.88, 9.65, -4, 0.85)
	for _, side in SIDES do
		k:bar("Ball", 0.4, v(side * 0.5, 9.9, -3.3), v(side * 0.8, 11.1, -2.8), p.accent)
	end
	k:limb("Jaw", v(0, 8.7, -3.7))
	k:ball(v(1.35, 0.6, 1.7), v(0, 8.45, -4.3), p.belly)
	k:limb("Tail", v(0, 4.6, 3.2))
	k:bar("Ball", 2, v(0, 4.6, 2.6), v(0, 3.6, 5.5), p.main)
	PartKit.glow(k:block(v(0.8, 0.8, 0.8), v(0, 3.55, 5.5), p.accent, v(45, 45, 0)))
	pillarLegs(k, p, 1.3, 3.4, -0.6, 2.4, 1.45)
end

function DinoFallback.has(archetype: string): boolean
	return builders[archetype] ~= nil
end

function DinoFallback.build(archetype: string, color: Color3, accent: Color3): Model
	local kit = PartKit.new("Dino_" .. archetype, true, true)
	builders[archetype](kit, {
		main = color,
		accent = accent,
		belly = PartKit.lighter(color, 0.45),
		dark = PartKit.darker(color, 0.22),
	})
	return kit:finish()
end

return DinoFallback
