--!strict
-- The scheduled Meteor Fossil boss: spawn, shared HP, rewards by contribution.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetLibrary = require(Shared.assets.AssetLibrary)
local GameConfig = require(Shared.GameConfig)
local RarityLook = require(Shared.RarityLook)
local Reach = require(Shared.Reach)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)
local DiggingService = require(script.Parent.DiggingService)
local EconomyService = require(script.Parent.EconomyService)
local PenService = require(script.Parent.PenService)
local world = script.Parent.Parent.world
local MapPlacer = require(world.MapPlacer)
local MeteorFactory = require(world.MeteorFactory)
local MeteorLayout = require(world.MeteorLayout)
local OpenGround = require(world.OpenGround)

local TARGET_ID = "BOSS"
local TICK = 0.25 -- also the HP broadcast throttle
local TOOL_STEP = 0.25 -- extra damage per tool tier: 1 with the first tool, 2.25 with the last
local BOSS_ZONE = 1
local PLAYER_CLEARANCE = 3 -- it never lands closer than this to a player
local CASH_PER_FULL_SHARE = 40 -- times the base loot value of the player's best zone
local MIN_FULL_SHARE = 0.1 -- share of hpPerPlayer needed for loot and the dino roll
local MAX_LOOT = 3
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc" }

type Boss = {
	model: Model,
	position: Vector3,
	hp: number,
	maxHp: number,
	endsAt: number,
	damageBy: { [number]: number },
	nextHitAt: { [number]: number },
	dirty: boolean,
	fill: Frame,
	hpLabel: TextLabel,
	timeLabel: TextLabel,
}

local MeteorBossService = {}

local random = Random.new()
local boss: Boss? = nil
local nextAt = 0
local stateRemote: RemoteEvent
local toastRemote: RemoteEvent
local hitRemote: RemoteEvent
local brokenRemote: RemoteEvent

local function abbreviate(value: number): string
	local index = 1
	while value >= 1000 and index < #SUFFIXES do
		value /= 1000
		index += 1
	end
	return `{if index == 1 then math.floor(value) else math.floor(value * 10) / 10}{SUFFIXES[index]}`
end

local function currentState(): { active: boolean, hp: number, maxHp: number, endsAt: number, nextAt: number }
	return {
		active = boss ~= nil,
		hp = if boss then math.ceil(boss.hp) else 0,
		maxHp = if boss then boss.maxHp else 0,
		endsAt = if boss then boss.endsAt else 0,
		nextAt = nextAt,
	}
end

-- HP bar ----------------------------------------------------------------------
local function makeLabel(parent: Instance, y: number, height: number, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Position = UDim2.fromScale(0, y)
	label.Size = UDim2.fromScale(1, height)
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.TextColor3 = color
	label.ZIndex = 3
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 2.5
	stroke.Color = Color3.fromRGB(40, 15, 45)
	stroke.Parent = label
	label.Parent = parent
	return label
end

local function makeBar(parent: Instance, y: number, height: number, color: Color3): Frame
	local bar = Instance.new("Frame")
	bar.Position = UDim2.fromScale(0, y)
	bar.Size = UDim2.fromScale(1, height)
	bar.BackgroundColor3 = color
	bar.BorderSizePixel = 0
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.35, 0)
	corner.Parent = bar
	bar.Parent = parent
	return bar
end

local function createBillboard(model: Model, adornee: BasePart, topY: number): (Frame, TextLabel, TextLabel)
	local gui = Instance.new("BillboardGui")
	gui.Name = "BossBar"
	gui.Adornee = adornee
	gui.Size = UDim2.fromScale(30, 9)
	gui.StudsOffsetWorldSpace = Vector3.new(0, topY - adornee.Position.Y + 6, 0)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = 500
	makeLabel(gui, 0, 0.4, Color3.fromRGB(255, 130, 205)).Text = "METEOR FOSSIL"
	local back = makeBar(gui, 0.42, 0.32, Color3.fromRGB(45, 25, 55))
	local fill = makeBar(back, 0, 1, Color3.fromRGB(255, 70, 120))
	fill.ZIndex = 2
	local hpLabel = makeLabel(back, 0.1, 0.8, Color3.new(1, 1, 1))
	local timeLabel = makeLabel(gui, 0.77, 0.23, Color3.fromRGB(255, 230, 150))
	gui.Parent = model
	return fill, hpLabel, timeLabel
end

local function refreshHp(current: Boss)
	local hp = math.ceil(current.hp)
	current.fill.Size = UDim2.fromScale(math.clamp(current.hp / current.maxHp, 0, 1), 1)
	current.hpLabel.Text = `{hp} / {current.maxHp}`
	current.model:SetAttribute("Hp", hp)
end

