--!strict
--[[ Shared UI toolkit. Usable as soon as it is required; start() only hooks up the Toast remote and click sound.

Props are ordinary instance properties (Parent is applied last) plus these optional extras:
  corner = radius px, stroke = border px (0 for none), strokeColor = Color3, textStroke = text outline px (default 2, or 0
  when TextColor3 is colors.textDark),
  padding = left/right px (buttons with Text only).
  Text is scaled to fit its box; TextSize is the MAXIMUM size. With AutomaticSize set, TextSize is the exact size.

UIKit.Theme                                  .colors .fonts .rarity .rarityText .mutation .mutationText (see below)
UIKit.screen(name, displayOrder?)            ScreenGui in the safe area; the same name returns the same gui
UIKit.frame(props) / label(props)            Frame / TextLabel (transparent background)
UIKit.button(props, onClick)                 TextButton with press/hover bounce; ignores clicks while onClick is yielding.
                                             Set .Text and .BackgroundColor3 freely afterwards. It scales from its AnchorPoint.
UIKit.setEnabled(button, enabled)            grey out / restore a button (set colours while it is enabled)
UIKit.modal(id, title)                       (container Frame, content ScrollingFrame). Hidden until opened. Content has 16px
                                             padding, automatic Y canvas and NO layout: add your own UIListLayout/UIGridLayout.
UIKit.toggleModal(id) / openModal(id) / closeAll() / isOpen(id)
UIKit.onModalChanged(cb: (openId: string?) -> ())      runs on every open and close
UIKit.toast(text, kind)                      kind: "info" | "good" | "bad" | "warning"
UIKit.invoke(remoteName, ...)                ActionResult; never throws, toasts result.message. Yields.
UIKit.onLayout(cb: (touch: boolean, viewport: Vector2) -> ())   runs now and on device/viewport change
UIKit.hudScale(viewport)                     desktop UIScale for a HUD root
UIKit.tween(instance, seconds, goals, style?, direction?): Tween
Child names: "Border" (UIStroke), "TextStroke" (UIStroke), "Bounce" (a button's UIScale). ]]
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))
local Types = require(Shared:WaitForChild("Types"))

export type Props = { [string]: any }
type Modal = { container: Frame, content: ScrollingFrame, scale: UIScale, close: TextButton }

local hex = Color3.fromHex
local Theme = {
	colors = {
		outline = hex("#1B1430"),
		text = hex("#FFFFFF"),
		textDark = hex("#1B1430"),
		textMuted = hex("#C9C2E6"),
		panel = hex("#3B2E6E"),
		panelInner = hex("#2A2052"),
		panelLight = hex("#5A48A0"),
		slotEmpty = hex("#4A3D80"),
		backdrop = hex("#0E0A1C"),
		cash = hex("#3DDC5B"),
		strength = hex("#FF6B3D"),
		base = hex("#2FA8FF"),
		dig = hex("#FFB52E"),
		success = hex("#3DDC5B"),
		danger = hex("#FF3B4E"),
		warning = hex("#FFD23F"),
		info = hex("#2FA8FF"),
		disabled = hex("#8A84A3"),
		xpTrack = hex("#1F173F"),
		xpFill = hex("#35E0D0"),
	},
	fonts = { heading = Enum.Font.FredokaOne, body = Enum.Font.GothamBold },
	rarity = {
		Common = hex("#B8C0CC"),
		Uncommon = hex("#4CD964"),
		Rare = hex("#2F9BFF"),
		Epic = hex("#A64DFF"),
		Legendary = hex("#FFB300"),
		Mythic = hex("#FF3D7F"),
		Secret = hex("#2B2B38"),
		Celestial = hex("#7DF9FF"),
	} :: { [string]: Color3 },
	-- Missing entries: white for rarityText, colors.textDark for mutationText
	rarityText = {
		Common = hex("#1B1430"),
		Uncommon = hex("#1B1430"),
		Legendary = hex("#1B1430"),
		Celestial = hex("#1B1430"),
	} :: { [string]: Color3 },
	mutation = {
		Normal = hex("#D9D4EC"),
		Gold = hex("#FFD700"),
		Diamond = hex("#8CEBFF"),
		Magma = hex("#FF5A1F"),
		Frozen = hex("#5CB8FF"),
		Void = hex("#5B1FA6"),
		Astral = hex("#FF7BEA"),
		Divine = hex("#FFF3B0"),
		Galaxy = hex("#4B3BFF"),
	} :: { [string]: Color3 },
	mutationText = { Magma = hex("#FFFFFF"), Void = hex("#FFFFFF"), Galaxy = hex("#FFFFFF") } :: { [string]: Color3 },
}
local colors = Theme.colors
local EXTRAS = { Parent = true, corner = true, stroke = true, strokeColor = true, textStroke = true, padding = true }

local UIKit = { Theme = Theme }

function UIKit.tween(
	instance: Instance,
	seconds: number,
	goals: Props,
	style: Enum.EasingStyle?,
	direction: Enum.EasingDirection?
): Tween
	local info = TweenInfo.new(seconds, style or Enum.EasingStyle.Back, direction or Enum.EasingDirection.Out)
	local tween = TweenService:Create(instance, info, goals)
	tween:Play()
	return tween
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

function UIKit.hudScale(viewport: Vector2): number
	return math.clamp(math.min(viewport.X / 1920, viewport.Y / 1080), 0.6, 1.25)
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

local function finish(gui: GuiObject, props: Props, corner: number, stroke: number)
	local target = gui :: any
	for key, value in props do
		if not EXTRAS[key] then
			target[key] = value
		end
	end
	local radius: number = props.corner or corner
	if radius > 0 then
		local uiCorner = Instance.new("UICorner")
		uiCorner.CornerRadius = UDim.new(0, radius)
		uiCorner.Parent = gui
	end
	addStroke(gui, "Border", props.stroke or stroke, props.strokeColor, Enum.ApplyStrokeMode.Border)
	if gui:IsA("TextLabel") or gui:IsA("TextButton") then
		if gui.AutomaticSize == Enum.AutomaticSize.None then
			local limit = Instance.new("UITextSizeConstraint")
			limit.MaxTextSize = target.TextSize
			limit.MinTextSize = math.min(8, target.TextSize)
			limit.Parent = gui
			target.TextScaled = true
		end
		local outline = if target.TextColor3 == colors.textDark then 0 else 2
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
	label.Font = Theme.fonts.heading
	label.TextColor3 = colors.text
	label.TextSize = 20
	label.Text = ""
	finish(label, props, 0, 0)
	return label
end

local playSound: ((name: string) -> ())? = nil
local PAYOUTS = { SellItem = true, SellDino = true, ClaimDaily = true }

function UIKit.button(props: Props, onClick: () -> ()): TextButton
	local button = Instance.new("TextButton")
	button.AutoButtonColor = false
	button.BackgroundColor3 = colors.success
	button.BorderSizePixel = 0
	button.Size = UDim2.fromOffset(180, 56)
	button.Font = Theme.fonts.heading
	button.TextColor3 = colors.text
	button.TextSize = 24
	button.Text = ""
	finish(button, props, 16, 4)
	if button.Text ~= "" then
		local padding = Instance.new("UIPadding")
		padding.PaddingLeft = UDim.new(0, props.padding or 8)
		padding.PaddingRight = UDim.new(0, props.padding or 8)
		padding.Parent = button
	end
	-- Shading multiplies the background colour; the hard step near the bottom reads as a chunky lip.
	local shade = Instance.new("UIGradient")
	shade.Rotation = 90
	shade.Color = ColorSequence.new({
		ColorSequenceKeypoint.new(0, Color3.new(1, 1, 1)),
		ColorSequenceKeypoint.new(0.89, Color3.new(0.84, 0.84, 0.84)),
		ColorSequenceKeypoint.new(0.9, Color3.new(0.58, 0.58, 0.58)),
		ColorSequenceKeypoint.new(1, Color3.new(0.58, 0.58, 0.58)),
	})
	shade.Parent = button

	local scale = Instance.new("UIScale")
	scale.Name = "Bounce"
	scale.Parent = button
	local hovering, busy = false, false
	local function rest()
		UIKit.tween(scale, 0.12, { Scale = if hovering then 1.06 else 1 })
	end
	local function hover(on: boolean): () -> ()
		return function()
			hovering = on
			rest()
		end
	end
	button.MouseEnter:Connect(hover(true))
	button.MouseLeave:Connect(hover(false))
	button.SelectionGained:Connect(hover(true))
	button.SelectionLost:Connect(hover(false))
	button.MouseButton1Down:Connect(function()
		UIKit.tween(scale, 0.08, { Scale = 0.94 })
	end)
	button.MouseButton1Up:Connect(rest)
	button.Activated:Connect(function()
		if UserInputService.PreferredInput == Enum.PreferredInput.Touch then
			hovering = false -- a finger never sends a reliable MouseLeave
			rest()
		end
		if busy then
			return
		end
		busy = true
		if playSound then
			playSound("Click")
		end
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

-- Modals ---------------------------------------------------------------------
local modals: { [string]: Modal } = {}
local modalListeners: { (string?) -> () } = {}
local openId: string? = nil
local backdrop: TextButton? = nil
local closeContext: InputContext? = nil

local function setOpen(id: string?)
	local previous = openId
	if previous == id then
		return
	end
	openId = id
	if previous then
		local old = modals[previous]
		if id then
			old.container.Visible = false
		else
			local tween = UIKit.tween(old.scale, 0.15, { Scale = 0.7 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
			tween.Completed:Once(function()
				if openId ~= previous then
					old.container.Visible = false
				end
			end)
		end
	end
	if id then
		local modal = modals[id]
		modal.container.Visible = true
		modal.scale.Scale = 0.7
		UIKit.tween(modal.scale, 0.25, { Scale = 1 })
	end
	if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
		GuiService.SelectedObject = if id then modals[id].close else nil
	end
	if backdrop then
		backdrop.Visible = id ~= nil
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
	shade.BackgroundTransparency = 0.45
	shade.Modal = true
	shade.Selectable = false
	shade.Size = UDim2.fromScale(1, 1)
	shade.Text = ""
	shade.Visible = false
	shade.Activated:Connect(UIKit.closeAll)
	shade.Parent = screen
	backdrop = shade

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

function UIKit.modal(id: string, title: string): (Frame, ScrollingFrame)
	local existing = modals[id]
	if existing then
		return existing.container, existing.content
	end
	if not backdrop then
		buildBackdrop()
	end
	local container = UIKit.frame({
		Name = id,
		Active = true,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(0.9, 0.94),
		Visible = false,
		corner = 24,
		stroke = 6,
	})
	local limit = Instance.new("UISizeConstraint")
	limit.MaxSize = Vector2.new(1040, 700)
	limit.Parent = container
	local scale = Instance.new("UIScale")
	scale.Parent = container
	local header = UIKit.frame({
		Name = "Header",
		BackgroundColor3 = colors.panelLight,
		Parent = container,
		corner = 24,
		stroke = 0,
	})
	local titleLabel = UIKit.label({
		Name = "Title",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, 0),
		Text = string.upper(title),
		TextSize = 40,
		Parent = header,
		textStroke = 4,
	})
	local close = UIKit.button({
		Name = "Close",
		AnchorPoint = Vector2.new(0.5, 0.5),
		BackgroundColor3 = colors.danger,
		Text = "X",
		TextSize = 34,
		Parent = header,
		textStroke = 3,
	}, UIKit.closeAll)
	local content = Instance.new("ScrollingFrame")
	content.Name = "Content"
	content.AnchorPoint = Vector2.new(0.5, 0)
	content.AutomaticCanvasSize = Enum.AutomaticSize.Y
	content.BackgroundColor3 = colors.panelInner
	content.BorderSizePixel = 0
	content.CanvasSize = UDim2.new()
	content.ScrollBarImageColor3 = colors.textMuted
	content.ScrollBarThickness = 12
	content.ScrollingDirection = Enum.ScrollingDirection.Y
	content.VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0, 18)
	corner.Parent = content
	local padding = Instance.new("UIPadding")
	padding.PaddingTop, padding.PaddingBottom = UDim.new(0, 16), UDim.new(0, 16)
	padding.PaddingLeft, padding.PaddingRight = UDim.new(0, 16), UDim.new(0, 16)
	padding.Parent = content
	content.Parent = container

	UIKit.onLayout(function(touch, viewport)
		local small = touch or viewport.Y < 600
		local height = if small then 48 else 76
		local closeSize = if small then 44 else 60
		header.Size = UDim2.new(1, 0, 0, height)
		titleLabel.Size = UDim2.new(1, -2 * height - 20, 0.8, 0)
		titleLabel.Position = UDim2.fromScale(0.5, 0.1)
		close.Size = UDim2.fromOffset(closeSize, closeSize)
		close.Position = UDim2.new(1, -closeSize / 2 - 8, 0.5, 0)
		content.Position = UDim2.new(0.5, 0, 0, height + 10)
		content.Size = UDim2.new(1, if small then -20 else -48, 1, -height - (if small then 20 else 34))
	end)
	container.Parent = UIKit.screen("Modals", 11)
	modals[id] = { container = container, content = content, scale = scale, close = close }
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

-- Toasts ---------------------------------------------------------------------
local KINDS: { [string]: { color: Color3, glyph: string } } = {
	info = { color = colors.info, glyph = "i" },
	good = { color = colors.success, glyph = "✓" },
	bad = { color = colors.danger, glyph = "X" },
	warning = { color = colors.warning, glyph = "!" },
}
local toastQueue: { { text: string, kind: string } } = {}
local activeToasts = 0
local toastOrder = 0
local toastStack: Frame? = nil
local lastToastText, lastToastAt = "", 0

local function getStack(): Frame
	if toastStack then
		return toastStack
	end
	local stack = UIKit.frame({
		Name = "Stack",
		AnchorPoint = Vector2.new(0.5, 1),
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(460, 210),
		Parent = UIKit.screen("Toasts", 20),
		corner = 0,
	})
	local list = Instance.new("UIListLayout")
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.VerticalAlignment = Enum.VerticalAlignment.Bottom
	list.Parent = stack
	local scale = Instance.new("UIScale")
	scale.Parent = stack
	UIKit.onLayout(function(touch, viewport)
		scale.Scale = if touch then 0.62 else UIKit.hudScale(viewport)
		stack.Position = UDim2.new(0.5, 0, 1, if touch then -80 else -144 * scale.Scale)
	end)
	toastStack = stack
	return stack
end

local function pumpToasts()
	if activeToasts >= 3 or #toastQueue == 0 then
		return
	end
	local entry = table.remove(toastQueue, 1) :: { text: string, kind: string }
	local kind = KINDS[entry.kind] or KINDS.info
	activeToasts += 1
	toastOrder += 1
	local slot = UIKit.frame({
		BackgroundTransparency = 1,
		LayoutOrder = toastOrder,
		Size = UDim2.new(1, 0, 0, 72),
		Parent = getStack(),
		corner = 0,
	})
	local card = UIKit.frame({
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, 0, 0.5, 40),
		Size = UDim2.fromOffset(460, 64),
		Parent = slot,
		corner = 16,
	})
	UIKit.label({
		AnchorPoint = Vector2.new(0, 0.5),
		BackgroundColor3 = kind.color,
		BackgroundTransparency = 0,
		Position = UDim2.new(0, 10, 0.5, 0),
		Size = UDim2.fromOffset(44, 44),
		Text = kind.glyph,
		TextSize = 30,
		Parent = card,
		corner = 12,
	})
	UIKit.label({
		AnchorPoint = Vector2.new(0, 0.5),
		Font = Theme.fonts.body,
		Position = UDim2.new(0, 68, 0.5, 0),
		Size = UDim2.new(1, -84, 1, -12),
		Text = entry.text,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = card,
	})
	local scale = Instance.new("UIScale")
	scale.Scale = 0.6
	scale.Parent = card
	UIKit.tween(scale, 0.2, { Scale = 1 })
	UIKit.tween(card, 0.2, { Position = UDim2.fromScale(0.5, 0.5) })
	task.delay(3, function()
		UIKit.tween(scale, 0.2, { Scale = 0 }, Enum.EasingStyle.Back, Enum.EasingDirection.In)
		task.wait(0.2)
		slot:Destroy()
		activeToasts -= 1
		pumpToasts()
	end)
	pumpToasts()
end

function UIKit.toast(text: string, kind: string?)
	local repeated = text == lastToastText and os.clock() - lastToastAt < 1.5
	if repeated or #toastQueue >= 8 then
		return
	end
	lastToastText, lastToastAt = text, os.clock()
	if playSound and kind == "good" then
		playSound("Success")
	elseif playSound and kind == "bad" then
		playSound("Error")
	end
	table.insert(toastQueue, { text = text, kind = kind or "info" })
	pumpToasts()
end

function UIKit.invoke(remoteName: string, ...: any): Types.ActionResult
	local args = table.pack(...)
	local ok, response = pcall(function(): any
		return Remotes.func(remoteName):InvokeServer(table.unpack(args, 1, args.n))
	end)
	local result: Types.ActionResult = if ok and type(response) == "table"
		then response
		else { ok = false, message = "Something went wrong. Try again!" }
	if result.ok and PAYOUTS[remoteName] and playSound then
		playSound("Cash")
	end
	if result.message and result.message ~= "" then
		UIKit.toast(result.message, if result.ok then "good" else "bad")
	end
	return result
end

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
