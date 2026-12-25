--!strict
-- Top bar (cash, strength, teleports) and the sidebar that opens every modal.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local HUD = {}

local Theme = UIKit.Theme
local colors = Theme.colors
local CENTER = Vector2.new(0.5, 0.5)
local MIDDLE = UDim2.fromScale(0.5, 0.5)
local hex = Color3.fromHex
local SIDEBAR = {
	{ id = "Shop", icon = "🛒", color = hex("#3DDC5B") },
	{ id = "Codes", icon = "🎁", color = hex("#FF5FA8") },
	{ id = "Tools", icon = "⛏️", color = hex("#FFB52E") },
	{ id = "Mounts", icon = "🐾", color = hex("#35E0D0") },
	{ id = "Index", icon = "📖", color = hex("#2FA8FF") },
	{ id = "Rebirth", icon = "🔄", color = hex("#A64DFF") },
	{ id = "Incubator", icon = "🥚", color = hex("#FF8A3D") },
	{ id = "Daily", icon = "📅", color = hex("#FF6B6B") },
	{ id = "Settings", icon = "⚙️", color = hex("#9AA3B5") },
}

local function invisible(name: string, size: UDim2, order: number, parent: Instance): Frame
	return UIKit.frame({
		Name = name,
		BackgroundTransparency = 1,
		LayoutOrder = order,
		Size = size,
		Parent = parent,
		corner = 0,
	})
end

local function icon(text: string, props: UIKit.Props): TextLabel
	props.Name = "Icon"
	props.Text = text
	props.textStroke = 0
	return UIKit.label(props)
end

-- Returns a setter that rolls the shown number towards the new value.
local function counter(parent: Frame, glyph: string, color: Color3, format: (number) -> string, order: number)
	local holder = invisible("Pill", UDim2.new(0, 276, 1, 0), order, parent)
	local pill = UIKit.frame({
		AnchorPoint = CENTER,
		Position = MIDDLE,
		Size = UDim2.fromScale(1, 1),
		Parent = holder,
		corner = 36,
		stroke = 5,
	})
	icon(glyph, {
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(0, 14, 0.5, 0),
		Size = UDim2.fromOffset(52, 52),
		TextSize = 46,
		Parent = pill,
	})
	local amount = UIKit.label({
		Name = "Amount",
		Position = UDim2.fromOffset(72, 6),
		Size = UDim2.new(1, -92, 0, 38),
		Text = format(0),
		TextColor3 = color,
		TextSize = 36,
		Parent = pill,
		textStroke = 3,
	})
	local detail = UIKit.label({
		Name = "Detail",
		Font = Theme.fonts.body,
		Position = UDim2.fromOffset(72, 44),
		Size = UDim2.new(1, -92, 0, 20),
		TextColor3 = colors.textMuted,
		TextSize = 16,
		Parent = pill,
	})
	local bounce = Instance.new("UIScale")
	bounce.Parent = pill
	local shown = Instance.new("NumberValue")
	shown.Changed:Connect(function(value: number)
		amount.Text = format(value)
	end)
	local first = true
	local function set(value: number)
		if first then
			first = false
			shown.Value = value
			amount.Text = format(value)
			return
		end
		if value > shown.Value then
			bounce.Scale = 1.08
			UIKit.tween(bounce, 0.25, { Scale = 1 })
		end
		UIKit.tween(shown, 0.4, { Value = value }, Enum.EasingStyle.Quad)
	end
	return set, detail
end

local function topButton(parent: Frame, text: string, glyph: string, color: Color3, order: number, destination: string)
	local holder = invisible(destination, UDim2.new(0, 190, 1, 0), order, parent)
	local button = UIKit.button({
		Name = "Button",
		AnchorPoint = CENTER,
		BackgroundColor3 = color,
		Position = MIDDLE,
		Size = UDim2.fromScale(1, 1),
		Parent = holder,
	}, function()
		UIKit.invoke("Teleport", destination)
	end)
	icon(glyph, {
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(0, 10, 0.46, 0),
		Size = UDim2.fromOffset(42, 42),
		TextSize = 36,
		Parent = button,
	})
	UIKit.label({
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(0, 54, 0.46, 0),
		Size = UDim2.new(1, -62, 0, 36),
		Text = text,
		TextSize = 28,
		Parent = button,
		textStroke = 3,
	})
end

