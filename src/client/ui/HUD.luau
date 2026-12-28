--!strict
-- Menu tiles, teleports, cash, strength and the next goal. What changes every second sits in its own ScreenGui, so the
-- tiles are not redrawn with it.
local player = game:GetService("Players").LocalPlayer
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local HUD = {}

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)
local MIDDLE = UDim2.fromScale(0.5, 0.5)

type Goal = { icon: string, title: string, cost: number, menu: string }

local function group(name: string, size: UDim2, parent: Instance): (Frame, UIScale)
	local frame = UIKit.frame({ Name = name, BackgroundTransparency = 1, Size = size, Parent = parent, corner = 0 })
	local scale = Instance.new("UIScale")
	scale.Parent = frame
	return frame, scale
end

-- Tiles ----------------------------------------------------------------------
local function buildTiles(screen: ScreenGui)
	local bar, scale = group("Sidebar", UDim2.new(), screen)
	local grid = Instance.new("UIGridLayout")
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.Parent = bar
	for order, id in { "Tools", "Incubator", "Daily", "Guide" } do
		local menu = Skin.menus[id]
		-- The grid sizes the cell; the button inside stays free to scale.
		local cell =
			UIKit.frame({ Name = id, BackgroundTransparency = 1, LayoutOrder = order, Parent = bar, corner = 0 })
		UIKit.tileButton(
			{
				Name = "Button",
				AnchorPoint = CENTER,
				BackgroundColor3 = menu.color,
				Position = MIDDLE,
				Size = UDim2.fromScale(1, 1),
				Parent = cell,
				corner = 18,
			},
			menu.icon,
			menu.label,
			function()
				UIKit.toggleModal(id)
			end
		)
		UIKit.alertBadge(id, cell)
	end

	UIKit.onLayout(function(touch, viewport)
		grid.FillDirectionMaxCells = 2
		grid.CellSize = UDim2.fromOffset(92, 92)
		grid.CellPadding = UDim2.fromOffset(14, 16)
		bar.Size = UDim2.fromOffset(198, 200)
		bar.AnchorPoint = if touch then Vector2.zero else Vector2.new(0, 0.5)
		bar.Position = if touch
			then UDim2.fromOffset(10, if viewport.X < 540 then 112 else 60)
			else UDim2.new(0, 22, 0.5, -30)
		scale.Scale = if touch then math.clamp(viewport.Y / 670, 0.5, 0.78) else UIKit.hudScale(viewport)
	end)
end

