--!strict
-- Strength training at the player's own plot: hits, upgrades and the sign above the anchor.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared.GameConfig)
local RarityLook = require(Shared.RarityLook)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)
local EconomyService = require(script.Parent.EconomyService)
local PlotService = require(script.Parent.PlotService)

-- Lets a hit arrive slightly early (network jitter) without raising the long-run rate.
local JITTER_GRACE = 0.08
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc" }

type Sign = { gui: BillboardGui, title: TextLabel, gain: TextLabel, cost: TextLabel, level: number }

local TrainingService = {}

local nextHitAt: { [Player]: number } = {} -- entries exist from onPlayerReady to onPlayerLeaving
local signs: { [Player]: Sign } = {}
local popupRemote: RemoteEvent

local function abbreviate(value: number): string
	local index = 1
	while value >= 1000 and index < #SUFFIXES do
		value /= 1000
		index += 1
	end
	return `{if index == 1 then math.floor(value) else math.floor(value * 10) / 10}{SUFFIXES[index]}`
end

local function getAnchor(player: Player): BasePart?
	local plot = PlotService.getPlot(player)
	local anchor = plot and plot:FindFirstChild("TrainingAnchor")
	return if anchor and anchor:IsA("BasePart") then anchor else nil
end

local function getLiveRoot(player: Player): BasePart?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return root
	end
	return nil
end

-- Sign ------------------------------------------------------------------------
local function makeLine(parent: Instance, order: number, height: number, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, height)
	label.LayoutOrder = order
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.TextColor3 = color
	label.Text = ""
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 2
	stroke.Color = Color3.fromRGB(30, 25, 40)
	stroke.Parent = label
	label.Parent = parent
	return label
end

local function createSign(anchor: BasePart): Sign
	local gui = Instance.new("BillboardGui")
	gui.Name = "TrainingSign"
	gui.Size = UDim2.fromScale(9, 3.6)
	gui.StudsOffsetWorldSpace = Vector3.new(0, 8 - anchor.Size.Y / 2, 0)
	gui.MaxDistance = 90
	gui.LightInfluence = 0
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.Parent = gui
	local sign: Sign = {
		gui = gui,
		title = makeLine(gui, 1, 0.4, Color3.fromRGB(255, 255, 255)),
		gain = makeLine(gui, 2, 0.3, Color3.fromRGB(255, 200, 70)),
		cost = makeLine(gui, 3, 0.3, Color3.fromRGB(120, 235, 120)),
		level = -1,
	}
	gui.Parent = anchor
	return sign
end

local function refreshSign(player: Player)
	local sign = signs[player]
	local data = DataService.get(player)
	if not sign or not data or sign.level == data.trainingLevel then
		return
	end
	local level = data.trainingLevel
	sign.level = level
	sign.title.Text = `Training Lv. {level}`
	local anchor = sign.gui.Parent
	if anchor then
		RarityLook.mark(anchor, "Training", RarityLook.training(level))
	end
	sign.gain.Text = `+{abbreviate(GameConfig.trainingGain(level))} strength per hit`
	sign.cost.Text = if level >= GameConfig.Training.maxLevel
		then "MAX LEVEL"
		else `Upgrade: ${abbreviate(GameConfig.trainingCost(level))}`
end

local function removeSign(player: Player)
	local sign = signs[player]
	if sign then
		signs[player] = nil
		if sign.gui.Parent then
			RarityLook.mark(sign.gui.Parent, "Training", nil)
		end
		sign.gui:Destroy()
	end
end

-- Remotes ---------------------------------------------------------------------
local function onTrainHit(player: Player)
	local now = os.clock()
	local readyAt = nextHitAt[player]
	if not readyAt or now < readyAt - JITTER_GRACE then
		return
	end
	local data = DataService.get(player)
	local anchor = getAnchor(player)
	local root = getLiveRoot(player)
	if not data or not anchor or not root then
		return
	end
	if (root.Position - anchor.Position).Magnitude > GameConfig.Training.range then
		return
	end
	nextHitAt[player] = math.max(now, readyAt) + GameConfig.Training.cooldown

	local gained = EconomyService.addStrength(player, GameConfig.trainingGain(data.trainingLevel))
	popupRemote:FireClient(player, "Strength", `+{abbreviate(gained)}`, anchor.Position + Vector3.new(0, 3, 0))
end

local function onUpgrade(player: Player): Types.ActionResult
	local data = DataService.get(player)
	if not data then
		return { ok = false, message = "Your data is still loading." }
	end
	local level = data.trainingLevel
	if level >= GameConfig.Training.maxLevel then
		return { ok = false, message = "Training is already at max level!" }
	end
	local cost = GameConfig.trainingCost(level)
	if not EconomyService.trySpend(player, cost) then
		return { ok = false, message = `You need ${abbreviate(cost)} to upgrade training.` }
	end
	data.trainingLevel = level + 1
	DataService.changed(player, "trainingLevel")
	refreshSign(player)
	return { ok = true, message = `Training upgraded to level {level + 1}!` }
end

-- Lifecycle -------------------------------------------------------------------
function TrainingService.init()
	popupRemote = Remotes.event("Popup")
	Remotes.event("TrainHit").OnServerEvent:Connect(onTrainHit)
	Remotes.func("UpgradeTraining").OnServerInvoke = onUpgrade
end

function TrainingService.start()
	-- RebirthService resets trainingLevel directly, so the signs compare it once a second.
	task.spawn(function()
		while true do
			task.wait(1)
			for _, player in Players:GetPlayers() do
				refreshSign(player)
			end
		end
	end)
end

function TrainingService.onPlayerReady(player: Player)
	nextHitAt[player] = 0
	removeSign(player)
	local anchor = getAnchor(player)
	if anchor then
		signs[player] = createSign(anchor)
		refreshSign(player)
	end
end

function TrainingService.onPlayerLeaving(player: Player)
	nextHitAt[player] = nil
	removeSign(player)
end

return TrainingService
