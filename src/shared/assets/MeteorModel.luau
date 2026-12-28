--!strict
-- Builds the look of one meteor: the zone's shape if it is imported, else another shape of that zone,
-- else the old rock models, grown to the size the shape list asks for.
local MeteorShapes = require(script.Parent.Parent.MeteorShapes)
local MutationFallback = require(script.Parent.MutationFallback)

export type Source = {
	has: (name: string) -> boolean,
	get: (name: string) -> Model,
}

local VARIANTS = { "A", "B", "C", "D" }
-- The glow says what is inside: warm honey for amber, the stage's own colour aged like bone for a fossil.
-- Neon turns pale colours white, so the glow keeps a minimum saturation.
local AMBER = Color3.fromRGB(255, 150, 20)
local BONE = Color3.fromRGB(222, 190, 130)
local MIN_SATURATION, MAX_VALUE = 0.62, 0.92

local MeteorModel = {}

local function shapeOf(zoneId: number, variant: string): MeteorShapes.Shape
	local shapes = MeteorShapes.get(zoneId)
	for _, shape in shapes do
		if shape.variant == variant then
			return shape
		end
	end
	return shapes[1]
end

local function vivid(color: Color3): Color3
	local hue, saturation, value = color:ToHSV()
	return Color3.fromHSV(hue, math.max(saturation, MIN_SATURATION), math.min(value, MAX_VALUE))
end

local function colourGlow(model: Model, kind: string)
	for _, item in model:GetDescendants() do
		if not item:IsA("BasePart") then
			continue
		end
		if string.find(item.Name, "Glow", 1, true) or item.Material == Enum.Material.Neon then
			item.Material = Enum.Material.Neon
			item.Color = if kind == "Amber" then AMBER else vivid(item.Color:Lerp(BONE, 0.2))
		end
	end
end

local function mark(model: Model, zoneId: number, radius: number, height: number)
	model:SetAttribute("ZoneId", zoneId)
	model:SetAttribute("Radius", radius)
	model:SetAttribute("Height", height)
end

-- The imported meteor for the zone, at the wanted shape's width. nil if the zone has none yet.
local function zoneMeteor(source: Source, zoneId: number, variant: string): Model?
	local wanted = shapeOf(zoneId, variant)
	local names = { variant }
	for _, other in VARIANTS do
		if other ~= variant then
			table.insert(names, other)
		end
	end
	for _, name in names do
		local asset = string.format("Meteor_%02d_%s", zoneId, name)
		if source.has(asset) then
			local model = source.get(asset)
			if name ~= variant then
				model:ScaleTo(model:GetScale() * wanted.radius / shapeOf(zoneId, name).radius)
			end
			return model
		end
	end
	return nil
end

-- An old rock model (imported or part-built), grown until it is as wide as the shape.
local function oldRock(source: Source, kind: string, mutation: string, radius: number): (Model, boolean)
	local own = `Node_{kind}_{mutation}`
	local dressed = mutation ~= "Normal" and source.has(own)
	local model = source.get(if dressed then own else `Node_{kind}_{if math.random() < 0.5 then "A" else "B"}`)
	local extents = model:GetExtentsSize()
	local half = math.max(extents.X, extents.Z) / 2
	if half > 0.1 then
		model:ScaleTo(model:GetScale() * radius / half)
	end
	return model, dressed
end

-- Carries ZoneId, Radius and Height attributes at scale 1; the digging service scales them.
function MeteorModel.build(source: Source, kind: string, mutation: string?, zoneId: number, variant: string): Model
	local shape = shapeOf(zoneId, variant)
	local id = mutation or "Normal"
	local model = zoneMeteor(source, zoneId, variant)
	local dressed = false
	if model then
		colourGlow(model, kind)
	else
		model, dressed = oldRock(source, kind, id, shape.radius)
	end
	local meteor = model :: Model
	mark(meteor, zoneId, shape.radius, shape.height)
	if id ~= "Normal" and not dressed then
		MutationFallback.decorate(meteor, kind, id)
	end
	return meteor
end

return MeteorModel
