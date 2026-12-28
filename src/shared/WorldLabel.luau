--!strict
-- Text and bars that float over things in the world, in the look of the menus (src/client/ui/Skin.luau).
-- Outlines are a share of the text size, so they shrink with the label instead of smothering it from afar.
local WorldLabel = {}

local OUTLINE = Color3.fromHex("#24130D")
local WHITE = Color3.new(1, 1, 1)
local FONT = Font.new("rbxasset://fonts/families/FredokaOne.json")

WorldLabel.colors = {
	text = WHITE,
	sand = Color3.fromHex("#F3DDB8"),
	cash = Color3.fromHex("#7CFF4F"),
	gold = Color3.fromHex("#FFD02B"),
	strength = Color3.fromHex("#FF9B45"),
	xp = Color3.fromHex("#28D9E8"),
	danger = Color3.fromHex("#FF3347"),
	health = Color3.fromHex("#4FD61F"),
}

-- Keep perspective scaling at a distance but cap the whole group when the camera gets close.
function WorldLabel.content(gui: BillboardGui, maxWidth: number): Frame
	local content = Instance.new("Frame")
	content.Name = "Content"
	content.BackgroundTransparency = 1
	content.AnchorPoint = Vector2.new(0.5, 0.5)
	content.Position = UDim2.fromScale(0.5, 0.5)
	content.Size = UDim2.fromScale(1, 1)
	local cap = Instance.new("UISizeConstraint")
	cap.MaxSize = Vector2.new(maxWidth, maxWidth * gui.Size.Y.Scale / gui.Size.X.Scale)
	cap.Parent = content
	content.Parent = gui
	return content
end

function WorldLabel.outline(parent: GuiObject, share: number?)
	local stroke = Instance.new("UIStroke")
	stroke.Color = OUTLINE
	stroke.StrokeSizingMode = Enum.StrokeSizingMode.ScaledSize
	stroke.Thickness = share or 0.1
	stroke.Parent = parent
end

-- y and height are shares of the parent.
function WorldLabel.text(parent: Instance, y: number, height: number, text: string, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.FontFace = FONT
	label.Position = UDim2.fromScale(0, y)
	label.Size = UDim2.fromScale(1, height)
	label.Text = text
	label.TextColor3 = color
	label.TextScaled = true
	WorldLabel.outline(label)
	label.Parent = parent
	return label
end

local function rounded(name: string, color: Color3, parent: Instance): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.BackgroundColor3 = color
	frame.BorderSizePixel = 0
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = frame
	frame.Parent = parent
	return frame
end

-- Returns the track and its fill, whose width is the share done.
function WorldLabel.bar(parent: Instance, name: string, y: number, height: number, color: Color3): (Frame, Frame)
	local track = rounded(name, Color3.fromHex("#2B160C"), parent)
	track.Position = UDim2.fromScale(0.08, y)
	track.Size = UDim2.fromScale(0.84, height)
	local border = Instance.new("UIStroke")
	border.Color = OUTLINE
	border.StrokeSizingMode = Enum.StrokeSizingMode.ScaledSize
	border.Thickness = 0.14
	border.Parent = track
	local fill = rounded("Fill", WHITE, track)
	fill.Size = UDim2.fromScale(1, 1)
	local shade = Instance.new("UIGradient")
	shade.Color = ColorSequence.new(color:Lerp(WHITE, 0.4), color)
	shade.Rotation = 90
	shade.Parent = fill
	return track, fill
end

return WorldLabel