local function updateAlerts()
	local egg = GameConfig.Eggs[ClientState.get("eggTier") or 1]
	local rebirths = ClientState.get("rebirths") or 0
	local cash: number = ClientState.get("cash") or 0
	UIKit.alert("Daily", (ClientState.get("dailyLastDay") or 0) < workspace:GetServerTimeNow() // 86400)
	UIKit.alert("Rebirth", cash >= GameConfig.rebirthCost(rebirths))
	UIKit.alert(
		"Incubator",
		#(ClientState.get("stash") or {}) > 0 or (egg ~= nil and (ClientState.get("eggXp") or 0) >= egg.xpRequired)
	)
	local function affordable(defs: { any }, owned: string): boolean
		for _, def in defs do
			if not Widgets.owns(def, owned) and cash >= def.cost and rebirths >= (def.rebirths or 0) then
				return true
			end
		end
		return false
	end
	UIKit.alert("Tools", affordable(GameConfig.Tools, "ownedTools"))
	local ride = affordable(GameConfig.Mounts, "ownedMounts") or affordable(GameConfig.Trails, "ownedTrails")
	UIKit.alert("Mounts", ride)
	UIKit.alert("Guide", ride or cash >= GameConfig.rebirthCost(rebirths))
end

-- Teleports ------------------------------------------------------------------
local function buildTeleports(screen: ScreenGui)
	local bar, scale = group("Teleports", UDim2.fromOffset(900, 72), screen)
	bar.AnchorPoint = Vector2.new(0.5, 0)
	local function teleport(text: string, icon: string, color: Color3, destination: string, width: number): TextButton
		return UIKit.button({
			Name = destination,
			AnchorPoint = CENTER,
			BackgroundColor3 = color,
			Size = UDim2.fromOffset(width, 64),
			Text = text,
			TextSize = 32,
			Parent = bar,
			corner = 20,
			icon = icon,
			iconSize = 66,
			stroke = 5,
		}, function()
			UIKit.invoke("Teleport", destination)
		end)
	end
	local base = teleport("Base", "base", colors.base, "Base", 172)
	local dig = teleport("Dig Site", "digsite", colors.dig, "DigSite", 222)
	UIKit.onLayout(function(touch, viewport)
		if touch and viewport.X < 540 then
			base.Position = UDim2.new(0.5, -119, 0.5, 0)
			dig.Position = UDim2.new(0.5, 94, 0.5, 0)
			scale.Scale = math.min(0.68, (viewport.X - 30) / 410)
			bar.Position = UDim2.new(0.5, 0, 0, 54)
			return
		end
		base.Position = UDim2.new(0.5, if touch then -362 else -120, 0.5, 0)
		dig.Position = UDim2.new(0.5, if touch then 346 else 97, 0.5, 0)
		scale.Scale = if touch then math.min(0.62, (viewport.X - 16) / 930) else UIKit.hudScale(viewport)
		bar.Position = UDim2.new(0.5, 0, 0, if touch then 2 else 8)
	end)
end

-- Counters -------------------------------------------------------------------
type Counter = { pill: Frame, set: (number) -> (), detail: TextLabel }

local function counter(parent: Frame, icon: string, color: Color3, format: (number) -> string): Counter
	local pill = UIKit.frame({
		Name = icon,
		AnchorPoint = Vector2.new(0, 0.5),
		Size = UDim2.fromOffset(230, 60),
		Parent = parent,
		corner = 30,
		stroke = 5,
	})
	UIKit.shade(pill, colors.panel, colors.panelInner)
	UIKit.icon(icon, {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 26, 0.5, -2),
		Rotation = -6,
		Size = UDim2.fromOffset(88, 88),
		Parent = pill,
	})
	local amount = UIKit.label({
		Name = "Amount",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(0, 72, 0.5, -8),
		Size = UDim2.new(1, -84, 0, 42),
		TextColor3 = color,
		TextSize = 40,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = pill,
		textStroke = 4,
	})
	local detail = UIKit.label({
		Name = "Detail",
		Position = UDim2.new(0, 72, 1, -26),
		Size = UDim2.new(1, -84, 0, 22),
		TextColor3 = colors.textMuted,
		TextSize = 18,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = pill,
	})
	local bounce = Instance.new("UIScale")
	bounce.Parent = pill
	local set = UIKit.counter(format, function(text)
		amount.Text = text
	end, bounce)
	return { pill = pill, set = set, detail = detail }
end

local function buildCounters(screen: ScreenGui)
	local bar, scale = group("Counters", UDim2.new(), screen)
	local cash = counter(bar, "cash", colors.cash, Format.cash)
	local strength = counter(bar, "strength", colors.strength, function(value)
		return Format.number(math.floor(value))
	end)
	strength.detail.Text = "Strength"
	UIKit.setCashTarget(cash.pill)

	local function updateIncome()
		local total = 0
		for _, record in ClientState.get("dinos") or {} do
			total += GameConfig.dinoIncome(record)
		end
		cash.detail.Text = `+{Format.cash(total * Widgets.cashMultiplier())}/s`
	end
	ClientState.observe("cash", cash.set)
	ClientState.observe("strength", strength.set)
	ClientState.observe("dinos", updateIncome)
	ClientState.observe("rebirths", updateIncome)

	UIKit.onLayout(function(touch, viewport)
		if touch then -- a row between the teleports
			bar.AnchorPoint = Vector2.new(0.5, 0)
			bar.Position = UDim2.new(0.5, 0, 0, 2)
			bar.Size = UDim2.fromOffset(492, 72)
			cash.pill.Position = UDim2.new(0.5, -246, 0, 36)
			strength.pill.Position = UDim2.new(0.5, 0, 0, 36)
			cash.pill.Size, strength.pill.Size = UDim2.fromOffset(222, 60), UDim2.fromOffset(222, 60)
			scale.Scale = math.min(0.62, (viewport.X - 16) / (if viewport.X < 540 then 510 else 930))
		else -- stacked in the corner under the tiles
			bar.AnchorPoint = Vector2.new(0, 1)
			bar.Position = UDim2.new(0, 34, 1, -16)
			bar.Size = UDim2.fromOffset(260, 150)
			cash.pill.Position = UDim2.fromOffset(0, 36)
			strength.pill.Position = UDim2.fromOffset(0, 114)
			cash.pill.Size, strength.pill.Size = UDim2.fromOffset(260, 66), UDim2.fromOffset(260, 66)
			scale.Scale = UIKit.hudScale(viewport)
		end
	end)
end

