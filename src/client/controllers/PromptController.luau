--!strict
-- Client-side world prompts on the player's own plot, the menus behind the hub's stall and frame prompts,
-- and the "daily reward ready" hint.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Client = script.Parent.Parent
local ClientState = require(Client:WaitForChild("ClientState"))
local UIKit = require(Client:WaitForChild("ui"):WaitForChild("UIKit"))
local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local PromptController = {}
local player = Players.LocalPlayer

local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx" }
local SECONDS_PER_DAY = 86400
local TRAP_SLOT = 3

type PromptSpec = {
	tag: string,
	object: string,
	action: string,
	onTriggered: () -> (),
	prompt: ProximityPrompt?,
}

local function shortNumber(value: number): string
	local index = 1
	while value >= 1000 and index < #SUFFIXES do
		value /= 1000
		index += 1
	end
	return if index == 1 then string.format("%d", value) else string.format("%.4g%s", value, SUFFIXES[index])
end

local function ownPlotIndex(): number?
	local world = Workspace:FindFirstChild("World")
	local plots = world and world:FindFirstChild("Plots")
	if not plots then
		return nil
	end
	for _, plot in plots:GetChildren() do
		if plot:GetAttribute("OwnerUserId") == player.UserId then
			return plot:GetAttribute("PlotIndex") :: number?
		end
	end
	return nil
end

-- The tagged Part or Model (Incubator, TrainingBoulder) on this player's plot, if it is streamed in.
function PromptController.getOwned(tag: string): PVInstance?
	local plotIndex = ownPlotIndex()
	if not plotIndex then
		return nil
	end
	for _, instance in CollectionService:GetTagged(tag) do
		if
			instance:GetAttribute("PlotIndex") == plotIndex
			and instance:IsA("PVInstance")
			and instance:IsDescendantOf(Workspace)
		then
			return instance
		end
	end
	return nil
end

local function hostPart(instance: PVInstance?): BasePart?
	if not instance then
		return nil
	elseif instance:IsA("BasePart") then
		return instance
	elseif instance:IsA("Model") and instance.PrimaryPart then
		return instance.PrimaryPart
	end
	return instance:FindFirstChildWhichIsA("BasePart", true)
end

local upgrading = false
local incubatorSpec: PromptSpec = {
	tag = "Incubator",
	object = "Incubator",
	action = "Open",
	onTriggered = function()
		UIKit.toggleModal("Incubator")
	end,
}
local trainingSpec: PromptSpec = {
	tag = "TrainingBoulder",
	object = "Training Boulder",
	action = "Upgrade",
	onTriggered = function()
		if upgrading then
			return
		end
		upgrading = true
		UIKit.invoke("UpgradeTraining")
		upgrading = false
	end,
}
local specs = { incubatorSpec, trainingSpec }

local function applyText(spec: PromptSpec)
	local prompt = spec.prompt
	if prompt then
		prompt.ObjectText = spec.object
		prompt.ActionText = spec.action
	end
end

-- Plots stream in and out and ownership can arrive late, so prompts are re-attached when their host changes.
local function refreshPrompt(spec: PromptSpec)
	local host = hostPart(PromptController.getOwned(spec.tag))
	local current = spec.prompt
	if current and current.Parent == host and host then
		return
	end
	if current then
		current:Destroy()
		spec.prompt = nil
	end
	if not host then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = `{spec.tag}Prompt`
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.GamepadKeyCode = Enum.KeyCode.ButtonX
	prompt.MaxActivationDistance = GameConfig.Training.range
	prompt.HoldDuration = 0
	prompt.ClickablePrompt = true -- on touch the prompt itself is the button
	prompt.RequiresLineOfSight = false
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by PromptView
	prompt.Triggered:Connect(spec.onTriggered)
	spec.prompt = prompt
	applyText(spec)
	prompt.Parent = host
end

local function onTrainingLevel(value: any)
	local level = if type(value) == "number" then math.max(value, 1) else 1
	trainingSpec.object = `Training Boulder Lv {level}`
	if level >= GameConfig.Training.maxLevel then
		trainingSpec.action = "Max level"
	else
		trainingSpec.action = `Upgrade for ${shortNumber(GameConfig.trainingCost(level))}`
	end
	applyText(trainingSpec)
end

function PromptController.canClaimDaily(): boolean
	local lastDay = ClientState.get("dailyLastDay")
	return type(lastDay) == "number" and math.floor(Workspace:GetServerTimeNow() / SECONDS_PER_DAY) > lastDay
end

local function createDailyHint(): () -> ()
	local screen = UIKit.screen("DailyHint", 0)
	local holder = UIKit.frame({
		Name = "Holder",
		AnchorPoint = Vector2.new(1, 0.5),
		BackgroundTransparency = 1,
		Size = UDim2.fromOffset(212, 60),
		Parent = screen,
		corner = 0,
	})
	local scale = Instance.new("UIScale")
	scale.Parent = holder
	local button = UIKit.button({
		Name = "DailyReady",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(1, 1),
		Text = "Free reward!",
		TextSize = 26,
		Visible = false,
		Parent = holder,
		corner = 20,
		icon = "gift",
		iconSize = 62,
		shine = true,
		stroke = 5,
	}, function()
		UIKit.toggleModal("Daily")
	end)
	UIKit.onLayout(function(touch, viewport)
		scale.Scale = if touch then 0.66 else UIKit.hudScale(viewport)
		-- Touch: below the boss bar and left of the dig button.
		holder.Position = if touch then UDim2.new(1, -114, 0, 140) else UDim2.new(1, -22, 0.4, 0)
	end)
	local pulse = TweenService:Create(
		button,
		TweenInfo.new(0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
		{ Rotation = 3 }
	)
	return function()
		-- Hidden while carrying, so the escape banner stays clear on phones.
		local ready = PromptController.canClaimDaily() and player:GetAttribute("Carrying") ~= true
		if ready == button.Visible then
			return
		end
		button.Visible = ready
		if ready then
			button.Rotation = -3
			pulse:Play()
		else
			pulse:Cancel()
		end
	end
end

-- The hub's stalls and frames have server-made prompts whose Menu attribute names what they open.
local function onHubPrompt(prompt: ProximityPrompt)
	local menu = prompt:GetAttribute("Menu")
	if menu == "Traps" then -- traps have no menu: the stall puts one in your hand
		Remotes.event("EquipSlot"):FireServer(TRAP_SLOT)
		UIKit.toast("Trap ready! Set it just outside the Safe Line.", "info")
	elseif type(menu) == "string" then
		UIKit.openModal(menu)
	end
end

function PromptController.start()
	ProximityPromptService.PromptTriggered:Connect(onHubPrompt)
	ClientState.observe("trainingLevel", onTrainingLevel)
	local refreshDaily = createDailyHint()
	ClientState.observe("dailyLastDay", refreshDaily)
	player:GetAttributeChangedSignal("Carrying"):Connect(refreshDaily)
	while true do
		for _, spec in specs do
			refreshPrompt(spec)
		end
		refreshDaily()
		task.wait(1)
	end
end

return PromptController
