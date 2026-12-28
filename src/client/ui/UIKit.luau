--!strict
--[[ Shared UI toolkit. Usable as soon as it is required; start() only hooks up the Toast remote and the sounds.
How things look is in Skin; bigger pieces such as cards and progress bars are in Widgets.

Props are ordinary instance properties (Parent is applied last) plus these optional extras:
  corner = radius px, stroke = border px (0 for none), strokeColor = Color3, textStroke = text outline px (default 2.5,
  or 0 when TextColor3 is colors.textDark),
  buttons only: padding = left/right px, icon = Skin icon name, iconSize = px, shine = true for a light that sweeps by.
  Text is scaled to fit its box; TextSize is the MAXIMUM size. With AutomaticSize set, TextSize is the exact size.

UIKit.Theme                                  .colors .fonts .rarity .rarityText .mutation .mutationText
UIKit.screen(name, displayOrder?)            ScreenGui in the safe area; the same name returns the same gui
UIKit.frame(props) / label(props)            Frame / TextLabel (transparent background)
UIKit.icon(name, props)                      ImageLabel with a picture from Skin
UIKit.texture(name, tile px, props)          ImageLabel filled with a repeating picture
UIKit.button(props, onClick)                 TextButton that sinks when pressed; ignores clicks while onClick is yielding.
                                             Set .Text and .BackgroundColor3 freely afterwards. It scales from its AnchorPoint.
UIKit.tileButton(props, icon, text, onClick) square button with a big picture; returns button, picture, label
UIKit.setEnabled(button, enabled)            grey out / restore a button (set colours while it is enabled)
UIKit.holdPrompts(reason, hold)              turns the world prompts off while something covers them
UIKit.shake(gui) / confetti(n?) / flyCoins(from?)          feedback; flyCoins ends at the target set with setCashTarget
UIKit.counter(format, apply, bounce?)        returns a setter that rolls a number towards its new value
UIKit.alert(id, on) / alertBadge(id, parent) red "!" of a menu, shown wherever the menu has a button
UIKit.modal(id, title)                       (container Frame, content ScrollingFrame). Hidden until opened. Content has 14px
                                             padding, automatic Y canvas and NO layout: add your own UIListLayout/UIGridLayout.
UIKit.contentWidth() / isSmall()             px inside a modal's content / whether menus use the compact phone layout
UIKit.toggleModal(id) / openModal(id) / closeAll() / isOpen(id)
UIKit.onModalChanged(cb: (openId: string?) -> ())      runs on every open and close
UIKit.toast(text, kind)                      kind: "info" | "good" | "bad" | "warning"
UIKit.invoke(remoteName, ...)                ActionResult; never throws, toasts result.message. Yields.
UIKit.onLayout(cb: (touch: boolean, viewport: Vector2) -> ())   runs now and on device/viewport change
UIKit.hudScale(viewport)                     desktop UIScale for a HUD root
UIKit.tween(instance, seconds, goals, style?, direction?): Tween
Child names: "Border" (UIStroke), "TextStroke" (UIStroke), "Bounce" (a button's UIScale), "Face" (a button's text and icon).
Every menu is its own ScreenGui, switched off while closed: Roblox redraws a whole ScreenGui when anything in it moves. ]]
local GuiService = game:GetService("GuiService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local Types = require(Shared:WaitForChild("Types"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local Skin = require(script.Parent:WaitForChild("Skin"))

export type Props = { [string]: any }
type Modal = {
	gui: ScreenGui,
	container: Frame,
	content: ScrollingFrame,
	pop: UIScale,
	close: TextButton,
	group: string?,
}

local colors = Skin.colors
local WHITE = Color3.new(1, 1, 1)
local BLACK = Color3.new(0, 0, 0)
local CENTER = Vector2.new(0.5, 0.5)
local MIDDLE = UDim2.fromScale(0.5, 0.5)
local Quad, Back = Enum.EasingStyle.Quad, Enum.EasingStyle.Back
local In, Out = Enum.EasingDirection.In, Enum.EasingDirection.Out

local Theme = {
	colors = colors,
	fonts = Skin.fonts,
	rarity = Skin.rarity,
	mutation = Skin.mutation,
	-- Missing entries: white. Everything has a dark outline, so white reads on every colour.
	rarityText = {} :: { [string]: Color3 },
	mutationText = setmetatable({}, {
		__index = function()
			return WHITE
		end,
	}) :: any,
}
local EXTRAS = {
	Parent = true,
	corner = true,
	stroke = true,
	strokeColor = true,
	textStroke = true,
	padding = true,
	icon = true,
	iconSize = true,
	shine = true,
}

local UIKit = { Theme = Theme }

function UIKit.tween(
	instance: Instance,
	seconds: number,
	goals: Props,
	style: Enum.EasingStyle?,
	direction: Enum.EasingDirection?
): Tween
	local info = TweenInfo.new(seconds, style or Back, direction or Out)
	local tween = TweenService:Create(instance, info, goals)
	tween:Play()
	return tween
end
local tween = UIKit.tween

local playSound: ((name: string) -> ())? = nil
local function sound(name: string)
	if playSound then
		playSound(name)
	end
end

local function calm(): boolean
	return GuiService.ReducedMotionEnabled
end

local function lowGraphics(): boolean
	local settings = ClientState.get("settings")
	return settings ~= nil and settings.lowGraphics == true
end

-- Layout ---------------------------------------------------------------------
local layoutListeners: { (boolean, Vector2) -> () } = {}
local cameraConnection: RBXScriptConnection? = nil

local function currentLayout(): (boolean, Vector2)
	local camera = workspace.CurrentCamera
	local viewport = if camera then camera.ViewportSize else Vector2.new(1920, 1080)
	return UserInputService.PreferredInput == Enum.PreferredInput.Touch, viewport
end

local function layoutChanged()
	local touch, viewport = currentLayout()
	for _, callback in layoutListeners do
		task.spawn(callback, touch, viewport)
	end
end

local function watchCamera()
	if cameraConnection then
		cameraConnection:Disconnect()
	end
	local camera = workspace.CurrentCamera
	cameraConnection = if camera then camera:GetPropertyChangedSignal("ViewportSize"):Connect(layoutChanged) else nil
	layoutChanged()
end
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(watchCamera)
UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(layoutChanged)
watchCamera()

function UIKit.onLayout(callback: (touch: boolean, viewport: Vector2) -> ())
	table.insert(layoutListeners, callback)
	callback(currentLayout())
end

-- The same for something short-lived, which must not stay in the list.
function UIKit.layoutNow(): (boolean, Vector2)
	return currentLayout()
end

function UIKit.hudScale(viewport: Vector2): number
	return math.clamp(math.min(viewport.X / 1920, viewport.Y / 1080), 0.6, 2)
end

-- Size of a menu window, before its UIScale.
local MARGIN, PADDING, SCROLLBAR = 12, 14, 12
type Window = { small: boolean, scale: number, width: number, height: number, tab: number }
local function windowLayout(): Window
	local touch, viewport = currentLayout()
	local small = touch or viewport.Y < 600
	local scale = if small then 0.84 else math.clamp(UIKit.hudScale(viewport) * 1.12, 0.8, 2)
	local tab = if small then 62 else 88
	local topLeft, bottomRight = GuiService:GetGuiInset()
	local safe = viewport - topLeft - bottomRight
	local room = Vector2.new(safe.X * (if small then 0.9 else 0.92), safe.Y - 8) / scale
	local width = math.min(room.X - tab, 1080)
	local height = math.min(room.Y - (if small then 26 else 60), 690)
	return { small = small, scale = scale, width = math.floor(width), height = math.floor(height), tab = tab }
end

function UIKit.isSmall(): boolean
	return windowLayout().small
end

-- Height of a menu page that is seen without scrolling.
function UIKit.contentHeight(): number
	local window = windowLayout()
	return window.height - (if window.small then 74 else 108) - 2 * PADDING
end

function UIKit.contentWidth(): number
	return windowLayout().width - 2 * MARGIN - 2 * PADDING - SCROLLBAR
end

-- Widgets --------------------------------------------------------------------
local function addStroke(parent: Instance, name: string, thickness: number, color: Color3?, mode: Enum.ApplyStrokeMode)
	if thickness > 0 then
		local stroke = Instance.new("UIStroke")
		stroke.Name = name
		stroke.Thickness = thickness
		stroke.Color = color or colors.outline
		stroke.ApplyStrokeMode = mode
		stroke.Parent = parent
	end
end

local function addCorner(parent: Instance, radius: number): UICorner
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, radius)
	corner.Parent = parent
	return corner
