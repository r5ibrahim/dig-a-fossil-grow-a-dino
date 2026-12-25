--!strict
-- Dig nodes: spawning, swings, damage, breaking. Also routes swings at registered targets (the boss).
-- Nodes are tracked in `nodes`, never by tag, so DigNode models made elsewhere are left alone.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetLibrary = require(Shared.assets.AssetLibrary)
local GameConfig = require(Shared.GameConfig)
local RarityLook = require(Shared.RarityLook)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local CarryService = require(script.Parent.CarryService)
local CombatTrapService = require(script.Parent.CombatTrapService)
local DataService = require(script.Parent.DataService)
local EconomyService = require(script.Parent.EconomyService)

type Node = {
	id: string,
	zone: number,
	kind: Types.LootKind,
	mutation: string,
	size: string,
	hp: number,
	maxHp: number,
	position: Vector3,
	model: Model,
	fill: Frame,
	damage: { [number]: number }, -- UserId -> damage dealt
}
type TargetHandler = (player: Player, damage: number, position: Vector3) -> ()
type Target = { handler: TargetHandler, model: Model? }

local COOLDOWN_TOLERANCE = 0.08
local LATENCY_STUDS = 3
local ZONE_STRENGTH_BONUS = 0.15 -- extra strength per hit for each zone past the first
local WEAK_TOAST_INTERVAL = 2
local REWARD_RANGE = 70 -- a damager further away than this loses the claim
local NODE_SPACING = 22
local EDGE_MARGIN = 10
local LANDMARK_SPACING = 24
local PLACE_ATTEMPTS = 25
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi" }

local nodes: { [string]: Node } = {}
local targets: { [string]: Target } = {}
local nextSwing: { [Player]: number } = {}
local lastWeakToast: { [Player]: number } = {}
local nodeCounter = 0
local random = Random.new()

local nodeHit = Remotes.event("NodeHit")
local nodeBroken = Remotes.event("NodeBroken")
local popup = Remotes.event("Popup")
local toast = Remotes.event("Toast")

local DiggingService = {}

local function short(value: number): string
	local index = 1
	while value >= 1000 and index < #SUFFIXES do
		value /= 1000
		index += 1
	end
	local text = if index == 1 or value >= 100 then string.format("%.0f", value) else string.format("%.1f", value)
	return text .. SUFFIXES[index]
end

local function livingRoot(player: Player): BasePart?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function flatDistance(a: Vector3, b: Vector3): number
	return Vector2.new(a.X - b.X, a.Z - b.Z).Magnitude
end

-- Spawning ------------------------------------------------------------------
local function spawnArea(zoneId: number): BasePart?
	local zones = Workspace:WaitForChild("World"):WaitForChild("Zones")
	local zoneFolder = zones:FindFirstChild(`Zone_{zoneId}`)
	local area = zoneFolder and zoneFolder:FindFirstChild("SpawnArea")
	return if area and area:IsA("BasePart") then area else nil
end

local function pickPosition(zoneId: number, area: BasePart): Vector3
	local landmarks: { Vector3 } = {}
	local function addLandmark(landmark: Instance?)
		if landmark and landmark:IsA("BasePart") then
			table.insert(landmarks, landmark.Position)
		end
	end
	addLandmark(area.Parent and area.Parent:FindFirstChild("Entry"))
	addLandmark(Workspace:WaitForChild("World"):FindFirstChild("BossAnchor"))

	local top = area.Position.Y + area.Size.Y / 2
	local halfX = math.max(area.Size.X / 2 - EDGE_MARGIN, 0)
	local halfZ = math.max(area.Size.Z / 2 - EDGE_MARGIN, 0)
	local best, bestScore = Vector3.new(area.Position.X, top, area.Position.Z), -math.huge
	for _ = 1, PLACE_ATTEMPTS do
		local x = area.Position.X + random:NextNumber(-halfX, halfX)
		local z = area.Position.Z + random:NextNumber(-halfZ, halfZ)
		local candidate = Vector3.new(x, top, z)
		local score = math.huge -- 1 or more means every spacing rule is met
		for _, node in nodes do
			if node.zone == zoneId then
				score = math.min(score, flatDistance(candidate, node.position) / NODE_SPACING)
			end
		end
		for _, landmark in landmarks do
			score = math.min(score, flatDistance(candidate, landmark) / LANDMARK_SPACING)
		end
		if score >= 1 then
			return candidate
		elseif score > bestScore then
			best, bestScore = candidate, score
		end
	end
	return best
end

