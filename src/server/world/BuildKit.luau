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
local FLOOR_DEPTH = 4
-- Blender paths stand 0.4 above the grass at y = 0. Walking halfway between, feet neither sink nor float.
local WALK_HEIGHT = 0.2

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

-- The ground of an area, `ground` being its centre at y = 0. With Blender ground on top of it the
-- block is only there to walk on; without, it is the ground, in `color`.
function BuildKit.floor(
	parent: Instance,
	name: string,
	width: number,
	depth: number,
	ground: CFrame,
	color: Color3,
	hidden: boolean
): Part
	local top = if hidden then WALK_HEIGHT else 0
	return BuildKit.part(
		parent,
		name,
		Vector3.new(width, FLOOR_DEPTH, depth),
		ground * CFrame.new(0, top - FLOOR_DEPTH / 2, 0),
		color,
		{ transparency = if hidden then 1 else 0 }
	)
end

-- Parents an AssetLibrary model at a ground CFrame, for looks only.
function BuildKit.asset(parent: Instance, name: string, ground: CFrame, scale: number?): Model
	local model = AssetLibrary.get(name)
	if scale and scale ~= 1 then
		model:ScaleTo(model:GetScale() * scale)
	end
	model:PivotTo(ground)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			item.Anchored = true
			item.CanCollide = false
			item.CanQuery = false
			item.CanTouch = false
		end
	end
	model.Parent = parent
	return model
end

-- A sign: an unseen (or, for stand-ins, visible) board at `cframe` with text on its front.
function BuildKit.sign(
	parent: Instance,
	name: string,
	width: number,
	height: number,
	cframe: CFrame,
	lines: { Line },
	color: Color3?
): Part
	local board = BuildKit.part(parent, name, Vector3.new(width, height, 0.1), cframe, color or Color3.new(1, 1, 1), {
		transparency = if color then 0 else 1,
		collide = false,
	})
	BuildKit.text(board, Enum.NormalId.Front, lines)
	return board
end

function BuildKit.shade(color: Color3, amount: number): Color3 -- positive lightens, negative darkens
	return color:Lerp(if amount > 0 then Color3.new(1, 1, 1) else Color3.new(0, 0, 0), math.abs(amount))
end

return BuildKit
