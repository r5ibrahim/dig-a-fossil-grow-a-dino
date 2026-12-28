--!strict
-- Loot above players' heads, loot lying in the world, and securing loot at the Safe Line.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetLibrary = require(Shared.assets.AssetLibrary)
local GameConfig = require(Shared.GameConfig)
local RarityLook = require(Shared.RarityLook)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)
local EconomyService = require(script.Parent.EconomyService)
local StatService = require(script.Parent.StatService)
local world = script.Parent.Parent.world
local MapPlacer = require(world.MapPlacer)
local MeteorLayout = require(world.MeteorLayout)
local OpenGround = require(world.OpenGround)

type LootItem = Types.LootItem
type Carry = {
	item: LootItem,
	model: Model,
	origin: Vector3, -- where the loot was picked up
	lastPosition: Vector3,
	travelBudget: number, -- studs the carrier may be away from origin
}
type Drop = { item: LootItem, model: Model, protectedUserId: number, protectedUntil: number }

local TICK = 0.1
local TRAVEL_SLACK = 25 -- studs forgiven for latency and knockback
local TRAVEL_TOLERANCE = 1.25
local PICKUP_RANGE = 10
local PICKUP_LATENCY_STUDS = 6
local TOAST_INTERVAL = 1.5
local DROP_WALL_MARGIN = 8 -- loot stays inside the lane, clear of the side props
local DROP_CLEARANCE = 1.5 -- and this far out of meteors and banner poles
local DROP_SEARCH = 70 -- only meteors this close can be in the way

local carries: { [Player]: Carry } = {}
local drops: { [string]: Drop } = {}
local characterConnections: { [Player]: { RBXScriptConnection } } = {}
local lastToast: { [Player]: number } = {}
local random = Random.new()

local carryChanged = Remotes.event("CarryChanged")
local toast = Remotes.event("Toast")

local CarryService = {}

local function livingRoot(player: Player): (BasePart?, Humanoid?)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return root, humanoid
	end
	return nil, nil
end

local function limitedToast(player: Player, text: string)
	local now = os.clock()
	if now - (lastToast[player] or -math.huge) >= TOAST_INTERVAL then
		lastToast[player] = now
		toast:FireClient(player, text, "bad")
	end
end

-- Display name such as "Giant Gold Amber".
function CarryService.describe(kind: string, mutation: string, size: string): string
	local words = {}
	if size ~= "Normal" then
		table.insert(words, size)
	end
	if mutation ~= "Normal" then
		table.insert(words, mutation)
	end
	table.insert(words, kind)
	return table.concat(words, " ")
end

local function describeItem(item: LootItem): string
	return CarryService.describe(item.kind, item.mutation, item.size)
end

local function buildModel(item: LootItem): Model
	local model: Model = AssetLibrary.loot(item.kind, item.mutation)
	model:ScaleTo(model:GetScale() * GameConfig.size(item.size).scale)
	model:SetAttribute("Uid", item.uid)
	model:SetAttribute("Kind", item.kind)
	model:SetAttribute("Mutation", item.mutation)
	model:SetAttribute("Size", item.size)
	RarityLook.mark(model, "Loot", RarityLook.loot(item.kind, item.mutation, item.size))
	if item.mutation ~= "Normal" then
		CollectionService:AddTag(model, "MutationVfx")
	end
	return model
end

local function weldAboveHead(model: Model, character: Model, root: BasePart)
	local head = character:FindFirstChild("Head")
	local anchor = if head and head:IsA("BasePart") then head else root
	model.Name = "CarriedLoot"
	model:PivotTo(anchor.CFrame * CFrame.new(0, anchor.Size.Y / 2 + 0.6, 0))
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CanCollide = false
			part.CanTouch = false
			part.CanQuery = false
			part.Massless = true
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = anchor
			weld.Part1 = part
			weld.Parent = part
			part.Anchored = false
		end
	end
	model.Parent = character
end

