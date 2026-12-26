--!strict
-- Meteors (DigNode models): spawning, swings, damage, breaking. Also routes swings at registered targets
-- (the boss). Meteors are tracked in `nodes`, never by tag, so DigNode models made elsewhere are left alone.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared.GameConfig)
local MeteorShapes = require(Shared.MeteorShapes)
local RarityLook = require(Shared.RarityLook)
local Reach = require(Shared.Reach)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local CarryService = require(script.Parent.CarryService)
local CombatTrapService = require(script.Parent.CombatTrapService)
local DataService = require(script.Parent.DataService)
local EconomyService = require(script.Parent.EconomyService)
local world = script.Parent.Parent.world
local MapPlacer = require(world.MapPlacer)
local MeteorFactory = require(world.MeteorFactory)
local MeteorLayout = require(world.MeteorLayout)
local MeteorSpots = require(world.MeteorSpots)
local MeteorWorld = require(world.MeteorWorld)

type Node = {
	id: string,
	zone: number,
	kind: Types.LootKind,
	mutation: string,
	size: string,
	hp: number,
	maxHp: number,
	position: Vector3, -- ground centre
	radius: number,
	height: number,
	model: Model,
	fill: Frame,
	damage: { [number]: number }, -- UserId -> damage dealt
}
type TargetHandler = (player: Player, damage: number, position: Vector3) -> ()
type Target = { handler: TargetHandler, model: Model? }

local COOLDOWN_TOLERANCE = 0.08
local ZONE_STRENGTH_BONUS = 0.15 -- extra strength per hit for each zone past the first
local WEAK_TOAST_INTERVAL = 2
local REWARD_RANGE = 70 -- a damager further away than this loses the claim
local RETRY_SECONDS = 4 -- when there is no room to respawn yet
local DROP_MARGIN = 2.5 -- loot lands this far out from the meteor's side
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi" }

local nodes: { [string]: Node } = {}
local targets: { [string]: Target } = {}
local nextSwing: { [Player]: number } = {}
local lastWeakToast: { [Player]: number } = {}
local nodeCounter = 0
local random = Random.new()
local blocked: { [number]: MeteorLayout.Obstacle } = {} -- zone -> ground kept free (the boss)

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
local function rng(): number
	return random:NextNumber()
end

local function circlesOf(zoneId: number): { MeteorLayout.Circle }
	local centre = GameConfig.zoneCenterZ(zoneId)
	local circles: { MeteorLayout.Circle } = {}
	for _, node in nodes do
		if node.zone == zoneId then
			table.insert(circles, { x = node.position.X, z = node.position.Z - centre, r = node.radius })
		end
	end
	return circles
end

local function spawnNode(zoneId: number, meteor: MeteorSpots.Meteor)
	nodeCounter += 1
	local id = `node_{nodeCounter}`
	local kind: Types.LootKind = if random:NextNumber() < GameConfig.AmberChance then "Amber" else "Fossil"
	local mutation = MeteorWorld.rollMutation(random)
	local size = GameConfig.Sizes[meteor.size]
	local maxHp = math.floor(GameConfig.Zones[zoneId].nodeHp * size.hpMult)
	local position = Vector3.new(meteor.x, 0, GameConfig.zoneCenterZ(zoneId) + meteor.z)

	local text = `{CarryService.describe(kind, mutation, size.id)} Meteor`
	local color = GameConfig.mutation(mutation).color
	local model, fill = MeteorFactory.build(zoneId, kind, mutation, meteor, position, text, color, random)
	model.Name = id
	model:SetAttribute("NodeId", id)
	model:SetAttribute("ZoneId", zoneId)
	model:SetAttribute("Kind", kind)
	model:SetAttribute("Mutation", mutation)
	model:SetAttribute("Size", size.id)
	model:SetAttribute("Hp", maxHp)
	model:SetAttribute("MaxHp", maxHp)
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
		radius = meteor.r,
		height = meteor.h,
		model = model,
		fill = fill,
		damage = {},
	}
	model.Parent = Workspace:WaitForChild("World"):WaitForChild("Nodes")
end

local function fillZone(zoneId: number)
	local wanted = {}
	for index = 1, GameConfig.Meteors.perStage do
		wanted[index] = MeteorWorld.rollSize(random)
	end
	local shapes = MeteorShapes.get(zoneId)
	local stage = MapPlacer.stage(zoneId)
	local obstacles = MeteorWorld.obstacles(zoneId, blocked[zoneId])
	for _, meteor in MeteorSpots.fill(stage, MeteorWorld.rules(), shapes, wanted, rng, obstacles) do
		spawnNode(zoneId, meteor)
	end
end