end

local function finish(gui: GuiObject, props: Props, corner: number, stroke: number)
	local target = gui :: any
	for key, value in props do
		if not EXTRAS[key] then
			target[key] = value
		end
	end
	local radius: number = props.corner or corner
	if radius > 0 then
		addCorner(gui, radius)
	end
	addStroke(gui, "Border", props.stroke or stroke, props.strokeColor, Enum.ApplyStrokeMode.Border)
	if gui:IsA("TextLabel") then
		if gui.AutomaticSize == Enum.AutomaticSize.None then
			local limit = Instance.new("UITextSizeConstraint")
			limit.MaxTextSize = target.TextSize
			limit.MinTextSize = math.min(8, target.TextSize)
			limit.Parent = gui
			target.TextScaled = true
		end
		local outline = if target.TextColor3 == colors.textDark then 0 else 2.5
		addStroke(gui, "TextStroke", props.textStroke or outline, nil, Enum.ApplyStrokeMode.Contextual)
	end
	gui.Parent = props.Parent
end

function UIKit.screen(name: string, displayOrder: number?): ScreenGui
	local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
	local existing = playerGui:FindFirstChild(name)
	if existing and existing:IsA("ScreenGui") then
		return existing
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = name
	gui.DisplayOrder = displayOrder or 1
	gui.ResetOnSpawn = false
	gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = playerGui
	return gui
end

function UIKit.frame(props: Props): Frame
	local frame = Instance.new("Frame")
	frame.BackgroundColor3 = colors.panel
	frame.BorderSizePixel = 0
	finish(frame, props, 18, if props.BackgroundTransparency == 1 then 0 else 4)
	return frame
end

function UIKit.label(props: Props): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.BorderSizePixel = 0
	label.Size = UDim2.new(1, 0, 0, 28)
	label.FontFace = Skin.fonts.heading
	label.TextColor3 = colors.text
	label.TextSize = 20
	label.Text = ""
	finish(label, props, 0, 0)
	return label
end

function UIKit.setIcon(image: ImageLabel, name: string)
	local sheet, offset, size = Skin.icon(name)
	image.Image, image.ImageRectOffset, image.ImageRectSize = sheet, offset, size
	if sheet ~= "" then
		return
	end
	local standIn = image:FindFirstChild("StandIn") :: TextLabel?
	if not standIn then
		local label = Instance.new("TextLabel")
		label.Name = "StandIn"
		label.AnchorPoint = CENTER
		label.BackgroundTransparency = 1
		label.FontFace = Skin.fonts.heading
		label.Position = MIDDLE
		label.Size = UDim2.fromScale(0.66, 0.66)
		label.TextColor3 = WHITE
		label.TextScaled = true
		label.Parent = image
		standIn = label
	end
	local text = Skin.standIns[name] or "?"
	local label = standIn :: TextLabel
	label.Text = text
	label.Size = if #text == 1 then UDim2.fromScale(1, 1) else UDim2.fromScale(0.66, 0.66) -- letters look small
end

function UIKit.icon(name: string, props: Props): ImageLabel
	local image = Instance.new("ImageLabel")
	image.Name = "Icon"
	image.BackgroundTransparency = 1
	image.ScaleType = Enum.ScaleType.Fit
	UIKit.setIcon(image, name)
	finish(image, props, 0, 0)
	return image
end

function UIKit.texture(name: string, tile: number, props: Props): ImageLabel
	local image = Instance.new("ImageLabel")
	image.Name = "Texture"
	image.BackgroundTransparency = 1
	image.Image = (Skin.images :: any)[name]
	image.ScaleType = Enum.ScaleType.Tile
	image.Size = UDim2.fromScale(1, 1)
	image.TileSize = UDim2.fromOffset(tile, tile)
	finish(image, props, 0, 0)
	return image
