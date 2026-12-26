--!strict
-- Turns a planned spot into a meteor model in the world: look, facing, collision and health label.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AssetLibrary = require(ReplicatedStorage.Shared.assets.AssetLibrary)
local MeteorSpots = require(script.Parent.MeteorSpots)

local MeteorFactory = {}

local FACE_HUB = math.pi -- a model's front faces -Z; players arrive from +Z
local TURN = math.rad(40)
local SHADOW_SIZE = 4
local LABEL_LIFT = 2

-- A yaw that keeps the front towards players coming from the hub.
function MeteorFactory.yaw(random: Random): number
	return FACE_HUB + random:NextNumber(-TURN, TURN)
end

-- One upright cylinder is all the collision a meteor has; the mesh itself never collides.
function MeteorFactory.collide(model: Model, ground: Vector3, radius: number, height: number)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			item.Anchored = true
			item.CanCollide = false
			item.CanTouch = false
			item.CanQuery = false
			item.CastShadow = item.CastShadow and math.max(item.Size.X, item.Size.Y, item.Size.Z) >= SHADOW_SIZE
		end
	end
	local part = Instance.new("Part")
	part.Name = "Collision"
	part.Shape = Enum.PartType.Cylinder
	part.Size = Vector3.new(height, radius * 2, radius * 2)
	part.CFrame = CFrame.new(ground + Vector3.new(0, height / 2, 0)) * CFrame.Angles(0, 0, math.pi / 2)
	part.Transparency = 1
	part.Anchored = true
	part.CanTouch = false
	part.CastShadow = false
	part.Parent = model
end

local function buildLabel(model: Model, text: string, color: Color3, top: number): Frame
	local primary = model.PrimaryPart
	local gui = Instance.new("BillboardGui")
	gui.Name = "HealthBar"
	gui.Size = UDim2.fromScale(10, 2.4)
	gui.StudsOffsetWorldSpace = Vector3.new(0, top + LABEL_LIFT - (if primary then primary.Position.Y else 0), 0)
	gui.MaxDistance = 60
	gui.LightInfluence = 0
	if primary then
		gui.Adornee = primary
	end

	local label = Instance.new("TextLabel")
	label.Name = "NodeName"
	label.Size = UDim2.fromScale(1, 0.55)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.FredokaOne
	label.Text = text
	label.TextColor3 = color
	label.TextScaled = true
	label.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 2
	stroke.Parent = label

	local back = Instance.new("Frame")
	back.Name = "Bar"
	back.AnchorPoint = Vector2.new(0.5, 1)
	back.Position = UDim2.fromScale(0.5, 1)
	back.Size = UDim2.fromScale(0.8, 0.32)
	back.BackgroundColor3 = Color3.fromRGB(35, 30, 40)
	back.BorderSizePixel = 0
	back.Parent = gui
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.Size = UDim2.fromScale(1, 1)
	fill.BackgroundColor3 = Color3.fromRGB(95, 220, 95)
	fill.BorderSizePixel = 0
	fill.Parent = back
	for _, frame in { back, fill } do
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = frame
	end
	gui.Parent = model
	return fill
end

-- `ground` is the world point under its middle. Returns the unparented model and its health bar fill.
-- Variant, Radius and Height are set here, before the caller tags the model.
function MeteorFactory.build(
	zoneId: number,
	kind: string,
	mutation: string,
	meteor: MeteorSpots.Meteor,
	ground: Vector3,
	text: string,
	color: Color3,
	random: Random
): (Model, Frame)
	local model = AssetLibrary.node(kind, mutation, zoneId, meteor.variant)
	model:ScaleTo(model:GetScale() * meteor.scale)
	model:PivotTo(CFrame.new(ground) * CFrame.Angles(0, MeteorFactory.yaw(random), 0))
	MeteorFactory.collide(model, ground, meteor.r, meteor.h)
	model:SetAttribute("Variant", meteor.variant)
	model:SetAttribute("Radius", meteor.r)
	model:SetAttribute("Height", meteor.h)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local fill = buildLabel(model, text, color, ground.Y + meteor.h)
	return model, fill
end

return MeteorFactory
