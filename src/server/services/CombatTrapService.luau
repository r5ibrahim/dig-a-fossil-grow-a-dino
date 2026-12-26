--!strict
-- Held items, the bone club, and Bear / Tar traps.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetLibrary = require(Shared.assets.AssetLibrary)
local GameConfig = require(Shared.GameConfig)
local RarityLook = require(Shared.RarityLook)
local Remotes = require(Shared.Remotes)
local CarryService = require(script.Parent.CarryService)
local DataService = require(script.Parent.DataService)
local StatService = require(script.Parent.StatService)

type Held = { key: string, model: Model?, character: Model }
type Trap = { kind: string, owner: Player, model: Model, position: Vector3, expiresAt: number }
type PlayerState = {
	held: Held?,
	nextClub: number,
	nextTrap: number,
	nextRefresh: number, -- limits how often EquipSlot can rebuild the held model
	stunnedUntil: number,
	rootImmuneUntil: number, -- stops players from being stun-locked
	effects: { [string]: number }, -- active speed modifier key -> token of the newest application
	effectCharacter: Model?, -- the character the effects were applied to
}

local TICK = 0.1
local CLUB_LATENCY_STUDS = 2
local CLUB_COOLDOWN_TOLERANCE = 0.08
local CLUB_CONE_DOT = 0.35
local CLUB_POINT_BLANK = 3
local ROOT_IMMUNITY = 1.5
local MAX_TRAP_HEIGHT = 8
local FLAT = Vector3.new(1, 0, 1)

local states: { [Player]: PlayerState } = {}
local traps: { [Trap]: true } = {}
local effectCounter = 0
local random = Random.new()

local toast = Remotes.event("Toast")
local clubSwung = Remotes.event("ClubSwung")
local bonked = Remotes.event("Bonked")
local trapped = Remotes.event("Trapped")

local CombatTrapService = {}

local function livingRoot(player: Player): BasePart?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return root
	end
	return nil
end

function CombatTrapService.isStunned(player: Player): boolean
	local state = states[player]
	return state ~= nil and os.clock() < state.stunnedUntil
end

-- Timed effects -------------------------------------------------------------
local function endEffect(player: Player, state: PlayerState, key: string)
	state.effects[key] = nil
	if key == "BearTrap" then
		player:SetAttribute("Trapped", false)
	end
	StatService.setSpeedModifier(player, key, nil)
end

-- A newer application of the same key replaces the older one.
local function applyTimed(player: Player, state: PlayerState, key: string, mult: number, seconds: number)
	effectCounter += 1
	local token = effectCounter
	state.effects[key] = token
	state.effectCharacter = player.Character
	StatService.setSpeedModifier(player, key, mult)
	task.delay(seconds, function()
		if states[player] == state and state.effects[key] == token then
			endEffect(player, state, key)
		end
	end)
end

-- Death or a new character frees the player at once.
local function clearStaleEffects(player: Player, state: PlayerState)
	if next(state.effects) == nil or (livingRoot(player) and player.Character == state.effectCharacter) then
		return
	end
	state.stunnedUntil = 0
	for key in state.effects do
		endEffect(player, state, key)
	end
end

local function knockLootLoose(victim: Player, root: BasePart)
	local angle = random:NextNumber(0, 2 * math.pi)
	local position = root.Position + Vector3.new(math.cos(angle), 0, math.sin(angle)) * 4
	CarryService.drop(victim, position, victim)
end

-- Held items ----------------------------------------------------------------
local function heldKey(player: Player): string
	local slot = player:GetAttribute("EquippedSlot")
	if slot == 1 then
		local data = DataService.get(player)
		return if data then data.equippedTool else ""
	end
	return if slot == 2 then "BoneClub" else ""
end

local function weldToHand(model: Model, hand: BasePart, character: Model)
	local grip = hand:FindFirstChild("RightGripAttachment")
	local gripCFrame = if grip and grip:IsA("Attachment")
		then grip.WorldCFrame
		else hand.CFrame * CFrame.new(0, -hand.Size.Y / 2, 0) * CFrame.Angles(-math.pi / 2, 0, 0)
	model.Name = "HeldItem"
	model:PivotTo(gripCFrame)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CanCollide = false
			part.CanTouch = false
			part.CanQuery = false
			part.Massless = true
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = hand
			weld.Part1 = part
			weld.Parent = part
			part.Anchored = false
		end
	end
	model.Parent = character
end

