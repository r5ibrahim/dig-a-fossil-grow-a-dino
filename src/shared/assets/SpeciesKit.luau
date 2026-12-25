--!strict
-- Helpers for adding themed parts to a finished part-built dino. Directions are in model space (-Z is forward)
-- and point from the middle of a limb's root part; the new part grows out of the surface it hits there.
local PartKit = require(script.Parent.PartKit)

export type Kit = PartKit.Kit

local SpeciesKit = {}

local v = Vector3.new

-- A kit that adds to an existing model instead of a new one.
function SpeciesKit.open(model: Model): Kit
	local kit = PartKit.new(model.Name, true, true)
	kit.model:Destroy()
	kit.model = model
	kit.primary = model.PrimaryPart
	for _, item in model:GetChildren() do
		if item:IsA("BasePart") and item:GetAttribute("Limb") == item.Name then
			kit.roots[item.Name] = item
		end
	end
	return kit
end

-- Point on the surface of a limb's (round) root part: Y points out of the skin, -Z runs forward along it.
function SpeciesKit.surface(k: Kit, limb: string, direction: Vector3): CFrame
	local root = k.roots[limb]
	assert(root, `No limb called {limb}`)
	local half = root.Size / 2
	local out = root.CFrame:VectorToObjectSpace(direction)
	local point = out / (out / half).Magnitude
	local up = root.CFrame:VectorToWorldSpace(point / (half * half)).Unit
	local look = -Vector3.zAxis - up * up:Dot(-Vector3.zAxis)
	if look.Magnitude < 0.15 then
		look = Vector3.yAxis - up * up.Y
	end
	look = look.Unit
	return CFrame.fromMatrix(root.CFrame:PointToWorldSpace(point), look:Cross(up), up, -look)
end

-- One part on the skin. lean is in degrees (positive X tips it back); sink is how much of it is buried.
function SpeciesKit.put(
	k: Kit,
	limb: string,
	direction: Vector3,
	shape: PartKit.Shape,
	size: Vector3,
	color: Color3,
	lean: Vector3?,
	sink: number?
): BasePart
	local tilt = lean or Vector3.zero
	local cframe = SpeciesKit.surface(k, limb, direction)
		* CFrame.Angles(math.rad(tilt.X), math.rad(tilt.Y), math.rad(tilt.Z))
		* CFrame.new(0, size.Y * (0.5 - (sink or 0.3)), 0)
	k:limb(limb)
	if shape == "Cylinder" then -- cylinders run along X, stand them up
		return k:shape(shape, v(size.Y, size.X, size.Z), cframe * CFrame.Angles(0, 0, math.pi / 2), color)
	end
	return k:shape(shape, size, cframe, color)
end

-- The same part on both sides. limb "Leg", "Arm" or "Wing" picks the left and right limb.
function SpeciesKit.pair(
	k: Kit,
	limb: string,
	direction: Vector3,
	shape: PartKit.Shape,
	size: Vector3,
	color: Color3,
	lean: Vector3?,
	sink: number?
): { BasePart }
	local parts = {}
	for _, side in PartKit.Sides do
		local name = if k.roots[limb] then limb else limb .. (if side < 0 then "L" else "R")
		local tilt = lean or Vector3.zero
		local mirrored = v(tilt.X, tilt.Y * side, tilt.Z * side)
		local out = v(direction.X * side, direction.Y, direction.Z)
		table.insert(parts, SpeciesKit.put(k, name, out, shape, size, color, mirrored, sink))
	end
	return parts
end

function SpeciesKit.glow(parts: { BasePart })
	for _, part in parts do
		PartKit.glow(part)
	end
end

function SpeciesKit.clear(parts: { BasePart }, transparency: number)
	for _, part in parts do
		PartKit.clear(part, transparency)
	end
end

-- Starts a limb the archetype does not have, such as a titan's wings. The next shape becomes its root.
function SpeciesKit.addLimb(k: Kit, name: string, hinge: Vector3, build: () -> ())
	k:limb(name)
	build()
	local root = k.roots[name]
	if root then
		root.PivotOffset = root.CFrame:ToObjectSpace(CFrame.new(hinge))
	end
end

-- Removes archetype details that the species replaces. Limb roots always stay.
function SpeciesKit.drop(k: Kit, limb: string, matches: (part: BasePart) -> boolean)
	for _, item in k.model:GetChildren() do
		if item:IsA("BasePart") and item.Name == limb .. "Detail" and matches(item) then
			item:Destroy()
		end
	end
end

function SpeciesKit.isWedge(part: BasePart): boolean
	return part:IsA("WedgePart")
end

local function reweld(k: Kit, limb: string)
	local root = k.roots[limb]
	for _, item in k.model:GetChildren() do
		if item:IsA("BasePart") and item ~= root and item:GetAttribute("Limb") == limb then
			for _, child in item:GetChildren() do
				if child:IsA("WeldConstraint") then
					child:Destroy()
				end
			end
			local constraint = Instance.new("WeldConstraint")
			constraint.Part0 = root
			constraint.Part1 = item
			constraint.Parent = item
		end
	end
end

-- Scales whole limbs about the joint of the first one: {"Head", "Jaw"} grows a head without moving its neck.
function SpeciesKit.resize(k: Kit, limbs: { string }, scale: number)
	local lead = k.roots[limbs[1]]
	local joint = (lead.CFrame * lead.PivotOffset).Position
	for _, limb in limbs do
		for _, item in k.model:GetChildren() do
			if item:IsA("BasePart") and item:GetAttribute("Limb") == limb then
				local offset = item.PivotOffset
				item.Size *= scale
				item.CFrame = item.CFrame.Rotation + joint + (item.CFrame.Position - joint) * scale
				item.PivotOffset = offset.Rotation + offset.Position * scale
			end
		end
		reweld(k, limb)
	end
end

-- Makes the trunk slimmer or stouter. Its height, and so the pivot and a rider's seat, stay the same.
function SpeciesKit.widen(k: Kit, scale: number)
	for _, item in k.model:GetChildren() do
		if item:IsA("BasePart") and item:GetAttribute("Limb") == "Body" then
			item.Size *= v(scale, 1, 1)
			item.CFrame = item.CFrame.Rotation + item.CFrame.Position * v(scale, 1, 1)
		end
	end
	reweld(k, "Body")
end

return SpeciesKit
