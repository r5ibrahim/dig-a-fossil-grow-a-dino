--!strict
-- Three slots (tool, club, trap) that follow the EquippedSlot attribute. Sends intent only.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

export type TrapKind = "Bear" | "Tar"
type Slot = { scale: UIScale, border: UIStroke, icon: TextLabel, label: TextLabel, badge: TextLabel, overlay: Frame }

local Hotbar = {}

local colors = UIKit.Theme.colors
local player = Players.LocalPlayer
local CENTER = Vector2.new(0.5, 0.5)
local MIDDLE = UDim2.fromScale(0.5, 0.5)
local TRAP_SLOT = 3
local SLOTS = {
	{ name = "Tool", icon = "⛏️", key = Enum.KeyCode.One, pad = Enum.KeyCode.DPadLeft, padText = "◀" },
	{ name = "Bone Club", icon = "🦴", key = Enum.KeyCode.Two, pad = Enum.KeyCode.DPadUp, padText = "▲" },
	{ name = "Trap", icon = "🐻", key = Enum.KeyCode.Three, pad = Enum.KeyCode.DPadRight, padText = "▶" },
}
local trapKind: TrapKind = "Bear"
local slots: { Slot } = {}

function Hotbar.getTrapKind(): TrapKind
	return trapKind
end

local function useSlot(index: number)
	if player:GetAttribute("EquippedSlot") ~= index then
		Remotes.event("EquipSlot"):FireServer(index)
	elseif index == TRAP_SLOT then
		Remotes.event("PlaceTrap"):FireServer(trapKind)
	end
end

local function buildSlot(index: number, parent: Frame): Slot
	local def = SLOTS[index]
	local cell = UIKit.frame({
		Name = def.name,
		BackgroundTransparency = 1,
		LayoutOrder = index,
		Size = UDim2.fromOffset(104, 104),
		Parent = parent,
		corner = 0,
	})
	-- Scales the selected slot without moving its neighbours in the list.
	local holder = UIKit.frame({
		AnchorPoint = CENTER,
		BackgroundTransparency = 1,
		Position = MIDDLE,
		Size = UDim2.fromScale(1, 1),
		Parent = cell,
		corner = 0,
	})
	local scale = Instance.new("UIScale")
	scale.Parent = holder
	local button = UIKit.button({
		Name = "Button",
		AnchorPoint = CENTER,
		BackgroundColor3 = colors.panelLight,
		Position = MIDDLE,
		Size = UDim2.fromScale(1, 1),
		Parent = holder,
		stroke = 5,
	}, function()
		useSlot(index)
	end)
	local icon = UIKit.label({
		Name = "Icon",
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.fromScale(0.5, 0.12),
		Size = UDim2.fromScale(0.8, 0.54),
		Text = def.icon,
		TextSize = 56,
		Parent = button,
		textStroke = 0,
	})
	local overlay = UIKit.frame({
		Name = "Cooldown",
		AnchorPoint = Vector2.new(0, 1),
		BackgroundColor3 = colors.backdrop,
		BackgroundTransparency = 0.35,
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.fromScale(1, 0),
		Visible = false,
		ZIndex = 2,
		Parent = button,
		corner = 16,
		stroke = 0,
	})
	local label = UIKit.label({
		Name = "Label",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.fromScale(0.5, 0.89),
		Size = UDim2.new(1, -8, 0.22, 0),
		Text = def.name,
		TextSize = 16,
		ZIndex = 3,
		Parent = button,
	})
	local badge = UIKit.label({
		Name = "Key",
		BackgroundColor3 = colors.outline,
		BackgroundTransparency = 0,
		Position = UDim2.fromOffset(6, 6),
		Size = UDim2.fromOffset(26, 26),
		TextSize = 16,
		ZIndex = 3,
		Parent = button,
		corner = 8,
		textStroke = 0,
	})
	local border = button:FindFirstChild("Border") :: UIStroke
	return { scale = scale, border = border, icon = icon, label = label, badge = badge, overlay = overlay }
end

local function showCooldown(index: number, seconds: number)
	local overlay = slots[index].overlay
	overlay.Size = UDim2.fromScale(1, 1)
	overlay.Visible = true
	local tween = UIKit.tween(overlay, seconds, { Size = UDim2.fromScale(1, 0) }, Enum.EasingStyle.Linear)
	tween.Completed:Once(function(state)
		if state == Enum.PlaybackState.Completed then
			overlay.Visible = false
		end
	end)
end

