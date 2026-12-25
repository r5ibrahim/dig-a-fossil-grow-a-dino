--!strict
-- Turns server events into effects and sounds. Purely cosmetic.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AudioController = require(script.Parent:WaitForChild("AudioController"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local Types = require(Shared:WaitForChild("Types"))
local VfxController = require(script.Parent:WaitForChild("VfxController"))

local rgb = Color3.fromRGB
local NEARBY = 60 -- studs within which other players' events shake the camera
local PUNCH_RANGE = 120
local PUNCH_SECONDS = 0.16
local PUNCH_SCALE = 0.12
local DUST = rgb(214, 180, 130)
local BONK = rgb(255, 225, 70)
local EXCAVATED = rgb(255, 200, 60)
local DANGER = rgb(255, 80, 70)
local POPUP_COLORS: { [string]: Color3 } = {
	Strength = rgb(255, 120, 80),
	Cash = rgb(110, 235, 100),
	Xp = rgb(120, 205, 255),
	Excavated = EXCAVATED,
}

local FeedbackController = {}
local localPlayer = Players.LocalPlayer

local function above(position: Vector3, studs: number): Vector3
	return position + Vector3.new(0, studs, 0)
end

local function rootPosition(): Vector3?
	local character = localPlayer.Character
	return if character then character:GetPivot().Position else nil
end

local function distanceTo(position: Vector3): number
	local root = rootPosition()
	return if root then (root - position).Magnitude else math.huge
end

local function shakeNear(position: Vector3, strength: number, radius: number?)
	VfxController.shake(strength * math.max(0, 1 - distanceTo(position) / (radius or NEARBY)))
end

-- Node lookup and scale punch ----------------------------------------------
type Punch = { base: number, last: number, startedAt: number }
local nodes: { [string]: Model } = {}
local punches: { [Model]: Punch } = {}
local punchConnection: RBXScriptConnection? = nil

local function findNode(nodeId: string): Model?
	local known = nodes[nodeId]
	if known and known:IsDescendantOf(Workspace) and known:GetAttribute("NodeId") == nodeId then
		return known
	end
	nodes[nodeId] = nil
	for _, instance in CollectionService:GetTagged("DigNode") do
		if instance:IsA("Model") and instance:GetAttribute("NodeId") == nodeId then
			nodes[nodeId] = instance
			return instance
		end
	end
	return nil
end

local function stepPunches()
	local now = os.clock()
	for model, punch in punches do
		-- If the scale is not what we last set, the server rescaled the node: let it win.
		if not model:IsDescendantOf(Workspace) or math.abs(model:GetScale() - punch.last) > 1e-3 then
			punches[model] = nil
			continue
		end
		local alpha = (now - punch.startedAt) / PUNCH_SECONDS
		if alpha >= 1 then
			punches[model] = nil
			model:ScaleTo(punch.base)
		else
			model:ScaleTo(punch.base * (1 + PUNCH_SCALE * math.sin(alpha * math.pi)))
			punch.last = model:GetScale()
		end
	end
	if next(punches) == nil and punchConnection then
		punchConnection:Disconnect()
		punchConnection = nil
	end
end

local function punchNode(nodeId: string)
	local model = findNode(nodeId)
	if not model then
		return
	end
	local current = punches[model]
	if current then
		current.startedAt = os.clock()
	else
		local scale = model:GetScale()
		punches[model] = { base = scale, last = scale, startedAt = os.clock() }
	end
	if not punchConnection then
		punchConnection = RunService.Heartbeat:Connect(stepPunches)
	end
end

-- Rarer things get bigger bursts, more shockwaves and a harder shake.
local function celebrate(position: Vector3, look: RarityLook.Look)
	local rank = look.rank
	VfxController.burst(position, look.color, 24 + rank * 7)
	VfxController.burst(above(position, 2), look.accent, 12 + rank * 5)
	for index = 0, math.ceil(rank / 3) - 1 do
		task.delay(index * 0.18, function()
			local color = if index % 2 == 0 then look.color else look.accent
			VfxController.shockwave(above(position, 0.3 + index * 0.5), color, 4 + rank * 2.5)
		end)
	end
	shakeNear(position, 0.2 + rank * 0.12)
end

-- The item in someone's hand, so hits can match their tool.
local function heldLook(userId: number): RarityLook.Look?
	local player = Players:GetPlayerByUserId(userId)
	local character = if player then player.Character else nil
	local held = if character then character:FindFirstChild("HeldItem") else nil
	return if held then RarityLook.read(held) else nil
end

-- Event handlers -----------------------------------------------------------
local lastExcavatedAt, lastExcavatedPosition = 0, Vector3.zero

-- NodeBroken and an "Excavated" popup can describe the same break; show the text once.
local function excavated(text: string, color: Color3, position: Vector3)
	local now = os.clock()
	if now - lastExcavatedAt < 1.5 and (position - lastExcavatedPosition).Magnitude < 20 then
		return
	end
	lastExcavatedAt, lastExcavatedPosition = now, position
	VfxController.popup(text, color, above(position, 4))
end

local function onNodeHit(nodeId: string, position: Vector3, _damage: number, userId: number)
	local mine = userId == localPlayer.UserId
	if distanceTo(position) <= PUNCH_RANGE then
		punchNode(nodeId)
	end
	VfxController.burst(position, DUST, if mine then 12 else 6)
	AudioController.play("Dig", position)
	local tool = heldLook(userId)
	local rank = if tool then tool.rank else 1
	if tool and rank >= 2 then
		VfxController.burst(position, tool.color, if mine then 4 + rank * 3 else 2 + rank)
		if rank >= 5 then
			VfxController.shockwave(above(position, 0.3), tool.accent, rank * 0.8)
		end
	end
	if mine then
		VfxController.shake(0.09 + rank * 0.03)
	end
end

local function onNodeBroken(nodeId: string, position: Vector3, mutation: string)
	nodes[nodeId] = nil
	local special = mutation ~= "Normal"
	local color = if special then GameConfig.mutation(mutation).color else EXCAVATED
	VfxController.burst(position, DUST, 30)
	VfxController.burst(above(position, 2), color, if special then 45 else 25)
	if special then
		celebrate(
			position,
			{ rank = math.min(GameConfig.mutation(mutation).rank - 1, 8), color = color, accent = EXCAVATED }
		)
	end
	excavated("EXCAVATED!", color, position)
	AudioController.play("Break", position)
	shakeNear(position, 0.5)
end

local function onPopup(kind: string, text: string, position: Vector3)
	local color = POPUP_COLORS[kind] or rgb(255, 255, 255)
	if kind == "Excavated" then
		excavated(text, color, position)
		return
	end
	VfxController.popup(text, color, position)
	if kind == "Cash" then
		AudioController.play("Cash")
	end
end

local function onBonked(victimUserId: number, attackerUserId: number, position: Vector3)
	VfxController.burst(position, BONK, 24)
	VfxController.popup("BONK!", BONK, above(position, 3))
	AudioController.play("Bonk", position)
	if victimUserId == localPlayer.UserId then
		VfxController.shake(0.9)
	elseif attackerUserId == localPlayer.UserId then
		VfxController.shake(0.35)
	else
		shakeNear(position, 0.2)
	end
end

local function onTrapped(_seconds: number, kind: string)
	local tar = kind == "Tar"
	local position = rootPosition()
	if position then
		VfxController.burst(above(position, -2), if tar then rgb(70, 55, 65) else DANGER, 24)
		VfxController.popup(if tar then "STUCK IN TAR!" else "TRAPPED!", DANGER, above(position, 3))
	end
	AudioController.play(if tar then "TarTrap" else "Trap")
	VfxController.shake(if tar then 0.25 else 0.6)
end

-- This player's egg, or the player if the egg is streamed out.
local function eggPosition(): Vector3?
	for _, instance in CollectionService:GetTagged("EggModel") do
		if instance:IsA("Model") and instance:GetAttribute("OwnerUserId") == localPlayer.UserId then
			return instance:GetBoundingBox().Position
		end
	end
	return rootPosition()
end

-- The server sends the XP text as its own Popup, so feeding only adds a burst and a sound.
local function onEggFed(result: { xp: number, tier: number, mutation: string, evolved: boolean })
	local egg = GameConfig.Eggs[result.tier]
	local position = eggPosition()
	local color = if egg then egg.color else EXCAVATED
	AudioController.play(if result.evolved then "Evolve" else "Feed", position)
	if not position then
		return
	end
	if not result.evolved then
		VfxController.burst(position, color, 10)
		return
	end
	celebrate(position, RarityLook.egg(result.tier) or { rank = 1, color = color, accent = color })
	VfxController.popup(if egg then `{egg.name}!` else "EVOLVED!", color, above(position, 5))
end

local function onHatched(record: Types.DinoRecord)
	local def = GameConfig.DinoById[record.id]
	local position = eggPosition()
	AudioController.play("Hatch", position)
	if not position then
		return
	end
	local color = if def then GameConfig.RarityColors[def.rarity] else EXCAVATED
	celebrate(position, RarityLook.dino(record.id) or { rank = 1, color = color, accent = color })
	VfxController.popup(if def then `{def.name}!` else "HATCHED!", color, above(position, 5))
end

local bossActive: boolean? = nil -- nil until the first update, which may be a late join
local function onBossState(state: { active: boolean })
	local previous = bossActive
	bossActive = state.active
	if previous == state.active or (previous == nil and not state.active) then
		return
	end
	AudioController.play(if state.active then "BossSpawn" else "BossEnd")
	local world = Workspace:FindFirstChild("World")
	local anchor = if world then world:FindFirstChild("BossAnchor") else nil
	if anchor and anchor:IsA("BasePart") then
		VfxController.burst(above(anchor.Position, 6), rgb(255, 110, 190), 70)
		shakeNear(anchor.Position, 1.2, 160)
	end
end

function FeedbackController.start()
	Remotes.event("NodeHit").OnClientEvent:Connect(onNodeHit)
	Remotes.event("NodeBroken").OnClientEvent:Connect(onNodeBroken)
	Remotes.event("Popup").OnClientEvent:Connect(onPopup)
	Remotes.event("Bonked").OnClientEvent:Connect(onBonked)
	Remotes.event("Trapped").OnClientEvent:Connect(onTrapped)
	Remotes.event("EggFed").OnClientEvent:Connect(onEggFed)
	Remotes.event("Hatched").OnClientEvent:Connect(onHatched)
	Remotes.event("BossState").OnClientEvent:Connect(onBossState)
end

return FeedbackController