-- Ends the carry and returns it. Every path that moves the item elsewhere goes through here first.
local function takeCarry(player: Player): Carry?
	local carry = carries[player]
	if not carry then
		return nil
	end
	carries[player] = nil
	carry.model:Destroy()
	player:SetAttribute("Carrying", false)
	player:SetAttribute("CarryMutation", nil)
	StatService.setSpeedModifier(player, "Carry", nil)
	carryChanged:FireAllClients(player.UserId, nil)
	return carry
end

function CarryService.getItem(player: Player): LootItem?
	local carry = carries[player]
	return if carry then carry.item else nil
end

function CarryService.give(player: Player, item: LootItem): boolean
	local root = livingRoot(player)
	local character = player.Character
	if carries[player] or not root or not character or not DataService.get(player) then
		return false
	end
	local model = buildModel(item)
	weldAboveHead(model, character, root)
	carries[player] = {
		item = item,
		model = model,
		origin = root.Position,
		lastPosition = root.Position,
		travelBudget = TRAVEL_SLACK,
	}
	player:SetAttribute("CarryMutation", item.mutation)
	player:SetAttribute("Carrying", true)
	StatService.setSpeedModifier(player, "Carry", GameConfig.Movement.carryMult)
	carryChanged:FireAllClients(player.UserId, item)
	return true
end

local function removeDrop(uid: string)
	local drop = drops[uid]
	if drop then
		drops[uid] = nil
		drop.model:Destroy()
	end
end

local function tryPickUp(player: Player, uid: string)
	local drop = drops[uid]
	local root = livingRoot(player)
	local data = DataService.get(player)
	if not drop or not root or not data or player:GetAttribute("Trapped") then
		return
	end
	if (root.Position - drop.model:GetPivot().Position).Magnitude > PICKUP_RANGE + PICKUP_LATENCY_STUDS then
		return
	end
	if carries[player] then
		limitedToast(player, "You are already carrying loot!")
		return
	end
	if player.UserId == drop.protectedUserId and os.clock() < drop.protectedUntil then
		limitedToast(player, "You can't grab that again yet!")
		return
	end
	local required = GameConfig.Zones[drop.item.zone].strengthReq * GameConfig.Dig.zoneDropReqFactor
	if data.strength < required then
		limitedToast(player, "You are too weak to lift this!")
		return
	end
	if CarryService.give(player, drop.item) then
		removeDrop(uid)
	end
end

