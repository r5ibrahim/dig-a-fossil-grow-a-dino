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
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

export type TrapKind = "Bear" | "Tar"
type Slot = {
	scale: UIScale,
	button: TextButton,
	border: UIStroke,
	icon: ImageLabel,
	label: TextLabel,
	badge: TextLabel,
	overlay: Frame,
}

local Hotbar = {}

local colors = Skin.colors
local player = Players.LocalPlayer
local CENTER = Vector2.new(0.5, 0.5)
local MIDDLE = UDim2.fromScale(0.5, 0.5)
local TRAP_SLOT = 3
local SLOTS = {
	{ name = "Tool", icon = "tools", key = Enum.KeyCode.One, pad = Enum.KeyCode.DPadLeft, padText = "◀" },
	{ name = "Bone Club", icon = "club", key = Enum.KeyCode.Two, pad = Enum.KeyCode.DPadUp, padText = "▲" },
	{ name = "Trap", icon = "beartrap", key = Enum.KeyCode.Three, pad = Enum.KeyCode.DPadRight, padText = "▶" },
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
	local button, icon, label = UIKit.tileButton(
		{
			Name = "Button",
			AnchorPoint = CENTER,
			BackgroundColor3 = colors.panelLight,
			Position = MIDDLE,
			Size = UDim2.fromScale(1, 1),
			TextSize = 19,
			Parent = holder,
			corner = 20,
			stroke = 5,
		},
		def.icon,
		def.name,
		function()
			useSlot(index)
		end
	)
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
		corner = 20,
		stroke = 0,
	})
	local badge = UIKit.label({
		Name = "Key",
		BackgroundColor3 = colors.bone,
		BackgroundTransparency = 0,
		Position = UDim2.fromOffset(-7, -7),
		Size = UDim2.fromOffset(32, 32),
		TextColor3 = colors.textDark,
		TextSize = 22,
		ZIndex = 4,
		Parent = button,
		corner = 10,
		stroke = 3.5,
	})
	local border = button:FindFirstChild("Border") :: UIStroke
	return {
		scale = scale,
		button = button,
		border = border,
		icon = icon,
		label = label,
		badge = badge,
		overlay = overlay,
	}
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
		slot.border.Color = if selected then colors.bone else colors.outline
		slot.border.Thickness = if selected then 6 else 5
		slot.button.BackgroundColor3 = if selected then colors.dig else colors.panelLight
		UIKit.tween(slot.scale, 0.2, { Scale = if selected then 1.12 else 1 })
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
		Size = UDim2.fromOffset(348, 104),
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
	list.Padding = UDim.new(0, 18)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = row
	for index in SLOTS do
		slots[index] = buildSlot(index, row)
	end

	local toggleIcon: ImageLabel
	local function updateTrap()
		local bear = trapKind == "Bear"
		UIKit.setIcon(slots[TRAP_SLOT].icon, if bear then "beartrap" else "tartrap")
		UIKit.setIcon(toggleIcon, if bear then "tartrap" else "beartrap")
		slots[TRAP_SLOT].label.Text = if bear then "Bear Trap" else "Tar Trap"
	end
	local _toggle, picture = UIKit.tileButton(
		{
			Name = "TrapToggle",
			AnchorPoint = CENTER,
			BackgroundColor3 = colors.magic,
			Position = UDim2.new(1, 56, 0.5, 10),
			Size = UDim2.fromOffset(78, 78),
			TextSize = 18,
			Parent = root,
			corner = 18,
		},
		"tartrap",
		"Switch",
		function()
			trapKind = if trapKind == "Bear" then "Tar" else "Bear"
			updateTrap()
		end
	)
	toggleIcon = picture
	updateTrap()

	-- The first slot shows the real tool.
	local toolSlot = slots[1]
	toolSlot.icon.Visible = false
	local toolView = Widgets.preview({
		Position = UDim2.fromScale(0.02, -0.1),
		Size = UDim2.fromScale(0.96, 0.94),
		Parent = toolSlot.icon.Parent,
	})
	ClientState.observe("equippedTool", function(id)
		local tool = GameConfig.tool(id) or GameConfig.Tools[1]
		toolSlot.label.Text = tool.name
		toolView.show(tool.id, function(library)
			return library.tool(tool.id)
		end)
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
		rootScale.Scale = if touch then math.clamp((viewport.X - 224) / 443, 0.42, 0.62) else UIKit.hudScale(viewport)
		root.Position = UDim2.new(0.5, -47.5 * rootScale.Scale, 1, if touch then -8 else -16)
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
