--!strict
-- Full-screen parts of hatch scenes and rare moments: flash, cinema bars, darkening and the skip control.
local GuiService = game:GetService("GuiService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Client = script.Parent.Parent
local ClientState = require(Client:WaitForChild("ClientState"))
local UIKit = require(Client:WaitForChild("ui"):WaitForChild("UIKit"))

local FLASH_GAP = 0.5 -- never more than two flashes a second
local BAR_HEIGHT = 0.09

type Overlay = {
	flash: Frame,
	top: Frame,
	bottom: Frame,
	skip: TextButton,
	touch: TextButton,
	context: InputContext,
}

local ScreenFx = {}
local overlay: Overlay? = nil
local flashTween: Tween? = nil
local lastFlash = -math.huge
local darkness: ColorCorrectionEffect? = nil
local onSkip: (() -> ())? = nil
local hiddenMenus: { ScreenGui } = {}
local MENUS = { "HUD", "HudStats", "Hotbar", "DailyHint", "WorldHud", "Prompts" }

-- Menus would sit half under the cinema bars. Only the ones hidden here are shown again.
local function hideMenus(hide: boolean)
	if not hide then
		for _, menu in hiddenMenus do
			menu.Enabled = true
		end
		table.clear(hiddenMenus)
		return
	end
	local playerGui = Players.LocalPlayer:WaitForChild("PlayerGui")
	for _, name in MENUS do
		local menu = playerGui:FindFirstChild(name)
		if menu and menu:IsA("ScreenGui") and menu.Enabled then
			menu.Enabled = false
			table.insert(hiddenMenus, menu)
		end
	end
end

-- True when effects should be short, still and free of flashes.
function ScreenFx.isCalm(): boolean
	local settings = ClientState.get("settings")
	return GuiService.ReducedMotionEnabled or (settings ~= nil and settings.lowGraphics == true)
end

local function skipPressed()
	if onSkip then
		onSkip()
	end
end

local function build(): Overlay
	local gui = Instance.new("ScreenGui")
	gui.Name = "SceneOverlay"
	gui.DisplayOrder = 14 -- above the HUD, below popups
	gui.ResetOnSpawn = false
	gui.ScreenInsets = Enum.ScreenInsets.None
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	local function frame(name: string, color: Color3): Frame
		local item = Instance.new("Frame")
		item.Name = name
		item.BackgroundColor3 = color
		item.BorderSizePixel = 0
		item.Size = UDim2.fromScale(1, 0)
		item.Parent = gui
		return item
	end
	local top, bottom = frame("BarTop", Color3.new()), frame("BarBottom", Color3.new())
	bottom.AnchorPoint = Vector2.new(0, 1)
	bottom.Position = UDim2.fromScale(0, 1)
	local flash = frame("Flash", Color3.new(1, 1, 1))
	flash.Size = UDim2.fromScale(1, 1)
	flash.BackgroundTransparency = 1

	-- Touch only: a tap anywhere skips. Other devices use the bindings below and keep the screen free.
	local touch = Instance.new("TextButton")
	touch.Name = "TapToSkip"
	touch.BackgroundTransparency = 1
	touch.Selectable = false
	touch.Size = UDim2.fromScale(1, 1)
	touch.Text = ""
	touch.Visible = false
	touch.Parent = gui

	local skip = UIKit.button({
		Name = "Skip",
		AnchorPoint = Vector2.new(1, 0),
		BackgroundColor3 = UIKit.Theme.colors.panelLight,
		Position = UDim2.new(1, -24, 0.12, 0),
		Selectable = false,
		Size = UDim2.fromOffset(120, 48),
		Text = "Skip",
		TextSize = 28,
		Visible = false,
		ZIndex = 2,
		Parent = gui,
	}, skipPressed)

	local context = Instance.new("InputContext")
	context.Name = "SceneInput"
	context.Priority = 2500
	context.Enabled = false
	local action = Instance.new("InputAction")
	action.Name = "SkipScene"
	action.Type = Enum.InputActionType.Bool
	action.Pressed:Connect(skipPressed)
	for _, keyCode in { Enum.KeyCode.MouseLeftButton, Enum.KeyCode.Return, Enum.KeyCode.ButtonB } do
		local binding = Instance.new("InputBinding")
		binding.KeyCode = keyCode
		binding.Parent = action
	end
	local tap = Instance.new("InputBinding")
	tap.UIButton = touch
	tap.Parent = action
	action.Parent = context
	context.Parent = ReplicatedStorage

	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	return { flash = flash, top = top, bottom = bottom, skip = skip, touch = touch, context = context }
end

local function get(): Overlay
	local existing = overlay or build()
	overlay = existing
	return existing
end

-- strength 0 to 1. Dropped when another flash was shown a moment ago or the player asked for less motion.
function ScreenFx.flash(color: Color3, strength: number)
	local now = os.clock()
	if ScreenFx.isCalm() or now - lastFlash < FLASH_GAP then
		return
	end
	lastFlash = now
	local frame = get().flash
	if flashTween then
		flashTween:Cancel()
	end
	frame.BackgroundColor3 = color
	frame.BackgroundTransparency = 1 - math.clamp(strength, 0, 0.85)
	local tween = TweenService:Create(frame, TweenInfo.new(0.45, Enum.EasingStyle.Quad), { BackgroundTransparency = 1 })
	flashTween = tween
	tween:Play()
end

function ScreenFx.bars(shown: boolean)
	hideMenus(shown)
	local parts = get()
	local goal = { Size = UDim2.fromScale(1, if shown then BAR_HEIGHT else 0) }
	for _, bar in { parts.top, parts.bottom } do
		TweenService:Create(bar, TweenInfo.new(0.35, Enum.EasingStyle.Quad), goal):Play()
	end
end

local function newDarkness(): ColorCorrectionEffect
	local effect = Instance.new("ColorCorrectionEffect")
	effect.Name = "SceneDarkness"
	effect.Parent = Lighting
	return effect
end

-- Dims the world. amount 0 puts it back.
function ScreenFx.darken(amount: number, tint: Color3, seconds: number)
	if ScreenFx.isCalm() then
		return
	end
	if amount <= 0 and not darkness then
		return
	end
	local effect = darkness or newDarkness()
	darkness = effect
	local goal = {
		Brightness = -0.35 * amount,
		Saturation = -0.4 * amount,
		TintColor = Color3.new(1, 1, 1):Lerp(tint, amount * 0.5),
	}
	TweenService:Create(effect, TweenInfo.new(seconds, Enum.EasingStyle.Sine), goal):Play()
end

-- Calls back on click, tap, Enter or B until it is set to nil.
function ScreenFx.setSkip(callback: (() -> ())?)
	onSkip = callback
	local parts = get()
	local shown = callback ~= nil
	parts.skip.Visible = shown
	parts.touch.Visible = shown and UserInputService.PreferredInput == Enum.PreferredInput.Touch
	parts.context.Enabled = shown
end

-- Everything back to normal straight away.
function ScreenFx.clear()
	ScreenFx.setSkip(nil)
	ScreenFx.bars(false)
	if darkness then
		darkness:Destroy()
		darkness = nil
	end
end

return ScreenFx