-- Brings one meteor back somewhere free, waiting while players or loot are in the way.
local function respawn(zoneId: number)
	local shapes = MeteorShapes.get(zoneId)
	local stage = MapPlacer.stage(zoneId)
	local circles, obstacles = circlesOf(zoneId), MeteorWorld.obstacles(zoneId, blocked[zoneId])
	local size = MeteorWorld.rollSize(random)
	local meteor = MeteorSpots.spot(stage, circles, obstacles, MeteorWorld.rules(), shapes, size, rng)
	if meteor then
		spawnNode(zoneId, meteor)
	else
		task.delay(RETRY_SECONDS, respawn, zoneId)
	end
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

-- The point just outside the meteor on the digger's side, where they can grab what falls out.
local function besides(node: Node, digger: Player): Vector3
	local root = livingRoot(digger)
	local towards = if root then (root.Position - node.position) * Vector3.new(1, 0, 1) else Vector3.zAxis
	local direction = if towards.Magnitude > 0.1 then towards.Unit else Vector3.zAxis
	return node.position + direction * (node.radius + DROP_MARGIN)
end

local function breakNode(node: Node, digger: Player)
	nodes[node.id] = nil
	node.model:Destroy()
	nodeBroken:FireAllClients(node.id, node.position, node.mutation)
	task.delay(GameConfig.Dig.respawnSeconds, respawn, node.zone)

	local item = GameConfig.makeLoot(DataService.newUid(), node.kind, node.zone, node.mutation, node.size)
	local winner = topDamager(node)
	if winner then
		local name = CarryService.describe(node.kind, node.mutation, node.size)
		popup:FireClient(winner, "Excavated", `{name} excavated!`, node.position)
	end
	if not winner or not CarryService.give(winner, item) then
		CarryService.spawnDrop(item, besides(node, winner or digger))
	end
end

-- Swinging ------------------------------------------------------------------
-- A target is a DigNode model with a matching NodeId: its ground centre, radius and height.
local function targetShape(nodeId: string, target: Target): (Vector3?, number, number)
	local model = target.model
	if not (model and model:IsDescendantOf(Workspace)) then
		model = nil
		for _, tagged in CollectionService:GetTagged("DigNode") do
			if tagged:IsA("Model") and tagged:GetAttribute("NodeId") == nodeId then
				model = tagged
				target.model = tagged
				break
			end
		end
	end
	if not model then
		return nil, 0, 0
	end
	local radius, height = model:GetAttribute("Radius"), model:GetAttribute("Height")
	return model:GetPivot().Position,
		if type(radius) == "number" then radius else GameConfig.Boss.radius,
		if type(height) == "number" then height else GameConfig.Boss.height
end

-- Where numbers float: on the surface facing the player, about chest to head high.
local function surfacePoint(axis: Vector3, radius: number, height: number, from: Vector3): Vector3
	local towards = (from - axis) * Vector3.new(1, 0, 1)
	local direction = if towards.Magnitude > 0.1 then towards.Unit else Vector3.zAxis
	return axis + direction * radius + Vector3.new(0, math.min(height * 0.35, 6), 0)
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
		breakNode(node, player)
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
	local radius, height = 0, 0
	local range, zoneId = GameConfig.Boss.range, 1
	if target then
		position, radius, height = targetShape(nodeId, target)
	elseif node then
		position, radius, height = node.position, node.radius, node.height
		range = GameConfig.Dig.range
		zoneId = node.zone
	end
	if not position or Reach.surface(root.Position, position, radius) > range + Reach.SERVER_GRACE then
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
	popup:FireClient(player, "Strength", `+{short(gained)}`, surfacePoint(position, radius, height, root.Position))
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

-- Removes the meteors within `radius` of a world point and keeps new ones off it until released.
function DiggingService.reserve(zoneId: number, at: Vector3, radius: number)
	local x, z = at.X, at.Z - GameConfig.zoneCenterZ(zoneId)
	local gap = GameConfig.Meteors.gap
	blocked[zoneId] = { x = x, z = z, r = radius, clearance = gap }
	for id, node in nodes do
		if node.zone == zoneId and flatDistance(node.position, at) < node.radius + radius + gap then
			nodes[id] = nil
			node.model:Destroy()
			task.delay(GameConfig.Dig.respawnSeconds, respawn, zoneId)
		end
	end
end

function DiggingService.release(zoneId: number)
	blocked[zoneId] = nil
end

-- The meteors of a zone as seen from above, in zone space.
function DiggingService.circles(zoneId: number): { MeteorLayout.Circle }
	return circlesOf(zoneId)
end

function DiggingService.init()
	Remotes.event("SwingTool").OnServerEvent:Connect(onSwing)
end

function DiggingService.start()
	-- Packing 17 stages takes a moment, so it runs beside the other services, zone 1 first.
	task.spawn(function()
		for zoneId in GameConfig.Zones do
			fillZone(zoneId)
			task.wait()
		end
	end)
end

function DiggingService.onPlayerLeaving(player: Player)
	nextSwing[player] = nil
	lastWeakToast[player] = nil
end

return DiggingService