-- Next goal ------------------------------------------------------------------
-- The cheapest step up that the player can buy next.
local function nextGoal(): Goal?
	local goals: { Goal } = {}
	for _, def in GameConfig.Tools do
		if not Widgets.owns(def, "ownedTools") then
			table.insert(goals, { icon = "tools", title = def.name, cost = def.cost, menu = "Tools" })
			break
		end
	end
	local rebirths: number = ClientState.get("rebirths") or 0
	table.insert(goals, {
		icon = "rebirth",
		title = `Rebirth {rebirths + 1}`,
		cost = GameConfig.rebirthCost(rebirths),
		menu = "Rebirth",
	})
	local slots: number = ClientState.get("penSlots") or GameConfig.Pen.startSlots
	if slots < GameConfig.Pen.maxSlots and #(ClientState.get("dinos") or {}) >= slots then
		table.insert(goals, { icon = "pen", title = "Pen Slot", cost = GameConfig.penSlotCost(slots), menu = "Index" })
	end
	table.sort(goals, function(a, b)
		return a.cost < b.cost
	end)
	return goals[1]
end

local function buildGoal(parent: Frame)
	local menu = "Tools"
	local button = UIKit.button({
		Name = "Goal",
		AnchorPoint = Vector2.new(1, 1),
		BackgroundColor3 = colors.panelLight,
		Position = UDim2.new(1, -20, 1, -126), -- above the meteor timer
		Size = UDim2.fromOffset(330, 92),
		Parent = parent,
		corner = 20,
		stroke = 5,
		shine = true,
	}, function()
		UIKit.openModal(menu)
	end)
	local face = button:FindFirstChild("Face") :: Frame
	local picture = UIKit.icon("tools", {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 36, 0.5, 0),
		Rotation = -8,
		Size = UDim2.fromOffset(98, 98),
		Parent = face,
	})
	local title = UIKit.label({
		Position = UDim2.fromOffset(86, 6),
		Size = UDim2.new(1, -98, 0, 32),
		TextSize = 25,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = face,
		textStroke = 3,
	})
	local _, setBar = Widgets.bar({
		Position = UDim2.fromOffset(88, 42),
		Size = UDim2.new(1, -104, 0, 30),
		TextSize = 20,
		Parent = face,
	}, Color3.fromHex("#4FD61F"))
	Widgets.tag(button, "NEXT GOAL", colors.magic, {
		Position = UDim2.new(1, -62, 0, -2),
		Rotation = 4,
		Size = UDim2.fromOffset(116, 28),
	})
	local wasReady = false

	local function render()
		local goal = nextGoal()
		button.Visible = goal ~= nil
		if not goal then
			return
		end
		local cash: number = ClientState.get("cash") or 0
		local ready = cash >= goal.cost
		menu = goal.menu
		title.Text = goal.title
		UIKit.setIcon(picture, goal.icon)
		setBar(cash / goal.cost, if ready then "READY!" else `{Format.cash(cash)} / {Format.cash(goal.cost)}`)
		if ready ~= wasReady then
			wasReady = ready
			button.BackgroundColor3 = if ready then colors.dig else colors.panelLight
		end
	end
	local queued = false
	local function queue()
		if not queued then
			queued = true
			task.delay(0.1, function()
				queued = false
				render()
			end)
		end
	end
	for _, key in { "cash", "ownedTools", "rebirths", "dinos", "penSlots" } do
		ClientState.observe(key, queue)
	end
end

function HUD.start()
	local screen = UIKit.screen("HUD", 1)
	local stats = UIKit.screen("HudStats", 2)
	buildTeleports(screen)
	buildTiles(screen)
	buildCounters(stats)

	local goalRoot, goalScale = group("GoalRoot", UDim2.new(), stats)
	buildGoal(goalRoot)

	for _, key in
		{
			"dailyLastDay",
			"cash",
			"rebirths",
			"stash",
			"eggXp",
			"eggTier",
			"ownedTools",
			"ownedMounts",
			"ownedTrails",
		}
	do
		ClientState.observe(key, updateAlerts)
	end

	-- Phones have no room for the HUD behind a menu, nor for the goal card.
	local touchLayout, modalOpen = false, false
	local function updateVisible()
		screen.Enabled = player:GetAttribute("Carrying") ~= true and not (touchLayout and modalOpen)
		stats.Enabled = screen.Enabled
		goalRoot.Visible = not touchLayout
	end
	UIKit.onLayout(function(touch, viewport)
		touchLayout = touch
		goalScale.Scale = UIKit.hudScale(viewport)
		goalRoot.Size = UDim2.fromScale(1 / goalScale.Scale, 1 / goalScale.Scale)
		updateVisible()
	end)
	player:GetAttributeChangedSignal("Carrying"):Connect(updateVisible)
	UIKit.onModalChanged(function(openId)
		modalOpen = openId ~= nil
		updateVisible()
	end)
end

return HUD