local function updateSelection()
	local equipped = player:GetAttribute("EquippedSlot")
	for index, slot in slots do
		local selected = index == equipped
		slot.border.Color = if selected then colors.warning else colors.outline
		slot.border.Thickness = if selected then 7 else 5
		UIKit.tween(slot.scale, 0.15, { Scale = if selected then 1.08 else 1 })
	end
end

local function bindKeys()
	local context = Instance.new("InputContext")
	context.Name = "HotbarInput"
	for index, def in SLOTS do
		local action = Instance.new("InputAction")
		action.Name = `Slot{index}`
		action.DisplayName = def.name
		action.Type = Enum.InputActionType.Bool
		for _, keyCode in { def.key, def.pad } do
			local binding = Instance.new("InputBinding")
			binding.KeyCode = keyCode
			binding.Parent = action
		end
		action.Pressed:Connect(function()
			if not UserInputService:GetFocusedTextBox() then
				useSlot(index)
			end
		end)
		action.Parent = context
	end
	context.Parent = ReplicatedStorage
	UIKit.onModalChanged(function(openId)
		context.Enabled = openId == nil
	end)
end

-- The server confirms a placed trap by creating it beside us, so rejected attempts show no cooldown.
local function watchTraps()
	CollectionService:GetInstanceAddedSignal("TrapModel"):Connect(function(trap: Instance)
		local character = player.Character
		if not character or not trap:IsA("Model") or trap:GetAttribute("OwnerUserId") ~= player.UserId then
			return
		end
		local offset: Vector3 = trap:GetPivot().Position - character:GetPivot().Position
		if offset.Magnitude < 14 then
			showCooldown(TRAP_SLOT, GameConfig.Traps.placeCooldown)
		end
	end)
end

function Hotbar.start()
	local screen = UIKit.screen("Hotbar", 1)
	local root = UIKit.frame({
		Name = "Root",
		AnchorPoint = Vector2.new(0.5, 1),
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(340, 104),
		Parent = screen,
		corner = 0,
	})
	local rootScale = Instance.new("UIScale")
	rootScale.Parent = root
	local row = UIKit.frame({
		Name = "Row",
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		Parent = root,
		corner = 0,
	})
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.Padding = UDim.new(0, 14)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = row
	for index in SLOTS do
		slots[index] = buildSlot(index, row)
	end

	local toggle: TextButton
	local function updateTrap()
		local bear = trapKind == "Bear"
		slots[TRAP_SLOT].icon.Text = if bear then "🐻" else "🛢️"
		slots[TRAP_SLOT].label.Text = if bear then "Bear Trap" else "Tar Trap"
		toggle.Text = if bear then "Use Tar" else "Use Bear"
		toggle.BackgroundColor3 = if bear then colors.slotEmpty else colors.dig
	end
	toggle = UIKit.button({
		Name = "TrapToggle",
		AnchorPoint = CENTER,
		Position = UDim2.new(1, 66, 0.5, 0),
		Size = UDim2.fromOffset(96, 76),
		Text = "Use Tar",
		TextSize = 20,
		TextWrapped = true,
		Parent = root,
	}, function()
		trapKind = if trapKind == "Bear" then "Tar" else "Bear"
		updateTrap()
	end)
	updateTrap()

	ClientState.observe("equippedTool", function(id)
		local tool = GameConfig.tool(id)
		slots[1].label.Text = if tool then tool.name else "Tool"
	end)
	player:GetAttributeChangedSignal("EquippedSlot"):Connect(updateSelection)
	updateSelection()
	Remotes.event("ClubSwung").OnClientEvent:Connect(function(userId: number)
		if userId == player.UserId then
			showCooldown(2, GameConfig.Club.cooldown)
		end
	end)
	watchTraps()
	bindKeys()

	local touchLayout, modalOpen = false, false
	local function updateVisible()
		screen.Enabled = not (touchLayout and modalOpen)
	end
	UIKit.onLayout(function(touch, viewport)
		touchLayout = touch
		rootScale.Scale = if touch then 0.62 else UIKit.hudScale(viewport)
		root.Position = UDim2.new(0.5, 0, 1, if touch then -8 else -16)
		local gamepad = UserInputService.PreferredInput == Enum.PreferredInput.Gamepad
		for index, slot in slots do
			slot.badge.Visible = not touch
			slot.badge.Text = if gamepad then SLOTS[index].padText else tostring(index)
		end
		updateVisible()
	end)
	UIKit.onModalChanged(function(openId)
		modalOpen = openId ~= nil
		updateVisible()
	end)
end

return Hotbar