end

-- A light band over the upper part, which makes a flat colour look like glazed plastic.
function UIKit.gloss(parent: GuiObject, radius: number, strength: number?): Frame
	local gloss = Instance.new("Frame")
	gloss.Name = "Gloss"
	gloss.BackgroundColor3 = WHITE
	gloss.BorderSizePixel = 0
	gloss.Position = UDim2.fromOffset(4, 3)
	gloss.Size = UDim2.new(1, -8, 0.42, 0)
	addCorner(gloss, math.max(radius - 4, 2))
	local fade = Instance.new("UIGradient")
	local top = 1 - (strength or 0.42)
	fade.Rotation = 90
	fade.Transparency = NumberSequence.new(top, 0.92)
	fade.Parent = gloss
	gloss.Parent = parent
	return gloss
end

-- Lit from above: lighter at the top, darker at the bottom, in one hue.
function UIKit.shade(parent: GuiObject, top: Color3, bottom: Color3): UIGradient
	parent.BackgroundColor3 = WHITE
	local gradient = parent:FindFirstChildOfClass("UIGradient") or Instance.new("UIGradient")
	gradient.Rotation = 90
	gradient.Color = ColorSequence.new(top, bottom)
	gradient.Parent = parent
	return gradient
end

function UIKit.lighter(color: Color3, amount: number): Color3
	return color:Lerp(WHITE, amount)
end

function UIKit.darker(color: Color3, amount: number): Color3
	return color:Lerp(BLACK, amount)
end

-- Whether a gui can be seen, as far as Visible and Enabled say.
local function isShown(gui: Instance): boolean
	local current: Instance? = gui
	while current do
		if current:IsA("LayerCollector") then
			return current.Enabled
		elseif current:IsA("GuiObject") and not current.Visible then
			return false
		end
		current = current.Parent
	end
	return false
end

-- One loop sweeps every shining button that is on screen; between sweeps nothing changes, so nothing is redrawn.
local shines: { [Frame]: UIGradient } = {}
local function addShine(button: GuiObject, radius: number)
	local band = Instance.new("Frame")
	band.Name = "Shine"
	band.BackgroundColor3 = WHITE
	band.BorderSizePixel = 0
	band.Size = UDim2.fromScale(1, 1)
	band.Visible = false
	band.ZIndex = 3
	addCorner(band, radius)
	local gradient = Instance.new("UIGradient")
	gradient.Rotation = 20
	gradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.38, 1),
		NumberSequenceKeypoint.new(0.42, 0.45),
		NumberSequenceKeypoint.new(0.58, 0.45),
		NumberSequenceKeypoint.new(0.62, 1),
		NumberSequenceKeypoint.new(1, 1),
	})
	gradient.Parent = band
	band.Parent = button
	shines[band] = gradient
	band.Destroying:Connect(function()
		shines[band] = nil
	end)
end

task.spawn(function()
	while true do
		task.wait(3)
		if calm() then
			continue
		end
		for band, gradient in shines do
			local button = band.Parent :: GuiObject?
			if button and button.Interactable and isShown(button) then
				band.Visible = true
				gradient.Offset = Vector2.new(-1, 0)
				tween(gradient, 0.8, { Offset = Vector2.new(1, 0) }, Quad, Enum.EasingDirection.InOut).Completed:Once(
					function()
						band.Visible = false
					end
				)
			end
		end
	end
end)

local PAYOUTS = { SellItem = true, SellDino = true, ClaimDaily = true }
local LIP = 0.1 -- share of a button's height that is its dark front edge
local SHADE = ColorSequence.new({
	ColorSequenceKeypoint.new(0, WHITE),
	ColorSequenceKeypoint.new(1 - LIP - 0.01, Color3.new(0.8, 0.8, 0.8)),
	ColorSequenceKeypoint.new(1 - LIP, Color3.new(0.52, 0.52, 0.52)),
	ColorSequenceKeypoint.new(1, Color3.new(0.52, 0.52, 0.52)),
})

function UIKit.button(props: Props, onClick: () -> ()): TextButton
	local button = Instance.new("TextButton")
	button.AutoButtonColor = false
	button.BackgroundColor3 = colors.success
	button.BorderSizePixel = 0
	button.Size = UDim2.fromOffset(180, 56)
	button.TextTransparency = 1 -- drawn by the label below, which the shading must not touch
	button.TextSize = 24
	button.Text = ""
	finish(button, props, 14, 4)
	local radius: number = props.corner or 14
	UIKit.gloss(button, radius)

	local shade = Instance.new("UIGradient")
	shade.Name = "Shade"
	shade.Rotation = 90
	shade.Color = SHADE
	shade.Parent = button

	local face = Instance.new("Frame")
	face.Name = "Face"
	face.BackgroundTransparency = 1
	face.Size = UDim2.fromScale(1, 1 - LIP)
	face.ZIndex = 2
	face.Parent = button
	local left: number = props.padding or 8
	if props.icon then
		local size: number = props.iconSize or 36
		UIKit.icon(props.icon, {
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.new(0, left - 2, 0.5, 0),
			Size = UDim2.fromOffset(size, size),
			Parent = face,
		})
		left += size + 2
	end
	if props.Text then
		local label = UIKit.label({
			Name = "Label",
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.new(0, left, 0.5, 0),
			Size = UDim2.new(1, -left - (props.padding or 8), 1, -8),
			Text = button.Text,
			TextColor3 = props.TextColor3,
			TextSize = button.TextSize,
			TextWrapped = props.TextWrapped,
			Parent = face,
			textStroke = props.textStroke or 3,
		})
		button:GetPropertyChangedSignal("Text"):Connect(function()
			label.Text = button.Text
		end)
	end
	if props.shine then
		addShine(button, radius)
	end

	local scale = Instance.new("UIScale")
	scale.Name = "Bounce"
	scale.Parent = button
	local hovering, busy = false, false
	local function rest()
		tween(scale, 0.22, { Scale = if hovering then 1.06 else 1 })
		tween(face, 0.16, { Position = UDim2.new() }, Quad)
		tween(shade, 0.16, { Offset = Vector2.zero }, Quad)
	end
	local function hover(on: boolean): () -> ()
		return function()
			if hovering == on then
				return
			end
			hovering = on
			if on and UserInputService.PreferredInput == Enum.PreferredInput.KeyboardAndMouse then
				sound("Hover")
			end
			rest()
		end
	end
	button.MouseEnter:Connect(hover(true))
	button.MouseLeave:Connect(hover(false))
	button.SelectionGained:Connect(hover(true))
	button.SelectionLost:Connect(hover(false))
	button.MouseButton1Down:Connect(function()
		-- The face sinks over the front edge, like a real key.
		tween(scale, 0.05, { Scale = 0.93 }, Quad)
		tween(face, 0.05, { Position = UDim2.fromScale(0, LIP * 0.8) }, Quad)
		tween(shade, 0.05, { Offset = Vector2.new(0, LIP) }, Quad)
	end)
	button.MouseButton1Up:Connect(rest)
	button.Activated:Connect(function()
		if UserInputService.PreferredInput == Enum.PreferredInput.Touch then
			hovering = false -- a finger never sends a reliable MouseLeave
		end
		rest()
		if busy then
			return
		end
		busy = true
		sound("Click")
		local ok, problem = pcall(function(): any
			onClick()
			return nil
		end)
		busy = false
		if not ok then
			warn(`[UIKit] {button.Name}: {problem}`)
		end
	end)
	return button