-- Makes the hand match the slot, tool and character. The loop calls this, so it also notices
-- equippedTool changes made by other services. Cheap when nothing changed.
local function refreshHeld(player: Player, state: PlayerState)
	local character = player.Character
	if not character or not character:IsDescendantOf(Workspace) then
		return
	end
	local key = heldKey(player)
	local held = state.held
	if held and held.key == key and held.character == character then
		return
	end
	if held and held.model then
		held.model:Destroy()
	end
	state.held = nil
	if key == "" then
		state.held = { key = "", character = character } :: Held
		return
	end
	local hand = character:FindFirstChild("RightHand") or character:FindFirstChild("Right Arm")
	if hand and hand:IsA("BasePart") then -- otherwise still loading; the loop tries again
		local model: Model = if key == "BoneClub" then AssetLibrary.get(key) else AssetLibrary.tool(key)
		RarityLook.mark(model, "Tool", RarityLook.tool(key))
		weldToHand(model, hand, character)
		state.held = { key = key, model = model, character = character }
	end
end

local function onEquipSlot(player: Player, slot: unknown)
	local state = states[player]
	if not state or typeof(slot) ~= "number" or slot % 1 ~= 0 or slot < 0 or slot > 3 then
		return
	end
	if player:GetAttribute("EquippedSlot") ~= slot then
		player:SetAttribute("EquippedSlot", slot)
		local now = os.clock()
		if now >= state.nextRefresh then -- otherwise the loop catches up within a tick
			state.nextRefresh = now + TICK
			refreshHeld(player, state)
		end
	end
end

-- Club ----------------------------------------------------------------------
local function findVictim(attacker: Player, root: BasePart): (Player?, BasePart?)
	local look = root.CFrame.LookVector * FLAT
	local bestPlayer: Player? = nil
	local bestRoot: BasePart? = nil
	local bestDistance = GameConfig.Club.range + CLUB_LATENCY_STUDS
	for _, other in Players:GetPlayers() do
		local otherRoot = if other ~= attacker and states[other] then livingRoot(other) else nil
		if otherRoot and otherRoot.Position.Z < GameConfig.World.safeLineZ then
			local offset = otherRoot.Position - root.Position
			local distance = offset.Magnitude
			local flat = offset * FLAT
			local facing = distance <= CLUB_POINT_BLANK
				or (flat.Magnitude > 0 and look.Magnitude > 0 and look.Unit:Dot(flat.Unit) >= CLUB_CONE_DOT)
			if facing and distance <= bestDistance then
				bestPlayer, bestRoot, bestDistance = other, otherRoot, distance
			end
		end
	end
	return bestPlayer, bestRoot
end

local function onSwingClub(player: Player)
	local state = states[player]
	local root = livingRoot(player)
	local now = os.clock()
	if not state or not root or player:GetAttribute("EquippedSlot") ~= 2 then
		return
	end
	if now < state.nextClub - CLUB_COOLDOWN_TOLERANCE or now < state.stunnedUntil then
		return
	end
	if player:GetAttribute("Trapped") then
		return
	end
	state.nextClub = math.max(state.nextClub, now) + GameConfig.Club.cooldown
	clubSwung:FireAllClients(player.UserId)

	local victim, victimRoot = findVictim(player, root)
	if not victim or not victimRoot then
		return
	end
	bonked:FireAllClients(victim.UserId, player.UserId, victimRoot.Position)
	knockLootLoose(victim, victimRoot)
	local victimState = states[victim]
	if now >= victimState.rootImmuneUntil then
		local stun = GameConfig.Club.stunSeconds
		victimState.stunnedUntil = now + stun
		victimState.rootImmuneUntil = now + stun + ROOT_IMMUNITY
		applyTimed(victim, victimState, "Stun", 0, stun)
	end
end

-- Traps ---------------------------------------------------------------------
local function removeTrap(trap: Trap)
	traps[trap] = nil
	trap.model:Destroy()
end

