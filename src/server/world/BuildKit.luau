--!strict
-- Small construction helpers shared by the world builders.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AssetLibrary = require(ReplicatedStorage.Shared.assets.AssetLibrary)

export type PartOptions = {
	material: Enum.Material?,
	transparency: number?,
	collide: boolean?,
	shape: Enum.PartType?,
}
export type Line = { text: string, color: Color3, height: number } -- height is a fraction of the board

local BuildKit = {}

local OUTLINE = Color3.fromRGB(35, 25, 45)
local PIXELS_PER_STUD = 25
local PAINT = 0.6 -- thickness of flat ground paint; most of it is buried
local MIN_SOLID_SIZE = 1.2 -- thinner asset parts stay walk-through so nobody snags on them

local function smallest(size: Vector3): number
	return math.min(size.X, size.Y, size.Z)
end

function BuildKit.part(
	parent: Instance,
	name: string,
	size: Vector3,
	cframe: CFrame,
	color: Color3,
	options: PartOptions?
): Part
	local opts: PartOptions = options or {}
	local collide = opts.collide ~= false
	local transparency = opts.transparency or 0
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.Shape = opts.shape or Enum.PartType.Block
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = opts.material or Enum.Material.SmoothPlastic
	part.Transparency = transparency
	part.CanCollide = collide
	part.CanQuery = collide
	part.CanTouch = false
	part.CastShadow = transparency < 0.5 and smallest(size) >= 2 and math.max(size.X, size.Y, size.Z) >= 7
	part.Parent = parent
	return part
end

-- Flat walk-through paint on the ground: `top` is how far it rises above y = 0.
function BuildKit.decal(
	parent: Instance,
	name: string,
	center: CFrame,
	width: number,
	depth: number,
	top: number,
	color: Color3,
	material: Enum.Material?
): Part
	return BuildKit.part(
		parent,
		name,
		Vector3.new(width, PAINT, depth),
		center * CFrame.new(0, top - PAINT / 2, 0),
		color,
		{
			material = material,
			collide = false,
		}
	)
end

function BuildKit.disc(
	parent: Instance,
	name: string,
	center: CFrame,
	diameter: number,
	top: number,
	color: Color3,
	material: Enum.Material?
): Part
	return BuildKit.part(
		parent,
		name,
		Vector3.new(PAINT, diameter, diameter),
		center * CFrame.new(0, top - PAINT / 2, 0) * CFrame.Angles(0, 0, math.pi / 2),
		color,
		{ material = material, collide = false, shape = Enum.PartType.Cylinder }
	)
end

-- Invisible marker whose bottom sits on `ground`.
function BuildKit.anchor(parent: Instance, name: string, size: Vector3, ground: CFrame): Part
	return BuildKit.part(parent, name, size, ground * CFrame.new(0, size.Y / 2, 0), Color3.new(1, 1, 1), {
		transparency = 1,
		collide = false,
	})
end

-- Writes stacked lines of text on one face of a board. Labels are named Line1, Line2...
function BuildKit.text(board: BasePart, face: Enum.NormalId, lines: { Line })
	local gui = Instance.new("SurfaceGui")
	gui.Name = "Text" .. face.Name
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = PIXELS_PER_STUD
	gui.LightInfluence = 0
	local y = 0
	for index, line in lines do
		local label = Instance.new("TextLabel")
		label.Name = "Line" .. index
		label.BackgroundTransparency = 1
		label.Position = UDim2.fromScale(0.04, y)
		label.Size = UDim2.fromScale(0.92, line.height)
		label.FontFace = Font.fromEnum(Enum.Font.FredokaOne)
		label.Text = line.text
		label.TextColor3 = line.color
		label.TextScaled = true
		local stroke = Instance.new("UIStroke")
		stroke.Color = OUTLINE
		stroke.Thickness = 5
		stroke.Parent = label
		label.Parent = gui
		y += line.height
	end
	gui.Parent = board
end

-- Parents an AssetLibrary model at a ground CFrame. `solid` makes its chunky parts collidable.
function BuildKit.place(parent: Instance, model: Model, ground: CFrame, scale: number?, solid: boolean?): Model
	if scale and scale ~= 1 then
		model:ScaleTo(model:GetScale() * scale)
	end
	model:PivotTo(ground)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			local thickness = smallest(item.Size)
			local collide = solid == true and item.Transparency < 1 and thickness >= MIN_SOLID_SIZE
			item.Anchored = true
			item.CanCollide = collide
			item.CanQuery = collide
			item.CanTouch = false
			item.CastShadow = thickness >= 2
		end
	end
	model.Parent = parent
	return model
end

function BuildKit.asset(parent: Instance, name: string, ground: CFrame, scale: number?, solid: boolean?): Model
	return BuildKit.place(parent, AssetLibrary.get(name), ground, scale, solid)
end

function BuildKit.shade(color: Color3, amount: number): Color3 -- positive lightens, negative darkens
	return color:Lerp(if amount > 0 then Color3.new(1, 1, 1) else Color3.new(0, 0, 0), math.abs(amount))
end

return BuildKit