local function refreshTimer(current: Boss)
	local left = math.max(current.endsAt - os.time(), 0)
	current.timeLabel.Text = string.format("Leaves in %d:%02d", left // 60, left % 60)
end

-- Rewards ---------------------------------------------------------------------
local function bestZone(strength: number): Types.ZoneDef
	local best = GameConfig.Zones[1]
	for _, zone in GameConfig.Zones do
		if strength >= zone.strengthReq and zone.id > best.id then
			best = zone
		end
	end
	return best
end

-- Returns true if stashed, false if sold because the stash is full.
local function giveLoot(player: Player, data: Types.PlayerData, zoneId: number): boolean
	local weights = {}
	for _, def in GameConfig.Mutations do
		table.insert(weights, if def.rank == 1 then 0 else def.weight) -- boss loot is never plain
	end
	local mutation = GameConfig.Mutations[GameConfig.rollIndex(weights, random)].id
	local item = GameConfig.makeLoot(DataService.newUid(), "Amber", zoneId, mutation, "Giant")
	if #data.stash < GameConfig.Stash.capacity then
		table.insert(data.stash, item)
		DataService.changed(player, "stash")
		return true
	end
	EconomyService.addCash(player, item.value, true)
	return false
end

local function rollDino(player: Player)
	if random:NextNumber() >= GameConfig.Boss.dinoChance then
		return
	end
	local def = GameConfig.DinoById[GameConfig.BossDinoId]
	local record: Types.DinoRecord = { uid = DataService.newUid(), id = def.id, mutation = "Normal", size = "Normal" }
	if PenService.isFull(player) or not PenService.addDino(player, record) then
		toastRemote:FireClient(player, `{def.name} wanted to join you, but your pen is full!`, "bad")
		return
	end
	toastRemote:FireAllClients(`{player.DisplayName} got a {def.name} from the Meteor Fossil!`, "good")
end

local function reward(player: Player, damage: number)
	local data = DataService.get(player)
	if not data then
		return
	end
	-- maxHp grows with the player count, so 1 means "did one player's part" on any server.
	local share = damage / GameConfig.Boss.hpPerPlayer
	local zone = bestZone(data.strength)
	local base = math.max(1, math.floor(zone.baseValue * CASH_PER_FULL_SHARE * share))
	local cash = EconomyService.addCash(player, base, true)
	if share < MIN_FULL_SHARE then
		toastRemote:FireClient(player, `Meteor Fossil reward: ${abbreviate(cash)}. Hit it more for loot!`, "info")
		return
	end
	local count = math.min(1 + math.floor(share), MAX_LOOT)
	local sold = 0
	for _ = 1, count do
		if not giveLoot(player, data, zone.id) then
			sold += 1
		end
	end
	local soldNote = if sold > 0 then ` ({sold} sold, stash full)` else ""
	toastRemote:FireClient(player, `Meteor Fossil reward: ${abbreviate(cash)} and {count} loot{soldNote}!`, "good")
	rollDino(player)
end

-- Fight -----------------------------------------------------------------------
local function finish(current: Boss, defeated: boolean)
	boss = nil -- first, so nothing below can hit or end it twice
	DiggingService.unregisterTarget(TARGET_ID)
	DiggingService.release(BOSS_ZONE)
	current.model:Destroy()
	stateRemote:FireAllClients(currentState())
	if not defeated then
		toastRemote:FireAllClients("The Meteor Fossil burned away. Try again next time!", "bad")
		return
	end
	brokenRemote:FireAllClients(TARGET_ID, current.position, "Normal")
	toastRemote:FireAllClients("The Meteor Fossil was smashed!", "good")
	for userId, damage in current.damageBy do
		local player = Players:GetPlayerByUserId(userId)
		if player then
			task.spawn(reward, player, damage) -- one player's error must not cost the others
		end
	end
end

local function onHit(player: Player, damage: number, position: Vector3)
	local current = boss
	local data = DataService.get(player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not current or not data or not character or not humanoid or humanoid.Health <= 0 then
		return
	end
	local from = character:GetPivot().Position
	if Reach.surface(from, current.position, GameConfig.Boss.radius) > GameConfig.Boss.range + Reach.SERVER_GRACE then
		return
	end
	local tool = GameConfig.tool(data.equippedTool) or GameConfig.Tools[1]
	local now = os.clock()
	local readyAt = current.nextHitAt[player.UserId] or 0
	if now < readyAt - tool.cooldown * 0.25 then
		return
	end
	current.nextHitAt[player.UserId] = math.max(now, readyAt) + tool.cooldown

	-- Capped by tool tier, never by strength: nobody can one-shot the boss.
	local dealt = math.min(damage, 1 + (tool.order - 1) * TOOL_STEP, current.hp)
	if not (dealt > 0) then
		return
	end
	current.hp -= dealt
	current.damageBy[player.UserId] = (current.damageBy[player.UserId] or 0) + dealt
	current.dirty = true
	hitRemote:FireAllClients(TARGET_ID, position, dealt, player.UserId)
	if current.hp <= 0 then
		finish(current, true)
	end
end

-- A spot in Amber Meadow off the trail, or nil while someone is standing in every good one.
local function landingSpot(): Vector3?
	local centre = GameConfig.zoneCenterZ(BOSS_ZONE)
	local people: { MeteorLayout.Point } = {}
	for _, player in Players:GetPlayers() do
		local character = player.Character
		if character then
			local position = character:GetPivot().Position
			table.insert(people, { x = position.X, z = position.Z - centre })
		end
	end
	local radius = GameConfig.Boss.radius
	local stage = MapPlacer.stage(BOSS_ZONE)
	local spot = OpenGround.clearing(stage, radius, DiggingService.circles(BOSS_ZONE), people, function()
		return random:NextNumber()
	end)
	for _, person in people do
		local dx, dz = person.x - spot.x, person.z - spot.z
		if math.sqrt(dx * dx + dz * dz) < radius + PLAYER_CLEARANCE then
			return nil
		end
	end
	return Vector3.new(spot.x, 0, centre + spot.z)
end

local function buildModel(ground: Vector3): Model
	local model: Model = AssetLibrary.get("Boss_MeteorFossil")
	if not AssetLibrary.hasImported("Boss_MeteorFossil") then
		local extents = model:GetExtentsSize()
		model:ScaleTo(model:GetScale() * GameConfig.Boss.radius * 2 / math.max(extents.X, extents.Z))
	end
	-- Models face -Z; turn it round to face players arriving from the hub.
	model:PivotTo(CFrame.new(ground) * CFrame.Angles(0, math.pi, 0))
	MeteorFactory.collide(model, ground, GameConfig.Boss.radius, GameConfig.Boss.height)
	model:SetAttribute("Radius", GameConfig.Boss.radius)
	model:SetAttribute("Height", GameConfig.Boss.height)
	return model
end

local function begin()
	local worldFolder = Workspace:FindFirstChild("World")
	local anchor = worldFolder and worldFolder:FindFirstChild("BossAnchor")
	if not worldFolder or not anchor or not anchor:IsA("BasePart") then
		nextAt = os.time() + GameConfig.Boss.intervalSeconds
		warn("[MeteorBossService] Workspace.World.BossAnchor is missing; skipping this boss")
		return
	end
	local ground = landingSpot()
	if not ground then
		return -- tried again on the next tick
	end
	nextAt = os.time() + GameConfig.Boss.intervalSeconds
	DiggingService.reserve(BOSS_ZONE, ground, GameConfig.Boss.radius)
	anchor.CFrame = CFrame.new(ground + Vector3.new(0, anchor.Size.Y / 2, 0))

	local model = buildModel(ground)
	local maxHp = GameConfig.Boss.hpPerPlayer * math.max(#Players:GetPlayers(), 1)
	model:SetAttribute("NodeId", TARGET_ID)
	model:SetAttribute("ZoneId", BOSS_ZONE)
	model:SetAttribute("Kind", "Fossil")
	model:SetAttribute("Mutation", "Normal")
	model:SetAttribute("Size", "Normal")
	model:SetAttribute("MaxHp", maxHp)
	local fill, hpLabel, timeLabel = createBillboard(model, anchor, ground.Y + GameConfig.Boss.height)
	local current: Boss = {
		model = model,
		position = ground,
		hp = maxHp,
		maxHp = maxHp,
		endsAt = os.time() + GameConfig.Boss.durationSeconds,
		damageBy = {},
		nextHitAt = {},
		dirty = false,
		fill = fill,
		hpLabel = hpLabel,
		timeLabel = timeLabel,
	}
	refreshHp(current)
	refreshTimer(current)
	CollectionService:AddTag(model, "DigNode") -- lets clients target it like any node
	RarityLook.mark(model, "Loot", RarityLook.boss())
	model.Parent = worldFolder
	boss = current
	DiggingService.registerTarget(TARGET_ID, onHit)
	stateRemote:FireAllClients(currentState())
	toastRemote:FireAllClients("A Meteor Fossil crashed into Amber Meadow! Smash it together!", "info")
end

-- Lifecycle -------------------------------------------------------------------
function MeteorBossService.init()
	stateRemote = Remotes.event("BossState")
	toastRemote = Remotes.event("Toast")
	hitRemote = Remotes.event("NodeHit")
	brokenRemote = Remotes.event("NodeBroken")
	nextAt = os.time() + GameConfig.Boss.firstDelaySeconds
end

function MeteorBossService.start()
	task.spawn(function()
		while true do
			task.wait(TICK)
			local current = boss
			if not current then
				if os.time() >= nextAt then
					begin()
				end
			elseif os.time() >= current.endsAt then
				finish(current, false)
			else
				refreshTimer(current)
				if current.dirty then
					current.dirty = false
					refreshHp(current)
					stateRemote:FireAllClients(currentState())
				end
			end
		end
	end)
end

function MeteorBossService.onPlayerReady(player: Player)
	stateRemote:FireClient(player, currentState())
end

return MeteorBossService