local function onPlaceTrap(player: Player, kind: unknown)
	local state = states[player]
	local root = livingRoot(player)
	if not state or not root or (kind ~= "Bear" and kind ~= "Tar") then
		return
	end
	local now = os.clock()
	if now < state.nextTrap or player:GetAttribute("Trapped") or now < state.stunnedUntil then
		return
	end
	local config = GameConfig.Traps
	local outside = GameConfig.World.safeLineZ - root.Position.Z
	if outside < config.radius or outside > config.maxDistanceFromLine or root.Position.Y > MAX_TRAP_HEIGHT then
		state.nextTrap = now + 1 -- limits the toast
		toast:FireClient(player, "Place traps just outside the Safe Line!", "bad")
		return
	end
	local owned = 0
	for trap in traps do
		if trap.owner == player then
			owned += 1
		end
	end
	if owned >= config.maxPerPlayer then
		state.nextTrap = now + 1
		toast:FireClient(player, `You can only have {config.maxPerPlayer} traps out!`, "bad")
		return
	end
	state.nextTrap = now + config.placeCooldown

	local trapKind = if kind == "Bear" then "Bear" else "Tar"
	local halfLane = GameConfig.World.stageWidth / 2 - config.radius -- the whole trap stays between the walls
	local position = Vector3.new(math.clamp(root.Position.X, -halfLane, halfLane), 0, root.Position.Z)
	local model: Model = AssetLibrary.get(`{trapKind}Trap`)
	model:SetAttribute("Kind", trapKind)
	model:SetAttribute("OwnerUserId", player.UserId)
	model:PivotTo(CFrame.new(position))
	CollectionService:AddTag(model, "TrapModel")
	RarityLook.mark(model, "Trap", RarityLook.trap(trapKind))
	model.Parent = Workspace:WaitForChild("World"):WaitForChild("Traps")
	local trap: Trap =
		{ kind = trapKind, owner = player, model = model, position = position, expiresAt = now + config.lifetime }
	traps[trap] = true
end

local function triggerTrap(trap: Trap, victim: Player, state: PlayerState, root: BasePart)
	local config = GameConfig.Traps
	removeTrap(trap)
	if trap.kind == "Bear" then
		state.rootImmuneUntil = os.clock() + config.bearSeconds + ROOT_IMMUNITY
		applyTimed(victim, state, "BearTrap", 0, config.bearSeconds)
		victim:SetAttribute("Trapped", true)
		knockLootLoose(victim, root)
		trapped:FireClient(victim, config.bearSeconds, trap.kind)
	else
		applyTimed(victim, state, "TarTrap", config.tarSpeedMult, config.tarSeconds)
		trapped:FireClient(victim, config.tarSeconds, trap.kind)
	end
	toast:FireClient(trap.owner, `{victim.DisplayName} got caught in your {trap.kind} trap!`, "good")
end

local function stepTrap(trap: Trap, now: number)
	if now >= trap.expiresAt then
		removeTrap(trap)
		return
	end
	for player, state in states do
		local root = if player ~= trap.owner then livingRoot(player) else nil
		if root and root.Position.Z < GameConfig.World.safeLineZ and root.Position.Y < MAX_TRAP_HEIGHT then
			local immune = trap.kind == "Bear" and now < state.rootImmuneUntil
			local distance = ((root.Position - trap.position) * FLAT).Magnitude
			if not immune and distance <= GameConfig.Traps.radius then
				triggerTrap(trap, player, state, root)
				return
			end
		end
	end
end

-- Lifecycle -----------------------------------------------------------------
local function guarded(callback: (...any) -> ...any, ...: any)
	local ok, message = pcall(callback, ...)
	if not ok then
		warn(`[CombatTrapService] {message}`)
	end
end

function CombatTrapService.init()
	Remotes.event("EquipSlot").OnServerEvent:Connect(onEquipSlot)
	Remotes.event("SwingClub").OnServerEvent:Connect(onSwingClub)
	Remotes.event("PlaceTrap").OnServerEvent:Connect(onPlaceTrap)
end

function CombatTrapService.start()
	task.spawn(function()
		while true do
			task.wait(TICK)
			local now = os.clock()
			for player, state in states do
				guarded(clearStaleEffects, player, state)
				guarded(refreshHeld, player, state)
			end
			for trap in traps do
				guarded(stepTrap, trap, now)
			end
		end
	end)
end

function CombatTrapService.onPlayerReady(player: Player)
	player:SetAttribute("Trapped", false)
	player:SetAttribute("EquippedSlot", 1)
	states[player] =
		{ nextClub = 0, nextTrap = 0, nextRefresh = 0, stunnedUntil = 0, rootImmuneUntil = 0, effects = {} }
end

function CombatTrapService.onPlayerLeaving(player: Player)
	states[player] = nil
	for trap in traps do
		if trap.owner == player then
			removeTrap(trap)
		end
	end
end

return CombatTrapService
