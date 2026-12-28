--!strict
-- The primary action (mouse button, R2 or the touch button): dig, train, club or place a trap.
local CollectionService = game:GetService("CollectionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Client = script.Parent.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local ClientState = require(Client:WaitForChild("ClientState"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Reach = require(Shared:WaitForChild("Reach"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local UIKit = require(Client:WaitForChild("ui"):WaitForChild("UIKit"))
local AudioController = require(script.Parent:WaitForChild("AudioController"))
local PoseController = require(script.Parent:WaitForChild("PoseController"))
local PromptController = require(script.Parent:WaitForChild("PromptController"))

local ActionController = {}
local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui") :: PlayerGui

local SEARCH_INTERVAL = 1 / 8
local COOLDOWN_PAD = 0.02 -- keeps repeats from landing just inside the server's cooldown
local IDLE_RETRY = 0.1
local TRAP_DEBOUNCE = 0.5
local SLOTS = {
	{ text = "Dig", icon = "tools", color = Color3.fromHex("#FF9F1C") },
	{ text = "Bonk", icon = "club", color = Color3.fromHex("#FF3347") },
	{ text = "Trap", icon = "beartrap", color = Color3.fromHex("#A64BFF") },
}
local FRONT_DOT = 0.25 -- how much towards a meteor the player must face for it to count as in front

local target: Model? = nil
local boulder: PVInstance? = nil -- own training boulder, only while in range
local nextActionAt = 0
local holdId = 0
local highlight: Highlight

local function currentSlot(): number
	local slot = player:GetAttribute("EquippedSlot")
	return if type(slot) == "number" then slot else 1
end

local function rootPosition(): Vector3?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return root.Position
	end
	return nil
end

local function facing(): Vector3
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root.CFrame.LookVector * Vector3.new(1, 0, 1) else Vector3.zero
end

-- The meteor in reach whose surface is nearest, taking those in front of the player first.
local function findNode(origin: Vector3): Model?
	local look = facing()
	local best: Model? = nil
	local bestDistance, bestInFront = math.huge, false
	for _, node in CollectionService:GetTagged("DigNode") do
		if not node:IsA("Model") or not node:IsDescendantOf(Workspace) then
			continue
		end
		local range = if node:GetAttribute("NodeId") == "BOSS" then GameConfig.Boss.range else GameConfig.Dig.range
		local distance = Reach.toModel(origin, node)
		if distance > range then
			continue
		end
		local hp = node:GetAttribute("Hp")
		if type(hp) == "number" and hp <= 0 then
			continue
		end
		local towards = (node:GetPivot().Position - origin) * Vector3.new(1, 0, 1)
		local inFront = look.Magnitude > 0 and towards.Magnitude > 0 and look.Unit:Dot(towards.Unit) >= FRONT_DOT
		if (inFront and not bestInFront) or (inFront == bestInFront and distance < bestDistance) then
			best, bestDistance, bestInFront = node, distance, inFront
		end
	end
	return best
end

local function updateTarget()
	local origin = rootPosition()
	target = nil
	boulder = nil
	if origin and currentSlot() == 1 then
		target = findNode(origin)
		if not target then
			local owned = PromptController.getOwned("TrainingBoulder")
			if owned and (owned:GetPivot().Position - origin).Magnitude <= GameConfig.Training.range then
				boulder = owned
			end
		end
	end
	local adornee: Instance? = if player:GetAttribute("Carrying") then nil else target or boulder
	if highlight.Adornee ~= adornee then
		highlight.Adornee = adornee
		highlight.Enabled = adornee ~= nil
	end
end

local function dig(): number
	updateTarget()
	local toolDef = GameConfig.tool(ClientState.get("equippedTool") or "") or GameConfig.Tools[1]
	local cooldown = toolDef.cooldown
	local node = target
	if node then
		local nodeId = node:GetAttribute("NodeId")
		if type(nodeId) == "string" then
			Remotes.event("SwingTool"):FireServer(nodeId)
		end
	elseif boulder then
		cooldown = GameConfig.Training.cooldown
		Remotes.event("TrainHit"):FireServer()
	end
	AudioController.play("Swing")
	PoseController.swing("tool", cooldown) -- with nothing in range this is a harmless swing at the air
	return cooldown
end

local function placeTrap()
	local ui = Client:FindFirstChild("ui")
	local module = ui and ui:FindFirstChild("Hotbar")
	if module then
		-- Required lazily: Hotbar may itself depend on controllers.
		local hotbar = (require :: any)(module)
		Remotes.event("PlaceTrap"):FireServer(hotbar.getTrapKind())
	end
end

-- Performs one action; returns the seconds until the next one is allowed.
local function act(isFirst: boolean): number
	if not rootPosition() then
		return IDLE_RETRY
	end
	local slot = currentSlot()
	if slot == 1 then
		return dig()
	elseif slot == 2 then
		Remotes.event("SwingClub"):FireServer()
		AudioController.play("Swing")
		PoseController.swing("club", 0.5)
		return GameConfig.Club.cooldown
	elseif slot == 3 and isFirst then -- one trap per press
		placeTrap()
		return TRAP_DEBOUNCE
	end
	return IDLE_RETRY
end

local function beginHold()
	holdId += 1
	local id = holdId
	task.spawn(function()
		local isFirst = true
		while holdId == id do
			local remaining = nextActionAt - os.clock()
			if remaining > 0 then
				task.wait(remaining)
			else
				nextActionAt = os.clock() + act(isFirst) + COOLDOWN_PAD
				isFirst = false
			end
		end
	end)
end

local function endHold()
	holdId += 1
end

local function isShown(object: GuiObject): boolean
	local current: Instance? = object
	while current and current:IsA("GuiObject") do
		if not current.Visible then
			return false
		end
		current = current.Parent
	end
	return true
end

local function pointerOverUi(): boolean
	local inset = GuiService:GetGuiInset()
	local position = UserInputService:GetMouseLocation() - inset
	for _, object in playerGui:GetGuiObjectsAtPosition(position.X, position.Y) do
		if object:IsA("GuiObject") and isShown(object) then
			local blocks = object.Active
				or object:IsA("GuiButton")
				or object:IsA("TextBox")
				or (object:IsA("Frame") and object.BackgroundTransparency < 0.5)
			if blocks then
				return true
			end
		end
	end
	return false
end

local function onPrimaryPressed()
	local preferred = UserInputService.PreferredInput
	if preferred == Enum.PreferredInput.Touch then
		return -- taps on the world must not swing; touch uses its own button
	elseif preferred == Enum.PreferredInput.Gamepad then
		if GuiService.SelectedObject then
			return
		end
	elseif pointerOverUi() then
		return
	end
	beginHold()
end

local function createTouchButton(): TextButton
	-- Its own ScreenGui: the layout below is in unscaled pixels to line up with the jump button.
	local screen = Instance.new("ScreenGui")
	screen.Name = "ActionButton"
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 5
	screen.Parent = playerGui
	local button, picture, label = UIKit.tileButton({
		Name = "PrimaryAction",
		AnchorPoint = Vector2.new(1, 1),
		TextSize = 34,
		Visible = false,
		Parent = screen,
		corner = 30,
		stroke = 5,
	}, SLOTS[1].icon, SLOTS[1].text, function() end)

	-- Sits directly above the default jump button, which has a small and a large layout.
	local function layout()
		local camera = Workspace.CurrentCamera
		local viewport = if camera then camera.ViewportSize else Vector2.new(1280, 720)
		if math.min(viewport.X, viewport.Y) <= 500 then
			button.Size = UDim2.fromOffset(88, 88)
			button.Position = UDim2.new(1, -16, 1, -104)
		else
			button.Size = UDim2.fromOffset(124, 124)
			button.Position = UDim2.new(1, -48, 1, -226)
		end
	end
	local function refresh()
		local slot = SLOTS[currentSlot()]
		local wasVisible = button.Visible
		button.Visible = UserInputService.PreferredInput == Enum.PreferredInput.Touch and slot ~= nil
		if slot then
			label.Text = slot.text
			UIKit.setIcon(picture, slot.icon)
			button.BackgroundColor3 = slot.color
		end
		if wasVisible and not button.Visible then
			endHold() -- a hidden button never reports its release
		end
	end
	layout()
	refresh()
	local camera = Workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(layout)
	end
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(refresh)
	player:GetAttributeChangedSignal("EquippedSlot"):Connect(refresh)
	return button
end

local function createAction(context: InputContext, name: string, onPressed: () -> ()): InputAction
	local action = Instance.new("InputAction")
	action.Name = name
	action.Type = Enum.InputActionType.Bool
	action.Pressed:Connect(onPressed)
	action.Released:Connect(endHold)
	action.Parent = context
	return action
end

local function createInput(touchButton: GuiButton)
	local context = Instance.new("InputContext")
	context.Name = "PrimaryActionContext"

	local primary = createAction(context, "Primary", onPrimaryPressed)
	for _, keyCode in { Enum.KeyCode.MouseLeftButton, Enum.KeyCode.ButtonR2 } do
		local binding = Instance.new("InputBinding")
		binding.KeyCode = keyCode
		binding.Parent = primary
	end

	-- A separate action, so a press on the button is never mistaken for a tap on the world.
	local touch = createAction(context, "PrimaryTouch", beginHold)
	local touchBinding = Instance.new("InputBinding")
	touchBinding.UIButton = touchButton
	touchBinding.Parent = touch

	context.Parent = ReplicatedStorage
end

-- The dig node that the next swing would hit.
function ActionController.getTarget(): Model?
	return target
end

function ActionController.start()
	highlight = Instance.new("Highlight")
	highlight.Name = "DigTarget"
	highlight.Enabled = false
	highlight.FillTransparency = 0.85
	highlight.FillColor = Color3.fromRGB(255, 230, 140)
	highlight.OutlineColor = Color3.fromRGB(255, 255, 255)
	highlight.DepthMode = Enum.HighlightDepthMode.Occluded
	highlight.Parent = Workspace

	createInput(createTouchButton())
	player:GetAttributeChangedSignal("Carrying"):Connect(updateTarget)
	UserInputService.WindowFocusReleased:Connect(endHold)
	player.CharacterRemoving:Connect(endHold)

	while true do
		updateTarget()
		task.wait(SEARCH_INTERVAL)
	end
end

return ActionController