end

-- A square button: a big picture that sticks out at the top, and a name along the bottom.
function UIKit.tileButton(
	props: Props,
	iconName: string,
	text: string,
	onClick: () -> ()
): (TextButton, ImageLabel, TextLabel)
	local button = UIKit.button(props, onClick)
	UIKit.texture("studs", 30, { ImageTransparency = 0.84, Parent = button, corner = props.corner or 14 })
	local face = button:FindFirstChild("Face") :: Frame
	local image = UIKit.icon(iconName, {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, -0.1),
		Size = UDim2.fromScale(0.94, 0.94),
		Parent = face,
	})
	local label = UIKit.label({
		Name = "Label",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, 3),
		Size = UDim2.fromScale(1, 0.34),
		Text = text,
		TextSize = props.TextSize or 24,
		ZIndex = 2,
		Parent = face,
		textStroke = 3,
	})
	return button, image, label
end

function UIKit.setEnabled(button: TextButton, enabled: boolean)
	if button.Interactable == enabled then
		return
	end
	button.Interactable = enabled
	if enabled then
		local color = button:GetAttribute("EnabledColor")
		button.BackgroundColor3 = if typeof(color) == "Color3" then color else button.BackgroundColor3
	else
		button:SetAttribute("EnabledColor", button.BackgroundColor3)
		button.BackgroundColor3 = colors.disabled
	end
end

function UIKit.counter(format: (number) -> string, apply: (string) -> (), bounce: UIScale?): (number) -> ()
	local shown = Instance.new("NumberValue")
	local last = ""
	shown.Changed:Connect(function(value: number)
		local text = format(value)
		if text ~= last then
			last = text
			apply(text)
		end
	end)
	local target: number? = nil
	return function(value: number)
		local before = target
		target = value
		if before == nil or calm() then
			shown.Value = value
			apply(format(value))
			return
		end
		if bounce and value > before * 1.02 then -- not for the steady income
			bounce.Scale = 1.14
			tween(bounce, 0.3, { Scale = 1 })
		end
		tween(shown, 0.45, { Value = value }, Quad)
	end
end

-- Feedback -------------------------------------------------------------------
local shaking: { [GuiObject]: boolean } = {}
function UIKit.shake(gui: GuiObject)
	if shaking[gui] or calm() then
		return
	end
	shaking[gui] = true
	local rest = gui.Position
	for _, x in { -7, 7, -5, 4, 0 } do
		tween(gui, 0.04, { Position = rest + UDim2.fromOffset(x, 0) }, Quad)
		task.wait(0.04)
	end
	gui.Position = rest
	shaking[gui] = nil
end

local PAPER = { "#FF4B55", "#FFD02B", "#4FD61F", "#2EA6FF", "#A64BFF", "#FFF4D6" }
type Paper = { gui: Frame, x: number, y: number, vx: number, vy: number, spin: number, turn: number }
local paperPool: { Frame } = {}
local flying: { Paper } = {}
local paperLoop: RBXScriptConnection? = nil

local function stepPaper(deltaTime: number)
	for index = #flying, 1, -1 do
		local paper = flying[index]
		paper.vy += 1500 * deltaTime
		paper.vx *= math.exp(-1.6 * deltaTime)
		paper.x += paper.vx * deltaTime
		paper.y += math.min(paper.vy, 420) * deltaTime
		paper.turn += paper.spin * deltaTime
		paper.gui.Position = UDim2.fromOffset(paper.x, paper.y)
		paper.gui.Rotation = paper.turn
		local parent = paper.gui.Parent :: ScreenGui
		if paper.y > parent.AbsoluteSize.Y + 30 then
			paper.gui.Visible = false
			table.insert(paperPool, paper.gui)
			table.remove(flying, index)
		end
	end
	if #flying == 0 and paperLoop then
		paperLoop:Disconnect()
		paperLoop = nil
	end
end

local function effectsScreen(): ScreenGui
	return UIKit.screen("UiEffects", 18)
end

local function newPaper(screen: ScreenGui): Frame
	local gui = Instance.new("Frame")
	gui.BorderSizePixel = 0
	gui.AnchorPoint = CENTER
	gui.Size = UDim2.fromOffset(9, 15)
	gui.Parent = screen
	return gui
end

