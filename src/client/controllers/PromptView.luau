--!strict
-- Draws the "press E" prompts of the world in the look of the menus. On touch screens and with a mouse the card itself
-- is the button.
local ProximityPromptService = game:GetService("ProximityPromptService")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local UIKit = require(script.Parent.Parent:WaitForChild("ui"):WaitForChild("UIKit"))

local PromptView = {}
local colors = UIKit.Theme.colors
local WIDTH, HEIGHT = 300, 78
local MARGIN = 12
local HOTBAR = 84

-- Follows a world point on the screen. An always-on-top BillboardGui would do the same, but ignores the size of the
-- screen and can end up half outside it.
local function follow(host: Instance, holder: Frame, scale: UIScale): RBXScriptConnection
	local screen = holder.Parent :: ScreenGui
	local last: Vector3? = nil
	-- Beside the menu tiles, and on phones the dig button.
	local touch, viewport = UIKit.layoutNow()
	local left = if touch then 172 else 236 * UIKit.hudScale(viewport)
	local right = if touch then 104 else 0
	local function place()
		local camera = workspace.CurrentCamera
		if not camera then
			return
		end
		local at = if host:IsA("Attachment")
			then host.WorldPosition
			elseif host:IsA("PVInstance") then host:GetPivot().Position
			else nil
		if not at then
			return
		end
		local point = camera:WorldToScreenPoint(at)
		if last and (last - point).Magnitude < 0.25 then
			return
		end
		last = point
		holder.Visible = point.Z > 0
		local size = screen.AbsoluteSize
		local halfWidth = WIDTH * scale.Scale / 2 + MARGIN
		local halfHeight = HEIGHT * scale.Scale / 2 + MARGIN
		holder.Position = UDim2.fromOffset(
			math.clamp(
				point.X - screen.AbsolutePosition.X,
				left + halfWidth,
				math.max(size.X - right - halfWidth, left + halfWidth)
			),
			math.clamp(
				point.Y - screen.AbsolutePosition.Y,
				halfHeight,
				math.max(size.Y - HOTBAR - halfHeight, halfHeight)
			)
		)
	end
	place()
	return RunService.PreRender:Connect(place)
end

local function show(prompt: ProximityPrompt, inputType: Enum.ProximityPromptInputType)
	local host = prompt.Parent
	if not host or prompt.Style ~= Enum.ProximityPromptStyle.Custom then
		return
	end
	local holder = UIKit.frame({
		Name = "Prompt",
		BackgroundTransparency = 1,
		Size = UDim2.new(),
		Parent = UIKit.screen("Prompts", 3),
		corner = 0,
	})
	local size = Instance.new("UIScale")
	size.Scale = if UIKit.isSmall() then 0.68 else 0.8
	size.Parent = holder

	-- One tap is enough, also where the key has to be held.
	local card = UIKit.button({
		Name = "Card",
		AnchorPoint = Vector2.new(0.5, 0.5),
		BackgroundColor3 = colors.panelLight,
		Selectable = false,
		Size = UDim2.fromOffset(WIDTH, HEIGHT),
		Parent = holder,
		corner = 20,
		stroke = 5,
	}, function()
		prompt:InputHoldBegin()
		task.wait(prompt.HoldDuration + 0.05)
		prompt:InputHoldEnd()
	end)
	local face = card:FindFirstChild("Face") :: Frame
	local touch = inputType == Enum.ProximityPromptInputType.Touch
	local key = UIKit.label({
		Name = "Key",
		AnchorPoint = Vector2.new(0, 0.5),
		BackgroundColor3 = colors.bone,
		BackgroundTransparency = if touch then 1 else 0,
		Position = UDim2.new(0, 12, 0.5, 0),
		Size = UDim2.fromOffset(48, 48),
		TextColor3 = colors.textDark,
		TextSize = 34,
		Parent = face,
		corner = 14,
		stroke = if touch then 0 else 4,
	})
	if touch then
		UIKit.icon("arrow", {
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromOffset(60, 60),
			Parent = key,
		})
	elseif inputType == Enum.ProximityPromptInputType.Gamepad then
		key.Text = string.gsub(prompt.GamepadKeyCode.Name, "^Button", "")
	else
		local name = UserInputService:GetStringForKeyCode(prompt.KeyboardKeyCode)
		key.Text = if name ~= "" then name else prompt.KeyboardKeyCode.Name
	end
	local action = UIKit.label({
		Name = "Action",
		Position = UDim2.fromOffset(74, 4),
		Size = UDim2.new(1, -86, 0, 38),
		TextSize = 30,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = face,
		textStroke = 3.5,
	})
	local object = UIKit.label({
		Name = "Object",
		Position = UDim2.fromOffset(74, 41),
		Size = UDim2.new(1, -86, 0, 25),
		TextColor3 = colors.textMuted,
		TextSize = 19,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = face,
	})
	local function write()
		action.Text = prompt.ActionText
		object.Text = prompt.ObjectText
		object.Visible = prompt.ObjectText ~= ""
		action.Position = UDim2.fromOffset(74, if object.Visible then 4 else 16)
	end
	write()

	local pop = card:FindFirstChild("Bounce") :: UIScale
	pop.Scale = 0.5
	UIKit.tween(pop, 0.2, { Scale = 1 })

	local connections = {
		follow(host, holder, size),
		prompt:GetPropertyChangedSignal("ActionText"):Connect(write),
		prompt:GetPropertyChangedSignal("ObjectText"):Connect(write),
		prompt.Triggered:Connect(function()
			card.BackgroundColor3 = colors.success
			task.delay(0.2, function()
				card.BackgroundColor3 = colors.panelLight
			end)
		end),
	}
	prompt.PromptHidden:Once(function()
		for _, connection in connections do
			connection:Disconnect()
		end
		card.Interactable = false
		UIKit.tween(pop, 0.12, { Scale = 0.5 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		task.wait(0.12)
		holder:Destroy()
	end)
end

function PromptView.start()
	ProximityPromptService.PromptShown:Connect(show)
end

return PromptView