local function buildLabel(model: Model, name: string, color: Color3): Frame
	local boxCFrame, boxSize = model:GetBoundingBox()
	local primary = model.PrimaryPart
	local top = boxCFrame.Position.Y + boxSize.Y / 2
	local gui = Instance.new("BillboardGui")
	gui.Name = "HealthBar"
	gui.Size = UDim2.fromScale(8, 2)
	gui.StudsOffsetWorldSpace = Vector3.new(0, top + 1.8 - (if primary then primary.Position.Y else 0), 0)
	gui.MaxDistance = 70
	gui.LightInfluence = 0
	if primary then
		gui.Adornee = primary
	end

	local label = Instance.new("TextLabel")
	label.Name = "NodeName"
	label.Size = UDim2.fromScale(1, 0.55)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.FredokaOne
	label.Text = name
	label.TextColor3 = color
	label.TextScaled = true
	label.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 2
	stroke.Parent = label

	local back = Instance.new("Frame")
	back.Name = "Bar"
	back.AnchorPoint = Vector2.new(0.5, 1)
	back.Position = UDim2.fromScale(0.5, 1)
	back.Size = UDim2.fromScale(0.8, 0.32)
	back.BackgroundColor3 = Color3.fromRGB(35, 30, 40)
	back.BorderSizePixel = 0
	back.Parent = gui
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.Size = UDim2.fromScale(1, 1)
	fill.BackgroundColor3 = Color3.fromRGB(95, 220, 95)
	fill.BorderSizePixel = 0
	fill.Parent = back
	for _, frame in { back, fill } do
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = frame
	end
	gui.Parent = model
	return fill
end

local function rollMutation(): string
	local weights = {}
	for index, def in GameConfig.Mutations do
		weights[index] = def.weight
	end
	return GameConfig.Mutations[GameConfig.rollIndex(weights, random)].id
end

local function rollSize(): Types.SizeDef
	local weights = {}
	for index, def in GameConfig.Sizes do
		weights[index] = def.weight
	end
	return GameConfig.Sizes[GameConfig.rollIndex(weights, random)]
end

local function spawnNode(zoneId: number, area: BasePart)
	nodeCounter += 1
	local id = `node_{nodeCounter}`
	local kind: Types.LootKind = if random:NextNumber() < GameConfig.AmberChance then "Amber" else "Fossil"
	local mutation = rollMutation()
	local size = rollSize()
	local maxHp = math.floor(GameConfig.Zones[zoneId].nodeHp * size.scale ^ 2)
	local position = pickPosition(zoneId, area)

	local model: Model = AssetLibrary.node(kind, mutation)
	model.Name = id
	model:ScaleTo(model:GetScale() * size.scale)
	model:PivotTo(CFrame.new(position) * CFrame.Angles(0, random:NextNumber(0, 2 * math.pi), 0))
	model:SetAttribute("NodeId", id)
	model:SetAttribute("ZoneId", zoneId)
	model:SetAttribute("Kind", kind)
	model:SetAttribute("Mutation", mutation)
	model:SetAttribute("Size", size.id)
	model:SetAttribute("Hp", maxHp)
	model:SetAttribute("MaxHp", maxHp)
	local name = CarryService.describe(kind, mutation, size.id)
	local fill = buildLabel(model, name, GameConfig.mutation(mutation).color)
	CollectionService:AddTag(model, "DigNode")
	RarityLook.mark(model, "Loot", RarityLook.loot(kind, mutation, size.id))
	if mutation ~= "Normal" then
		CollectionService:AddTag(model, "MutationVfx")
	end
	nodes[id] = {
		id = id,
		zone = zoneId,
		kind = kind,
		mutation = mutation,
		size = size.id,
		hp = maxHp,
		maxHp = maxHp,
		position = position,
		model = model,
		fill = fill,
		damage = {},
	}
	model.Parent = Workspace:WaitForChild("World"):WaitForChild("Nodes")
end

-- Breaking ------------------------------------------------------------------
local function topDamager(node: Node): Player?
	local best: Player? = nil
	local bestDamage = 0
	for userId, damage in node.damage do
		local player = Players:GetPlayerByUserId(userId)
		local root = if player then livingRoot(player) else nil
		if root and damage > bestDamage and flatDistance(root.Position, node.position) <= REWARD_RANGE then
			best, bestDamage = player, damage
		end
	end
	return best
end

local function breakNode(node: Node)
	nodes[node.id] = nil
	node.model:Destroy()
	nodeBroken:FireAllClients(node.id, node.position, node.mutation)
	task.delay(GameConfig.Dig.respawnSeconds, function()
		local area = spawnArea(node.zone)
		if area then
			spawnNode(node.zone, area)
		end
	end)

	local item = GameConfig.makeLoot(DataService.newUid(), node.kind, node.zone, node.mutation, node.size)
	local winner = topDamager(node)
	if winner then
		local name = CarryService.describe(node.kind, node.mutation, node.size)
		popup:FireClient(winner, "Excavated", `{name} excavated!`, node.position)
	end
	if not winner or not CarryService.give(winner, item) then
		CarryService.spawnDrop(item, node.position)
	end