function UIKit.confetti(amount: number?)
	if calm() then
		return
	end
	local screen = effectsScreen()
	local size = screen.AbsoluteSize
	local count = math.min(amount or 44, 60 - #flying)
	if lowGraphics() then
		count //= 3
	end
	for index = 1, count do
		local gui = table.remove(paperPool) or newPaper(screen)
		gui.BackgroundColor3 = Color3.fromHex(PAPER[index % #PAPER + 1])
		gui.Visible = true
		local side = if index % 2 == 0 then 1 else -1
		table.insert(flying, {
			gui = gui,
			x = size.X * (0.5 - side * 0.22),
			y = size.Y * 0.62,
			vx = side * math.random(-120, 620),
			vy = -math.random(650, 1150),
			spin = math.random(-420, 420),
			turn = math.random(0, 360),
		})
	end
	if not paperLoop then
		paperLoop = RunService.RenderStepped:Connect(stepPaper)
	end
end

local cashTarget: GuiObject? = nil
function UIKit.setCashTarget(gui: GuiObject)
	cashTarget = gui
end

local coins: { ImageLabel } = {}
-- Coins hop out of a point (the middle of the screen by default) and into the cash counter.
function UIKit.flyCoins(from: Vector2?)
	local goal = cashTarget
	if not goal or not isShown(goal) or calm() or lowGraphics() then
		return
	end
	local screen = effectsScreen()
	local start = from or screen.AbsoluteSize / 2
	local finish_ = goal.AbsolutePosition - screen.AbsolutePosition + goal.AbsoluteSize / 2
	for index = 1, 9 do
		local coin = coins[index]
		if not coin then
			coin = UIKit.icon("coins", { AnchorPoint = CENTER, Size = UDim2.fromOffset(46, 46), Parent = screen })
			coins[index] = coin
		end
		coin.Position = UDim2.fromOffset(start.X, start.Y)
		coin.Visible = true
		task.delay(index * 0.03, function()
			local hop = start + Vector2.new(math.random(-110, 110), math.random(-90, 60))
			tween(coin, 0.25, { Position = UDim2.fromOffset(hop.X, hop.Y) }, Quad)
			task.wait(0.25)
			tween(coin, 0.38, { Position = UDim2.fromOffset(finish_.X, finish_.Y) }, Quad, In)
			task.wait(0.38)
			coin.Visible = false
		end)
	end
end

-- Alert badges ---------------------------------------------------------------
local alerts: { [string]: boolean } = {}
local badges: { [string]: { TextLabel } } = {}
local badgeScales: { [TextLabel]: UIScale } = {}

function UIKit.badge(parent: Instance, props: Props?): TextLabel
	local merged: Props = {
		Name = "Badge",
		AnchorPoint = CENTER,
		BackgroundColor3 = colors.danger,
		BackgroundTransparency = 0,
		Position = UDim2.new(1, -8, 0, 8),
		Rotation = 10,
		Size = UDim2.fromOffset(32, 32),
		Text = "!",
		TextSize = 24,
		Visible = false,
		ZIndex = 6,
		Parent = parent,
		corner = 16,
		stroke = 3.5,
	}
	if props then
		for key, value in props do
			merged[key] = value
		end
	end
	local badge = UIKit.label(merged)
	local scale = Instance.new("UIScale")
	scale.Parent = badge
	badgeScales[badge] = scale
	badge.Destroying:Connect(function()
		badgeScales[badge] = nil
	end)
	return badge
end

function UIKit.alertBadge(id: string, parent: Instance, props: Props?): TextLabel
	local badge = UIKit.badge(parent, props)
	badge.Visible = alerts[id] == true
	badges[id] = badges[id] or {}
	table.insert(badges[id], badge)
	return badge
end

function UIKit.alert(id: string, on: boolean)
	if alerts[id] == on then
		return
	end
	alerts[id] = on
	local shown = badges[id]
	if shown then
		for _, badge in shown do
			badge.Visible = on
		end
	end
end

-- Badges hop together every couple of seconds.
task.spawn(function()
	while true do
		task.wait(2.2)
		if not calm() then
			for badge, scale in badgeScales do
				if isShown(badge) then
					scale.Scale = 1.35
					tween(scale, 0.5, { Scale = 1 }, Enum.EasingStyle.Elastic)
				end
			end
		end
	end
end)

-- Modals ---------------------------------------------------------------------
local modals: { [string]: Modal } = {}
local modalListeners: { (string?) -> () } = {}
local openId: string? = nil
local backdrop: TextButton? = nil
local blur: BlurEffect? = nil
local closeContext: InputContext? = nil

local function hideModal(id: string)
	if openId ~= id then
		modals[id].gui.Enabled = false
	end
end

local function setOpen(id: string?)
	local previous = openId
	if previous == id then
		return
	end
	openId = id
	local old = if previous then modals[previous] else nil
	local new = if id then modals[id] else nil
	-- Between tabs of one window only the page changes.
	local sameWindow = old ~= nil and new ~= nil and old.group ~= nil and old.group == new.group
	if old and previous then
		if new then
			old.gui.Enabled = false
		else
			sound("Close")
			tween(old.container, 0.14, { Position = MIDDLE + UDim2.fromOffset(0, 90) }, Quad, In).Completed:Once(
				function()
					hideModal(previous)
				end
			)
		end
	end
	if new then
		new.gui.Enabled = true
		-- The window slides and only its picture grows: scaling text makes the engine draw all of it again every frame.
		new.container.Position = MIDDLE + UDim2.fromOffset(0, if calm() then 0 elseif sameWindow then 14 else 130)
		new.pop.Scale = if calm() then 1 else 0.4
		tween(new.container, if sameWindow then 0.2 else 0.32, { Position = MIDDLE })
		tween(new.pop, 0.45, { Scale = 1 })
		if not sameWindow then
			sound("Open")
		end
	end
	if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
		GuiService.SelectedObject = if new then new.close else nil
	end
	if backdrop then
		if new and not backdrop.Visible then
			backdrop.BackgroundTransparency = 1
		end
		backdrop.Visible = new ~= nil
		tween(backdrop, 0.2, { BackgroundTransparency = 0.5 }, Quad)
	end
	if blur then
		local touch = currentLayout()
		blur.Enabled = new ~= nil and not touch and not lowGraphics()
	end
	if closeContext then
		closeContext.Enabled = id ~= nil
	end
	for _, callback in modalListeners do
		task.spawn(callback, id)
	end
end

local function buildBackdrop()
	local screen = UIKit.screen("ModalBackdrop", 10)
	screen.ScreenInsets = Enum.ScreenInsets.None
	local shade = Instance.new("TextButton")
	shade.Name = "Backdrop"
	shade.AutoButtonColor = false
	shade.BackgroundColor3 = colors.backdrop
	shade.BackgroundTransparency = 0.5
	shade.Modal = true
	shade.Selectable = false
	shade.Size = UDim2.fromScale(1, 1)
	shade.Text = ""
	shade.Visible = false
	shade.Activated:Connect(UIKit.closeAll)
	shade.Parent = screen
	backdrop = shade

	local effect = Instance.new("BlurEffect")
	effect.Name = "MenuBlur"
	effect.Size = 12
	effect.Enabled = false
	effect.Parent = Lighting
	blur = effect

	local context = Instance.new("InputContext")
	context.Name = "ModalInput"
	context.Priority = 3000
	context.Sink = true
	context.Enabled = false
	local action = Instance.new("InputAction")
	action.Name = "CloseModal"
	action.Type = Enum.InputActionType.Bool
	action.Pressed:Connect(UIKit.closeAll)
	action.Parent = context
	local binding = Instance.new("InputBinding")
	binding.KeyCode = Enum.KeyCode.ButtonB
	binding.Parent = action
	context.Parent = ReplicatedStorage
	closeContext = context
end

-- The buttons beside the window that lead to the other menus of its group.
local function buildTabs(id: string, container: Frame): (tab: number, small: boolean) -> ()
	local tabs: { TextButton } = {}
	local current = 0
	local group = Skin.menus[id].group
	for _, other in Skin.menuOrder do
		local menu = Skin.menus[other]
		if not group or menu.group ~= group then
			continue
		end
		local active = other == id
		if active then
			current = #tabs + 1
		end
		local button = UIKit.tileButton(
			{
				Name = `Tab{other}`,
				AnchorPoint = CENTER,
				BackgroundColor3 = if active then menu.color else colors.panelLight,
				ZIndex = if active then 5 else 0,
				Parent = container,
				strokeColor = if active then colors.bone else nil,
			},
			menu.icon,
			menu.label,
			function()
				UIKit.openModal(other)
			end
		)
		if not active then
			UIKit.alertBadge(other, button, { Position = UDim2.fromOffset(6, 6), Size = UDim2.fromOffset(28, 28) })
		end
		table.insert(tabs, button)
	end
	return function(tab, small)
		for index, button in tabs do
			local top = if small then 40 else 100
			button.Size = UDim2.fromOffset(tab, tab)
			local x = -tab / 2 + (if index == current then 6 else -8)
			button.Position = UDim2.fromOffset(x, top + (index - 0.5) * (tab + (if small then 6 else 12)))
		end
	end
end

function UIKit.modal(id: string, title: string): (Frame, ScrollingFrame)
	local existing = modals[id]
	if existing then
		return existing.container, existing.content
	end
	if not backdrop then
		buildBackdrop()
	end
	local menu = Skin.menus[id]
	local gui = UIKit.screen(`Menu{id}`, 11)
	gui.Enabled = false

	local root = UIKit.frame({ Name = "Root", BackgroundTransparency = 1, Parent = gui, corner = 0 })
	root.Size = UDim2.fromScale(1, 1)
	local fit = Instance.new("UIScale")
	fit.Name = "Fit"
	fit.Parent = root
	local container = UIKit.frame({
		Name = id,
		AnchorPoint = CENTER,
		BackgroundTransparency = 1,
		Position = MIDDLE,
		Parent = root,
		corner = 0,
	})

	-- A block of dirt with grass on top, dug out in the middle.
	local body = UIKit.frame({
		Name = "Body",
		Active = true,
		Size = UDim2.fromScale(1, 1),
		Parent = container,
		corner = 24,
		stroke = 6,
	})
	UIKit.shade(body, colors.panelLight, colors.panel)
	UIKit.texture("studs", 44, { ImageTransparency = 0.82, Parent = body, corner = 24 })
	local pit = UIKit.frame({
		Name = "Pit",
		BackgroundColor3 = colors.panelInner,
		Parent = container,
		corner = 16,
		stroke = 4,
		ZIndex = 2,
	})
	UIKit.texture(
		"pattern",
		170,
		{ ImageColor3 = colors.panelLight, ImageTransparency = 0.72, Parent = pit, corner = 16 }
	)

	local header = UIKit.frame({
		Name = "Header",
		Parent = container,
		corner = 22,
		stroke = 4,
		ZIndex = 3,
	})
	UIKit.shade(header, UIKit.lighter(menu.color, 0.22), UIKit.darker(menu.color, 0.16))
	UIKit.texture("studs", 44, { ImageTransparency = 0.8, Parent = header, corner = 22 })
	UIKit.gloss(header, 22, 0.3)
	local headerCorner = header:FindFirstChildOfClass("UICorner") :: UICorner
	headerCorner.BottomLeftRadius = UDim.new(0, 6)
	headerCorner.BottomRightRadius = UDim.new(0, 6)
	local grass = UIKit.texture("grass", 1, { Name = "Grass", Parent = container, ZIndex = 4 })
	local picture = UIKit.icon(
		menu.icon,
		{ Name = "Picture", AnchorPoint = CENTER, Rotation = -10, Parent = container, ZIndex = 6 }
	)
	local pop = Instance.new("UIScale")
	pop.Name = "Pop"
	pop.Parent = picture
	local titleLabel = UIKit.label({
		Name = "Title",
		FontFace = Skin.fonts.title,
		Text = string.upper(title),
		TextSize = 50,
		TextXAlignment = Enum.TextXAlignment.Left,
		ZIndex = 5,
		Parent = container,
		textStroke = 4.5,
	})
	local close = UIKit.button({
		Name = "Close",
		AnchorPoint = CENTER,
		BackgroundColor3 = colors.danger,
		ZIndex = 7,
		Parent = container,
		stroke = 5,
	}, UIKit.closeAll)
	UIKit.icon("cross", {
		AnchorPoint = CENTER,
		Position = MIDDLE,
		Size = UDim2.fromScale(0.74, 0.74),
		Parent = close:FindFirstChild("Face"),
	})

	-- How much the player has to spend, in the menus that sell something.
	local wallet = UIKit.frame({
		Name = "Wallet",
		AnchorPoint = Vector2.new(1, 0.5),
		BackgroundColor3 = colors.xpTrack,
		Visible = menu.group == "shop" or menu.group == "dino",
		ZIndex = 5,
		Parent = container,
		corner = 24,
	})
	UIKit.icon("cash", {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 10, 0.5, 0),
		Size = UDim2.fromScale(1.35, 1.35),
		SizeConstraint = Enum.SizeConstraint.RelativeYY,
		Parent = wallet,
	})
	local amount = UIKit.label({
		Position = UDim2.fromOffset(34, 3),
		Size = UDim2.new(1, -44, 1, -6),
		TextColor3 = colors.cash,
		TextSize = 28,
		Parent = wallet,
	})
	local setAmount = UIKit.counter(Format.cash, function(text)
		amount.Text = text
	end)
	ClientState.observe("cash", function(value)
		if gui.Enabled then
			setAmount(value)
		end
	end)
	gui:GetPropertyChangedSignal("Enabled"):Connect(function()
		setAmount(ClientState.get("cash") or 0)
	end)

	local content = Instance.new("ScrollingFrame")
	content.Name = "Content"
	content.AutomaticCanvasSize = Enum.AutomaticSize.Y
	content.BackgroundTransparency = 1
	content.BorderSizePixel = 0
	content.CanvasSize = UDim2.new()
	content.ScrollBarImageColor3 = colors.bone
	content.ScrollBarThickness = SCROLLBAR
	content.ScrollingDirection = Enum.ScrollingDirection.Y
	content.Selectable = false
	content.Size = UDim2.new(1, 0, 1, -8)
	content.Position = UDim2.fromOffset(0, 4)
	content.VerticalScrollBarInset = Enum.ScrollBarInset.Always
	local padding = Instance.new("UIPadding")
	padding.PaddingTop, padding.PaddingBottom = UDim.new(0, PADDING), UDim.new(0, PADDING)
	padding.PaddingLeft, padding.PaddingRight = UDim.new(0, PADDING), UDim.new(0, PADDING)
	padding.Parent = content
	content.Parent = pit

	local sticker = UIKit.icon("bone", {
		Name = "Sticker",
		AnchorPoint = CENTER,
		Position = UDim2.new(1, -4, 1, -8),
		Size = UDim2.fromOffset(92, 92),
		ZIndex = 6,
		Parent = container,
	})
	local gem = UIKit.icon("amber", {
		Name = "Sticker",
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 2, 1, -4),
		Rotation = -14,
		Size = UDim2.fromOffset(66, 66),
		ZIndex = 6,
		Parent = container,
	})
	local placeTabs = buildTabs(id, container)

	UIKit.onLayout(function()
		local window = windowLayout()
		local small = window.small
		local bar = if small then 50 else 76
		local art = if small then 78 else 128
		fit.Scale = window.scale
		root.Size = UDim2.fromScale(1 / window.scale, 1 / window.scale)
		root.Position =
			UDim2.fromOffset(if menu.group then window.tab * window.scale / 2 else 0, if small then 8 else 14)
		container.Size = UDim2.fromOffset(window.width, window.height)
		header.Size = UDim2.new(1, 0, 0, bar)
		grass.Position = UDim2.fromOffset(-7, if small then -13 else -20)
		grass.Size = UDim2.new(1, 14, 0, if small then 28 else 40)
		grass.TileSize = UDim2.new(0, if small then 163 else 233, 1, 0)
		picture.Position = UDim2.fromOffset(if small then 30 else 44, if small then 18 else 24)
		picture.Size = UDim2.fromOffset(art, art)
		titleLabel.Position = UDim2.fromOffset(if small then 74 else 118, if small then 11 else 19)
		wallet.Visible = window.width >= 450 and (menu.group == "shop" or menu.group == "dino")
		local reserve = if wallet.Visible then (if small then 290 else 440) else (if small then 136 else 210)
		titleLabel.Size = UDim2.new(1, -reserve, 0, if small then 34 else 50)
		if id == "Guide" then
			titleLabel.TextXAlignment = Enum.TextXAlignment.Center
			titleLabel.TextColor3 = colors.bone
		end
		close.Size = UDim2.fromOffset(if small then 52 else 68, if small then 52 else 68)
		close.Position = UDim2.new(1, if small then -20 else -26, 0, if small then 22 else 32)
		wallet.Size = UDim2.fromOffset(if small then 130 else 206, if small then 32 else 44)
		wallet.Position = UDim2.new(1, if small then -56 else -82, 0, if small then 30 else 46)
		pit.Position = UDim2.fromOffset(MARGIN, bar + (if small then 8 else 12))
		pit.Size = UDim2.new(1, -2 * MARGIN, 1, -bar - (if small then 16 else 24))
		sticker.Visible, gem.Visible = not small, not small
		placeTabs(window.tab, small)
	end)
	modals[id] = { gui = gui, container = container, content = content, pop = pop, close = close, group = menu.group }
	return container, content
end

function UIKit.openModal(id: string)
	if modals[id] then
		setOpen(id)
	else
		warn(`[UIKit] no modal named {id}`)
	end
end

function UIKit.toggleModal(id: string)
	if openId == id then
		setOpen(nil)
	else
		UIKit.openModal(id)
	end
end

function UIKit.closeAll()
	setOpen(nil)
end

function UIKit.isOpen(id: string): boolean
	return openId == id
end

function UIKit.onModalChanged(callback: (openId: string?) -> ())
	table.insert(modalListeners, callback)
end

-- Turns the "press E" prompts off while something covers them. Each reason holds them on its own.
local promptHolds: { [string]: true? } = {}
function UIKit.holdPrompts(reason: string, hold: boolean)
	promptHolds[reason] = if hold then true else nil
	ProximityPromptService.Enabled = next(promptHolds) == nil
end

-- Toasts ---------------------------------------------------------------------
local KINDS: { [string]: { color: Color3, icon: string, tint: Color3? } } = {
	info = { color = colors.info, icon = "info" },
	good = { color = colors.success, icon = "check" },
	bad = { color = colors.danger, icon = "cross", tint = Color3.fromHex("#FF6A72") },
	warning = { color = colors.warning, icon = "warning" },
}
local MAX_TOASTS = 3
local TOAST_TEXT = 24
type Toast = { text: string, slot: Frame, scale: UIScale, count: TextLabel, times: number, token: number }
local toastQueue: { { text: string, kind: string } } = {}
local activeToasts: { Toast } = {}
local toastOrder = 0
local toastStack: Frame? = nil
local pumpToasts: () -> ()

local function getStack(): Frame
	if toastStack then
		return toastStack
	end
	local stack = UIKit.frame({
		Name = "Stack",
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(720, 230),
		Parent = UIKit.screen("Toasts", 20),
		corner = 0,
	})
	local list = Instance.new("UIListLayout")
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = stack
	local scale = Instance.new("UIScale")
	scale.Parent = stack
	-- Above the hotbar, or along the top while a menu is open, whose buttons would be covered.
	local function layout()
		local touch, viewport = currentLayout()
		local atTop = openId ~= nil
		scale.Scale = if touch then 0.62 else UIKit.hudScale(viewport)
		stack.AnchorPoint = Vector2.new(0.5, if atTop then 0 else 1)
		stack.Position = if atTop
			then UDim2.new(0.5, 0, 0, 2)
			else UDim2.new(0.5, 0, 1, if touch then -84 else -170 * scale.Scale)
		list.VerticalAlignment = if atTop then Enum.VerticalAlignment.Top else Enum.VerticalAlignment.Bottom
	end
	UIKit.onLayout(layout)
	UIKit.onModalChanged(layout)
	toastStack = stack
	layout()
	return stack
end

-- Restarts the time a toast stays up.
local function holdToast(toast: Toast)
	toast.token += 1
	local token = toast.token
	task.delay(2.6, function()
		if toast.token ~= token then
			return
		end
		table.remove(activeToasts, table.find(activeToasts, toast))
		tween(toast.scale, 0.18, { Scale = 0 }, Back, In)
		task.wait(0.18)
		toast.slot:Destroy()
		pumpToasts()
	end)
end

local function showToast(text: string, kindName: string)
	local kind = KINDS[kindName] or KINDS.info
	toastOrder += 1
	local slot = UIKit.frame({
		BackgroundTransparency = 1,
		LayoutOrder = toastOrder,
		Size = UDim2.new(1, 0, 0, 74),
		Parent = getStack(),
		corner = 0,
	})
	-- Long messages take two lines.
	local measured = TextService:GetTextSize(text, TOAST_TEXT, Enum.Font.FredokaOne, Vector2.new(math.huge, 100)).X
	local long = measured > 540
	local width = if long then math.min(measured * 0.6 + 40, 600) else measured + 24
	local card = UIKit.frame({
		AnchorPoint = CENTER,
		Position = MIDDLE,
		Size = UDim2.fromOffset(width + 88, if long then 66 else 54),
		Parent = slot,
		corner = 27,
		stroke = 4,
	})
	UIKit.shade(card, UIKit.lighter(kind.color, 0.12), UIKit.darker(kind.color, 0.2))
	UIKit.icon(kind.icon, {
		AnchorPoint = CENTER,
		ImageColor3 = kind.tint or WHITE,
		Position = UDim2.new(0, 22, 0.5, 0),
		Rotation = -8,
		Size = UDim2.fromOffset(70, 70),
		Parent = card,
		ZIndex = 2,
	})
	UIKit.label({
		Position = UDim2.fromOffset(62, 2),
		Size = UDim2.new(1, -86, 1, -4),
		Text = text,
		TextSize = TOAST_TEXT,
		TextWrapped = long,
		Parent = card,
		textStroke = 3,
	})
	local count =
		UIKit.badge(slot, { Position = UDim2.new(0.5, 0, 0, 6), Rotation = 6, Size = UDim2.fromOffset(46, 28) })
	local scale = Instance.new("UIScale")
	scale.Scale = if calm() then 1 else 0.4
	scale.Parent = card
	tween(scale, 0.28, { Scale = 1 })
	local toast: Toast = { text = text, slot = slot, scale = scale, count = count, times = 1, token = 0 }
	table.insert(activeToasts, toast)
	holdToast(toast)
end

function pumpToasts()
	while #activeToasts < MAX_TOASTS and #toastQueue > 0 do
		local entry = table.remove(toastQueue, 1) :: { text: string, kind: string }
		showToast(entry.text, entry.kind)
	end
end

function UIKit.toast(text: string, kind: string?)
	if kind == "good" then
		sound("Success")
	elseif kind == "bad" then
		sound("Error")
	end
	for _, toast in activeToasts do
		if toast.text == text then -- the same message again only counts up
			toast.times += 1
			toast.count.Text = `x{toast.times}`
			toast.count.Visible = true
			toast.scale.Scale = 1.12
			tween(toast.scale, 0.2, { Scale = 1 })
			holdToast(toast)
			return
		end
	end
	if #toastQueue < 6 then
		table.insert(toastQueue, { text = text, kind = kind or "info" })
		pumpToasts()
	end
end

function UIKit.invoke(remoteName: string, ...: any): Types.ActionResult
	local args = table.pack(...)
	local ok, response = pcall(function(): any
		return Remotes.func(remoteName):InvokeServer(table.unpack(args, 1, args.n))
	end)
	local result: Types.ActionResult = if ok and type(response) == "table"
		then response
		else { ok = false, message = "Something went wrong. Try again!" }
	if result.ok and PAYOUTS[remoteName] then
		sound("Cash")
		UIKit.flyCoins()
	end
	if result.message and result.message ~= "" then
		UIKit.toast(result.message, if result.ok then "good" else "bad")
	end
	return result
end

UIKit.sound = sound
UIKit.isShown = isShown

function UIKit.start()
	Remotes.event("Toast").OnClientEvent:Connect(UIKit.toast)
	-- Loaded late so AudioController may itself depend on UIKit.
	local controllers = script.Parent.Parent:WaitForChild("controllers")
	local module = controllers:WaitForChild("AudioController", 10)
	if module then
		local ok, audio = pcall(require :: any, module)
		if ok and type(audio) == "table" and type((audio :: any).play) == "function" then
			playSound = function(name: string)
				task.spawn((audio :: any).play, name)
			end
		end
	end
end

return UIKit