-- The nearest ground to `position` where loot can be picked up: in the lane, not inside anything.
local function clampToDigSite(position: Vector3): Vector3
	local config = GameConfig.World
	local halfWidth = config.stageWidth / 2 - DROP_WALL_MARGIN
	local farZ = GameConfig.zoneCenterZ(#GameConfig.Zones) - config.zoneDepth / 2 + 4
	local circles: { MeteorLayout.Circle } = {}
	for _, model in CollectionService:GetTagged("DigNode") do
		local radius = model:GetAttribute("Radius")
		if model:IsA("Model") and type(radius) == "number" then
			local at = model:GetPivot().Position
			if math.abs(at.Z - position.Z) < DROP_SEARCH then
				table.insert(circles, { x = at.X, z = at.Z, r = radius })
			end
		end
	end
	local zoneId = GameConfig.zoneAt(position.Z)
	if zoneId then
		local centre = GameConfig.zoneCenterZ(zoneId)
		for _, pole in MapPlacer.stage(zoneId).poles do
			table.insert(circles, { x = pole.x, z = pole.z + centre, r = pole.r })
		end
	end
	local x, z = OpenGround.freeSpot(
		position.X,
		position.Z,
		circles,
		DROP_CLEARANCE,
		-halfWidth,
		halfWidth,
		farZ,
		config.safeLineZ - 4
	)
	return Vector3.new(x, 0, z)
end

local function placeDrop(item: LootItem, position: Vector3, protectedUserId: number)
	local model = buildModel(item)
	model.Name = "LootDrop"
	model:PivotTo(CFrame.new(clampToDigSite(position)) * CFrame.Angles(0, random:NextNumber(0, 2 * math.pi), 0))

	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = "Grab"
	prompt.ObjectText = describeItem(item)
	prompt.HoldDuration = 0.25
	prompt.MaxActivationDistance = PICKUP_RANGE
	prompt.RequiresLineOfSight = false
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by the client's PromptView
	prompt.Parent = model.PrimaryPart
	prompt.Triggered:Connect(function(player: Player)
		tryPickUp(player, item.uid)
	end)

	local drop: Drop = {
		item = item,
		model = model,
		protectedUserId = protectedUserId,
		protectedUntil = os.clock() + GameConfig.Club.stealProtectSeconds,
	}
	drops[item.uid] = drop
	CollectionService:AddTag(model, "LootDrop")
	model.Parent = Workspace:WaitForChild("World"):WaitForChild("Drops")
	task.delay(GameConfig.Dig.dropLifetime, function()
		if drops[item.uid] == drop then
			removeDrop(item.uid)
		end
	end)
end

function CarryService.spawnDrop(item: LootItem, position: Vector3)
	placeDrop(item, position, 0)
end

-- stolenFrom is the player who may not grab the drop back straight away.
function CarryService.drop(player: Player, position: Vector3?, stolenFrom: Player?): boolean
	local root = livingRoot(player)
	local carry = takeCarry(player)
	if not carry then
		return false
	end
	local target = position or (if root then root.Position else carry.lastPosition)
	placeDrop(carry.item, target, if stolenFrom then stolenFrom.UserId else 0)
	return true
end

local function secure(player: Player)
	local data = DataService.get(player)
	local carry = if data then takeCarry(player) else nil
	if not data or not carry then
		return
	end
	local name = describeItem(carry.item)
	if #data.stash >= GameConfig.Stash.capacity then
		EconomyService.addCash(player, carry.item.value, true)
		toast:FireClient(player, `Stash full! Sold your {name}.`, "info")
		return
	end
	table.insert(data.stash, carry.item)
	DataService.changed(player, "stash")
	toast:FireClient(player, `{name} secured! Take it to your incubator.`, "good")
end

local function stepCarrier(player: Player, carry: Carry, deltaTime: number)
	local root, humanoid = livingRoot(player)
	if not root or not humanoid then
		CarryService.drop(player)
		return
	end
	-- The server's WalkSpeed is authoritative, so it bounds how far the carrier can honestly have gone.
	carry.travelBudget += humanoid.WalkSpeed * TRAVEL_TOLERANCE * deltaTime
	local offset = (root.Position - carry.origin) * Vector3.new(1, 0, 1)
	if offset.Magnitude > carry.travelBudget then
		CarryService.drop(player, carry.origin)
		toast:FireClient(player, "You moved too fast and lost your loot!", "bad")
		return
	end
	carry.lastPosition = root.Position
	if root.Position.Z > GameConfig.World.safeLineZ then
		secure(player)
	end
end

local function watchCharacter(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	if humanoid and humanoid:IsA("Humanoid") then
		humanoid.Died:Once(function()
			CarryService.drop(player)
		end)
	end
end

function CarryService.init()
	Remotes.event("DropCarry").OnServerEvent:Connect(function(player: Player)
		-- Regrabbing resets the travel budget, so the dropper has to wait like a robbed player does.
		CarryService.drop(player, nil, player)
	end)
end

function CarryService.start()
	task.spawn(function()
		while true do
			local deltaTime = task.wait(TICK)
			for player, carry in carries do
				local ok, message = pcall(stepCarrier :: (...any) -> ...any, player, carry, deltaTime)
				if not ok then
					warn(`[CarryService] {message}`)
				end
			end
		end
	end)
end

function CarryService.onPlayerReady(player: Player)
	player:SetAttribute("Carrying", false)
	characterConnections[player] = {
		player.CharacterAdded:Connect(function(character)
			watchCharacter(player, character)
		end),
		player.CharacterRemoving:Connect(function()
			CarryService.drop(player)
		end),
	}
	if player.Character then
		task.spawn(watchCharacter, player, player.Character)
	end
	for carrier, carry in carries do
		carryChanged:FireClient(player, carrier.UserId, carry.item)
	end
end

function CarryService.onPlayerLeaving(player: Player)
	CarryService.drop(player)
	local connections = characterConnections[player]
	if connections then
		for _, connection in connections do
			connection:Disconnect()
		end
	end
	characterConnections[player] = nil
	lastToast[player] = nil
end

return CarryService
