--!strict
-- The egg on each plot's incubator: display, feeding, evolving and hatching.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local AssetLibrary = require(Shared.assets.AssetLibrary)
local GameConfig = require(Shared.GameConfig)
local RarityLook = require(Shared.RarityLook)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)
local PenService = require(script.Parent.PenService)
local PlotService = require(script.Parent.PlotService)

local PEDESTAL_HEIGHT = 3 -- the Blender mesh; part-built pedestals set TopY on the anchor
local USE_RANGE = 75 -- covers the whole plot
local FEED_COOLDOWN = 0.2
local HATCH_COOLDOWN = 1
local SYNC_SECONDS = 0.5
local MAX_TIER = #GameConfig.Eggs

type Display = { model: Model, tier: number, mutation: string, xp: number, fill: Frame, xpLabel: TextLabel }
type Session = { display: Display?, nextFeed: number, nextHatch: number }

local IncubatorService = {}
local sessions: { [Player]: Session } = {}
local random = Random.new()

local function fail(message: string): Types.ActionResult
	return { ok = false, message = message }
end

local function findAnchor(player: Player): (Model?, BasePart?)
	local plot: Model? = PlotService.getPlot(player)
	local anchor = plot and plot:FindFirstChild("IncubatorAnchor")
	if anchor and anchor:IsA("BasePart") then
		return plot, anchor
	end
	return nil, nil
end