end

-- Swinging ------------------------------------------------------------------
-- A target is a DigNode model with a matching NodeId; BossAnchor stands in when there is none.
local function targetPosition(nodeId: string, target: Target): Vector3?
	local model = target.model
	if model and model:IsDescendantOf(Workspace) then
		return model:GetPivot().Position
	end
	for _, tagged in CollectionService:GetTagged("DigNode") do
		if tagged:IsA("Model") and tagged:GetAttribute("NodeId") == nodeId then
			target.model = tagged
			return tagged:GetPivot().Position
		end
	end
	local anchor = Workspace:WaitForChild("World"):FindFirstChild("BossAnchor")
	return if anchor and anchor:IsA("BasePart") then anchor.Position else nil
end

local function canSwing(player: Player): boolean
	return player:GetAttribute("EquippedSlot") == 1
		and not player:GetAttribute("Trapped")
		and not CombatTrapService.isStunned(player)
		and CarryService.getItem(player) == nil
end

local function warnTooWeak(player: Player, required: number, now: number)
	if now - (lastWeakToast[player] or -math.huge) >= WEAK_TOAST_INTERVAL then
		lastWeakToast[player] = now
		toast:FireClient(player, `Too weak! You need {short(required)} strength to dig here.`, "bad")
	end
end

local function hitNode(player: Player, node: Node, damage: number)
	nodeHit:FireAllClients(node.id, node.position, damage, player.UserId)
	local dealt = math.min(damage, node.hp)
	node.hp -= dealt
	node.damage[player.UserId] = (node.damage[player.UserId] or 0) + dealt
	if node.hp <= 0 then
		breakNode(node)
	else
		node.model:SetAttribute("Hp", node.hp)
		node.fill.Size = UDim2.fromScale(node.hp / node.maxHp, 1)
	end
end

local function onSwing(player: Player, nodeId: unknown)
	if typeof(nodeId) ~= "string" or #nodeId > 64 then
		return
	end
	local node: Node? = nodes[nodeId]
	local target: Target? = targets[nodeId]
	local data = DataService.get(player)
	local root = livingRoot(player)
	local tool = if data then GameConfig.tool(data.equippedTool) else nil
	if not data or not root or not tool or not canSwing(player) then
		return
	end
	local now = os.clock()
	local ready = nextSwing[player] or 0
	if now < ready - COOLDOWN_TOLERANCE then
		return
	end

	local position: Vector3? = nil
	local range, zoneId = GameConfig.Boss.range, 1
	if target then
		position = targetPosition(nodeId, target)
	elseif node then
		position = node.position
		range = GameConfig.Dig.range + (GameConfig.size(node.size).scale - 1) * 4
		zoneId = node.zone
	end
	if not position or flatDistance(root.Position, position) > range + LATENCY_STUDS then
		return
	end
	local required = GameConfig.Zones[zoneId].strengthReq
	if data.strength < required then
		warnTooWeak(player, required, now)
		return
	end

	-- Counting from the previous slot keeps the tolerance from raising the long-term swing rate.
	nextSwing[player] = math.max(ready, now) + tool.cooldown
	local damage = GameConfig.digDamage(tool.power, data.strength)
	local gain = tool.strengthGain * (1 + (zoneId - 1) * ZONE_STRENGTH_BONUS)
	local gained = EconomyService.addStrength(player, gain)
	popup:FireClient(player, "Strength", `+{short(gained)}`, position)
	if target then
		target.handler(player, damage, position) -- the owner fires NodeHit and NodeBroken itself
	elseif node then
		hitNode(player, node, damage)
	end
end

-- API -----------------------------------------------------------------------
function DiggingService.registerTarget(nodeId: string, handler: TargetHandler)
	targets[nodeId] = { handler = handler }
end

function DiggingService.unregisterTarget(nodeId: string)
	targets[nodeId] = nil
end

function DiggingService.init()
	Remotes.event("SwingTool").OnServerEvent:Connect(onSwing)
end

function DiggingService.start()
	for zoneId in GameConfig.Zones do
		local area = spawnArea(zoneId)
		if area then
			for _ = 1, GameConfig.World.nodesPerZone do
				spawnNode(zoneId, area)
			end
		else
			warn(`[DiggingService] Zone_{zoneId} has no SpawnArea`)
		end
	end
end

function DiggingService.onPlayerLeaving(player: Player)
	nextSwing[player] = nil
	lastWeakToast[player] = nil
end

return DiggingService