local function buildTopBar(screen: ScreenGui)
	local bar = UIKit.frame({
		Name = "TopBar",
		AnchorPoint = Vector2.new(0.5, 0),
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(980, 72),
		Parent = screen,
		corner = 0,
	})
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.Padding = UDim.new(0, 16)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = bar
	local scale = Instance.new("UIScale")
	scale.Parent = bar

	topButton(bar, "BASE", "🏠", colors.base, 1, "Base")
	local setCash, income = counter(bar, "💵", colors.cash, Format.cash, 2)
	local setStrength, strengthDetail = counter(bar, "🏋️", colors.strength, function(value)
		return Format.number(math.floor(value))
	end, 3)
	topButton(bar, "DIG SITE", "⛏️", colors.dig, 4, "DigSite")
	strengthDetail.Text = "Strength"

	local function updateIncome()
		local total = 0
		for _, record in ClientState.get("dinos") or {} do
			total += GameConfig.dinoIncome(record)
		end
		total *= 1 + (ClientState.get("rebirths") or 0) * GameConfig.Rebirth.cashMultPer
		income.Text = `+${Format.number(total)}/s`
	end
	ClientState.observe("cash", setCash)
	ClientState.observe("strength", setStrength)
	ClientState.observe("dinos", updateIncome)
	ClientState.observe("rebirths", updateIncome)

	UIKit.onLayout(function(touch, viewport)
		scale.Scale = if touch then math.min(0.62, (viewport.X - 16) / 980) else UIKit.hudScale(viewport)
		bar.Position = UDim2.new(0.5, 0, 0, if touch then 4 else 8)
	end)
	return bar
end

local function sidebarButton(def: { id: string, icon: string, color: Color3 }, order: number, parent: Frame): Frame
	local cell = invisible(def.id, UDim2.fromScale(1, 1), order, parent)
	local button = UIKit.button({
		Name = "Button",
		AnchorPoint = CENTER,
		BackgroundColor3 = def.color,
		Position = MIDDLE,
		Size = UDim2.fromScale(1, 1),
		Parent = cell,
	}, function()
		UIKit.toggleModal(def.id)
	end)
	icon(def.icon, {
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, 0.05),
		Size = UDim2.fromScale(0.9, 0.56),
		TextSize = 46,
		Parent = button,
	})
	UIKit.label({
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.fromScale(0.5, 0.91),
		Size = UDim2.new(1, -4, 0.3, 0),
		Text = def.id,
		TextSize = 18,
		Parent = button,
	})
	return UIKit.frame({
		Name = "Dot",
		AnchorPoint = CENTER,
		BackgroundColor3 = colors.danger,
		Position = UDim2.new(1, -6, 0, 6),
		Size = UDim2.fromScale(0.26, 0.26),
		SizeConstraint = Enum.SizeConstraint.RelativeXX,
		Visible = false,
		ZIndex = 3,
		Parent = cell,
		corner = 13,
		stroke = 3,
	})
end

local function buildSidebar(screen: ScreenGui)
	local bar = UIKit.frame({
		Name = "Sidebar",
		BackgroundTransparency = 1,
		Parent = screen,
		corner = 0,
	})
	local grid = Instance.new("UIGridLayout")
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.FillDirectionMaxCells = 3
	grid.Parent = bar
	local scale = Instance.new("UIScale")
	scale.Parent = bar

	local dots: { [string]: Frame } = {}
	for order, def in SIDEBAR do
		dots[def.id] = sidebarButton(def, order, bar)
	end

	local function updateDots()
		local egg = GameConfig.Eggs[ClientState.get("eggTier") or 1]
		local rebirths = ClientState.get("rebirths") or 0
		dots.Daily.Visible = (ClientState.get("dailyLastDay") or 0) < os.time() // 86400
		dots.Rebirth.Visible = (ClientState.get("cash") or 0) >= GameConfig.rebirthCost(rebirths)
		dots.Incubator.Visible = #(ClientState.get("stash") or {}) > 0
			or (egg ~= nil and (ClientState.get("eggXp") or 0) >= egg.xpRequired)
	end
	for _, key in { "dailyLastDay", "cash", "rebirths", "stash", "eggXp", "eggTier" } do
		ClientState.observe(key, updateDots)
	end

	UIKit.onLayout(function(touch, viewport)
		-- Desktop: 2 columns beside the play area. Touch: 3x3 above the joystick.
		grid.FillDirectionMaxCells = if touch then 3 else 2
		grid.CellSize = if touch then UDim2.fromOffset(48, 48) else UDim2.fromOffset(92, 84)
		grid.CellPadding = if touch then UDim2.fromOffset(6, 6) else UDim2.fromOffset(12, 12)
		bar.Size = if touch then UDim2.fromOffset(156, 156) else UDim2.fromOffset(196, 468)
		bar.AnchorPoint = if touch then Vector2.zero else Vector2.new(0, 0.5)
		bar.Position = if touch then UDim2.fromOffset(8, 56) else UDim2.new(0, 16, 0.5, 0)
		scale.Scale = if touch then 1 else UIKit.hudScale(viewport)
	end)
	return bar
end

function HUD.start()
	local screen = UIKit.screen("HUD", 1)
	buildTopBar(screen)
	buildSidebar(screen)

	-- Phones have no room for the HUD behind a modal.
	local touchLayout, modalOpen = false, false
	local function updateVisible()
		screen.Enabled = not (touchLayout and modalOpen)
	end
	UIKit.onLayout(function(touch)
		touchLayout = touch
		updateVisible()
	end)
	UIKit.onModalChanged(function(openId)
		modalOpen = openId ~= nil
		updateVisible()
	end)
end

return HUD