local function addLine(parent: Instance, y: number, height: number, text: string, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Position = UDim2.fromScale(0, y)
	label.Size = UDim2.fromScale(1, height)
	label.FontFace = Font.fromEnum(Enum.Font.FredokaOne)
	label.TextScaled = true
	label.Text = text
	label.TextColor3 = color
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 2
	stroke.Color = Color3.fromRGB(25, 20, 35)
	stroke.Parent = label
	label.Parent = parent
	return label
end

local function addCorner(parent: Instance)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = parent
end

local function addBillboard(model: Model, root: BasePart, def: Types.EggDef, mutation: string): (Frame, TextLabel)
	local bounds, size = model:GetBoundingBox()
	local gui = Instance.new("BillboardGui")
	gui.Name = "EggLabel"
	gui.Size = UDim2.fromScale(10, 4)
	gui.StudsOffsetWorldSpace = Vector3.new(0, bounds.Position.Y + size.Y / 2 - root.Position.Y + 2.6, 0)
	gui.MaxDistance = 120
	gui.LightInfluence = 0
	gui.Adornee = root

	if mutation ~= "Normal" then
		addLine(gui, 0, 0.22, mutation, GameConfig.mutation(mutation).color)
	end
	addLine(gui, 0.22, 0.32, def.name, Color3.new(1, 1, 1))
	addLine(gui, 0.54, 0.2, `Tier {def.tier}/{MAX_TIER}`, Color3.fromRGB(255, 225, 120))

	local bar = Instance.new("Frame")
	bar.Name = "XpBar"
	bar.Position = UDim2.fromScale(0.08, 0.77)
	bar.Size = UDim2.fromScale(0.84, 0.21)
	bar.BackgroundColor3 = Color3.fromRGB(35, 30, 50)
	bar.BorderSizePixel = 0
	addCorner(bar)
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.BackgroundColor3 = Color3.fromRGB(95, 225, 95)
	fill.BorderSizePixel = 0
	addCorner(fill)
	fill.Parent = bar
	local xpLabel = addLine(bar, 0.08, 0.84, "", Color3.new(1, 1, 1))
	xpLabel.ZIndex = 2
	bar.Parent = gui
	gui.Parent = root
	return fill, xpLabel
end

local SUFFIXES = { "", "K", "M", "B", "T", "Qa" }
local function compact(value: number): string
	local index = 1
	while value >= 1000 and index < #SUFFIXES do
		value /= 1000
		index += 1
	end
	return if index == 1 then tostring(math.floor(value)) else string.format("%.1f%s", value, SUFFIXES[index])
end

local function showXp(display: Display, xp: number)
	display.xp = xp
	if display.tier >= MAX_TIER then
		display.fill.Size = UDim2.fromScale(1, 1)
		display.xpLabel.Text = "MAX - ready to hatch!"
		return
	end
	local required = GameConfig.Eggs[display.tier].xpRequired
	display.fill.Size = UDim2.fromScale(math.clamp(xp / required, 0, 1), 1)
	display.xpLabel.Text = `{compact(xp)} / {compact(required)} XP`
end

local function buildDisplay(player: Player, plot: Model, anchor: BasePart, tier: number, mutation: string): Display
	local model: Model = AssetLibrary.egg(tier)
	local root = assert(model.PrimaryPart, `Egg model {tier} has no PrimaryPart`)
	local topY = anchor:GetAttribute("TopY")
	local height = if type(topY) == "number" then topY else PEDESTAL_HEIGHT
	local top = Vector3.new(0, height - anchor.Size.Y / 2, 0)
	model.Name = "IncubatorEgg"
	model:PivotTo(anchor.CFrame + top)
	model:SetAttribute("OwnerUserId", player.UserId)
	model:SetAttribute("Tier", tier)
	model:SetAttribute("Mutation", mutation)
	local fill, xpLabel = addBillboard(model, root, GameConfig.Eggs[tier], mutation)
	model:AddTag("EggModel")
	RarityLook.mark(model, "Egg", RarityLook.egg(tier))
	if mutation ~= "Normal" then
		model:AddTag("MutationVfx")
	end
	model.Parent = plot
	return { model = model, tier = tier, mutation = mutation, xp = -1, fill = fill, xpLabel = xpLabel }
end

-- Matches the world egg to the player's data. Also polled, because rebirth resets the egg elsewhere.
local function sync(player: Player)
	local session = sessions[player]
	local data: Types.PlayerData? = DataService.get(player)
	if not session or not data then
		return
	end
	local tier = math.clamp(data.eggTier, 1, MAX_TIER)
	local display = session.display
	if not display or display.tier ~= tier or display.mutation ~= data.eggMutation then
		local plot, anchor = findAnchor(player)
		if not plot or not anchor then
			return
		end
		local built = buildDisplay(player, plot, anchor, tier, data.eggMutation)
		if display then
			display.model:Destroy()
		end
		session.display = built
		display = built
	end
	if display and display.xp ~= data.eggXp then
		showXp(display, data.eggXp)
	end
end

local function trySync(player: Player) -- a display problem must never abort a feed or hatch
	xpcall(sync, function(err: unknown)
		warn(`[IncubatorService] could not show egg for {player.Name}: {err}`)
	end, player)
end

local function isNearIncubator(player: Player): boolean
	local _, anchor = findAnchor(player)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not anchor or not root or not root:IsA("BasePart") then
		return false
	end
	return (root.Position - anchor.Position).Magnitude <= USE_RANGE
end

local function inheritMutation(current: string, item: Types.LootItem): string
	local passes = item.kind == "Amber" or random:NextNumber() < GameConfig.FossilMutationTransferChance
	local outranks = GameConfig.mutation(item.mutation).rank > GameConfig.mutation(current).rank
	return if passes and outranks then item.mutation else current
end

local function feedEgg(player: Player, itemUid: unknown): Types.ActionResult
	if typeof(itemUid) ~= "string" or #itemUid > 64 then
		return fail("Invalid item.")
	end
	local session = sessions[player]
	local data: Types.PlayerData? = DataService.get(player)
	if not session or not data then
		return fail("Your data is still loading.")
	end
	local now = os.clock()
	if now < session.nextFeed then
		return fail("Slow down!")
	end
	session.nextFeed = now + FEED_COOLDOWN
	if not isNearIncubator(player) then
		return fail("Go to your incubator to feed the egg.")
	end
	if data.eggTier >= MAX_TIER then
		return fail("Your egg is fully evolved. Hatch it!")
	end

	local startTier = data.eggTier
	local tier, xp, mutation = startTier, data.eggXp, data.eggMutation
	local gained, eaten = 0, 0
	local kept: { Types.LootItem } = {}
	for _, item in data.stash do
		-- Once the egg is maxed the remaining items stay in the stash.
		if tier < MAX_TIER and (itemUid == "ALL" or item.uid == itemUid) then
			eaten += 1
			gained += item.xp
			xp += item.xp
			mutation = inheritMutation(mutation, item)
			while tier < MAX_TIER and xp >= GameConfig.Eggs[tier].xpRequired do
				xp -= GameConfig.Eggs[tier].xpRequired
				tier += 1
			end
		else
			table.insert(kept, item)
		end
	end
	if eaten == 0 then
		return fail(if itemUid == "ALL" then "Your stash is empty. Go dig!" else "That item isn't in your stash.")
	end

	data.stash = kept
	data.eggTier = tier
	data.eggXp = if tier >= MAX_TIER then 0 else xp
	data.eggMutation = mutation
	DataService.changed(player, "stash", "eggTier", "eggXp", "eggMutation")
	trySync(player)

	local evolved = tier > startTier
	Remotes.event("EggFed"):FireClient(player, { xp = gained, tier = tier, mutation = mutation, evolved = evolved })
	local _, anchor = findAnchor(player)
	if anchor then
		local position = anchor.Position + Vector3.new(0, PEDESTAL_HEIGHT + 3, 0)
		Remotes.event("Popup"):FireClient(player, "Xp", `+{compact(gained)} XP`, position)
	end
	return {
		ok = true,
		message = if evolved then `Your egg evolved into a {GameConfig.Eggs[tier].name}!` else nil,
	}
end

local function rollDino(tier: number, mutation: string): Types.DinoRecord
	local pool = GameConfig.hatchPool(tier)
	local weights, sizeWeights = {}, {}
	for index, entry in pool do
		weights[index] = entry.weight
	end
	for index, size in GameConfig.Sizes do
		sizeWeights[index] = size.weight
	end
	return {
		uid = DataService.newUid(),
		id = pool[GameConfig.rollIndex(weights, random)].id,
		mutation = mutation,
		size = GameConfig.Sizes[GameConfig.rollIndex(sizeWeights, random)].id,
	}
end

local function hatchEgg(player: Player): Types.ActionResult
	local session = sessions[player]
	local data: Types.PlayerData? = DataService.get(player)
	if not session or not data then
		return fail("Your data is still loading.")
	end
	local now = os.clock()
	if now < session.nextHatch then
		return fail("Slow down!")
	end
	session.nextHatch = now + HATCH_COOLDOWN
	if not isNearIncubator(player) then
		return fail("Go to your incubator to hatch the egg.")
	end
	-- Without this, hatching and selling the free starter egg would be unlimited cash.
	if data.eggTier <= 1 and data.eggXp <= 0 then
		return fail("Feed your egg before hatching it.")
	end
	if PenService.isFull(player) then
		return fail("Your pen is full. Sell a dino or buy a slot.")
	end
	local record = rollDino(math.clamp(data.eggTier, 1, MAX_TIER), data.eggMutation)
	if not PenService.addDino(player, record) then
		return fail("Your pen is full. Sell a dino or buy a slot.")
	end
	data.eggTier = 1
	data.eggXp = 0
	data.eggMutation = "Normal"
	DataService.changed(player, "eggTier", "eggXp", "eggMutation")
	trySync(player)
	Remotes.event("Hatched"):FireClient(player, record)
	return { ok = true } -- no message: the client reveals the result
end

function IncubatorService.init()
	Remotes.func("FeedEgg").OnServerInvoke = feedEgg
	Remotes.func("HatchEgg").OnServerInvoke = hatchEgg
end

function IncubatorService.start()
	task.spawn(function()
		while true do
			task.wait(SYNC_SECONDS)
			for player in sessions do
				trySync(player)
			end
		end
	end)
end

function IncubatorService.onPlayerReady(player: Player)
	sessions[player] = { display = nil, nextFeed = 0, nextHatch = 0 }
	trySync(player)
end

-- Runs just before PlotService releases the plot, so the next owner starts with a clear pedestal.
function IncubatorService.onPlayerLeaving(player: Player)
	local session = sessions[player]
	sessions[player] = nil
	if session and session.display then
		session.display.model:Destroy()
	end
end

return IncubatorService
