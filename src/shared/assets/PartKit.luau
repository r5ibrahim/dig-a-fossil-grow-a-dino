--!strict
-- Tiny builder for part-based models. Build around the origin: ground at y = 0, facing -Z.
-- Call limb() to choose which group the next shapes join; the first shape of a group is its root part.

export type Shape = "Block" | "Ball" | "Cylinder" | "Wedge" | "Corner"

type Fields = {
	model: Model,
	welded: boolean,
	limbs: boolean,
	group: string,
	roots: { [string]: BasePart },
	hinges: { [string]: CFrame },
	primary: BasePart?,
}

local Kit = {}
Kit.__index = Kit
export type Kit = typeof(setmetatable({} :: Fields, Kit))

local PartKit = {}

PartKit.White = Color3.fromRGB(255, 255, 255)
PartKit.Black = Color3.fromRGB(20, 18, 28)
PartKit.Bone = Color3.fromRGB(248, 238, 212)
PartKit.Sides = { -1, 1 }

function PartKit.lighter(color: Color3, amount: number): Color3
	return color:Lerp(PartKit.White, amount)
end

function PartKit.darker(color: Color3, amount: number): Color3
	return color:Lerp(PartKit.Black, amount)
end

function PartKit.glow(part: BasePart): BasePart
	part.Material = Enum.Material.Neon
	part.CastShadow = false
	return part
end

function PartKit.clear(part: BasePart, transparency: number): BasePart
	part.Transparency = transparency
	part.CastShadow = false
	return part
end

-- Flags every model in the library shares.
function PartKit.freeze(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.Massless = true
end

local function angles(rot: Vector3?): CFrame
	if not rot then
		return CFrame.identity
	end
	return CFrame.Angles(math.rad(rot.X), math.rad(rot.Y), math.rad(rot.Z))
end

local function weld(root: BasePart, part: BasePart)
	local constraint = Instance.new("WeldConstraint")
	constraint.Part0 = root
	constraint.Part1 = part
	constraint.Parent = part
end

-- welded: join details to their group root. limbs: also write the Limb attribute (dinos).
function PartKit.new(name: string, welded: boolean?, limbs: boolean?): Kit
	local model = Instance.new("Model")
	model.Name = name
	local fields: Fields = {
		model = model,
		welded = welded == true,
		limbs = limbs == true,
		group = "Root",
		roots = {},
		hinges = {},
		primary = nil,
	}
	return setmetatable(fields, Kit)
end

function Kit.limb(self: Kit, name: string, hinge: Vector3?)
	self.group = name
	if hinge then
		self.hinges[name] = CFrame.new(hinge)
	end
end

function Kit.shape(self: Kit, shape: Shape, size: Vector3, cframe: CFrame, color: Color3): BasePart
	local part: BasePart
	if shape == "Wedge" then
		part = Instance.new("WedgePart")
	elseif shape == "Corner" then
		part = Instance.new("CornerWedgePart")
	else
		local basic = Instance.new("Part")
		if shape == "Cylinder" then
			basic.Shape = Enum.PartType.Cylinder
		elseif shape == "Ball" then
			if size.X == size.Y and size.Y == size.Z then
				basic.Shape = Enum.PartType.Ball
			else -- Ball parts cannot stretch, a sphere mesh can
				local mesh = Instance.new("SpecialMesh")
				mesh.MeshType = Enum.MeshType.Sphere
				mesh.Parent = basic
			end
		end
		part = basic
	end
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = Enum.Material.SmoothPlastic
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.CastShadow = math.max(size.X, size.Y, size.Z) >= 1
	PartKit.freeze(part)

	local group = self.group
	local root = self.roots[group]
	if root then
		part.Name = group .. "Detail"
		if self.welded then
			weld(root, part)
		end
	else
		part.Name = group
		self.roots[group] = part
	end
	if self.limbs then
		part:SetAttribute("Limb", group)
	end
	if not self.primary then
		self.primary = part
	end
	part.Parent = self.model
	return part
end

-- Shapes take a size, a centre and an optional rotation in degrees.
function Kit.block(self: Kit, size: Vector3, position: Vector3, color: Color3, rot: Vector3?): BasePart
	return self:shape("Block", size, CFrame.new(position) * angles(rot), color)
end

function Kit.ball(self: Kit, size: Vector3, position: Vector3, color: Color3, rot: Vector3?): BasePart
	return self:shape("Ball", size, CFrame.new(position) * angles(rot), color)
end

-- Slopes down towards -Z.
function Kit.wedge(self: Kit, size: Vector3, position: Vector3, color: Color3, rot: Vector3?): BasePart
	return self:shape("Wedge", size, CFrame.new(position) * angles(rot), color)
end

-- Stands upright until rotated.
function Kit.cyl(self: Kit, diameter: number, height: number, position: Vector3, color: Color3, rot: Vector3?): BasePart
	local cframe = CFrame.new(position) * angles(rot) * CFrame.Angles(0, 0, math.pi / 2)
	return self:shape("Cylinder", Vector3.new(height, diameter, diameter), cframe, color)
end

-- Triangular plate made of two wedges: thin along X, peak at the middle of Z.
function Kit.plate(self: Kit, size: Vector3, position: Vector3, color: Color3, rot: Vector3?): { BasePart }
	local base = CFrame.new(position) * angles(rot)
	local half = Vector3.new(size.X, size.Y, size.Z / 2)
	return {
		self:shape("Wedge", half, base * CFrame.new(0, 0, -size.Z / 4), color),
		self:shape("Wedge", half, base * CFrame.new(0, 0, size.Z / 4) * CFrame.Angles(0, math.pi, 0), color),
	}
end

-- Four-sided spike made of corner wedges.
function Kit.pyramid(self: Kit, size: Vector3, position: Vector3, color: Color3, rot: Vector3?): { BasePart }
	local base = CFrame.new(position) * angles(rot)
	local parts = {}
	for quarter = 0, 3 do
		local odd = quarter % 2 == 1
		local x = (if odd then size.Z else size.X) / 2
		local z = (if odd then size.X else size.Z) / 2
		local cframe = base * CFrame.Angles(0, quarter * math.pi / 2, 0) * CFrame.new(-x / 2, 0, z / 2)
		table.insert(parts, self:shape("Corner", Vector3.new(x, size.Y, z), cframe, color))
	end
	return parts
end

-- Shape stretched between two points. A Ball gives a tapered horn or limb.
function Kit.bar(self: Kit, shape: Shape, thickness: number, from: Vector3, to: Vector3, color: Color3): BasePart
	local along = to - from
	local up = if math.abs(along.Unit.Y) > 0.99 then Vector3.xAxis else Vector3.yAxis
	local cframe = CFrame.lookAt((from + to) / 2, to, up)
	if shape == "Cylinder" then
		local size = Vector3.new(along.Magnitude, thickness, thickness)
		return self:shape(shape, size, cframe * CFrame.Angles(0, math.pi / 2, 0), color)
	end
	return self:shape(shape, Vector3.new(thickness, thickness, along.Magnitude), cframe, color)
end

-- Big friendly eyes on both sides of a head (six parts).
function Kit.eyes(self: Kit, x: number, y: number, z: number, size: number, iris: Color3?)
	for _, side in PartKit.Sides do
		self:ball(Vector3.new(size * 0.6, size, size), Vector3.new(side * x, y, z), PartKit.White)
		self:ball(
			Vector3.new(size * 0.4, size * 0.66, size * 0.62),
			Vector3.new(side * (x + size * 0.16), y, z - size * 0.12),
			iris or PartKit.Black
		)
		self:ball(
			Vector3.new(size * 0.16, size * 0.24, size * 0.24),
			Vector3.new(side * (x + size * 0.32), y + size * 0.16, z - size * 0.24),
			PartKit.White
		)
	end
end

-- Sets the PrimaryPart and the pivots, then returns the model. Limb roots pivot at their joint.
function Kit.finish(self: Kit, pivot: CFrame?): Model
	for name, hinge in self.hinges do
		local root = self.roots[name]
		if root then
			root.PivotOffset = root.CFrame:ToObjectSpace(hinge)
		end
	end
	local primary = self.primary
	if primary then
		self.model.PrimaryPart = primary
		primary.PivotOffset = primary.CFrame:ToObjectSpace(pivot or CFrame.identity)
	end
	return self.model
end

return PartKit
