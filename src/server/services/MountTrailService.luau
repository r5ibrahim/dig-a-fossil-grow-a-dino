--!strict
-- Buying, equipping and wearing mounts and trails.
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

local MOUNT_KEY = "Mount"
local TRAIL_KEY = "Trail"
local MAX_BACK_HEIGHT = 4.2 -- studs from the ground to the top of the mount's body
local MAX_LENGTH = 11
local MAX_WIDTH = 13
local LEG_SINK = 1.1 -- the rider's legs sink this far into the back, so they look astride
local APPEARANCE_TIMEOUT = 8
local EQUIP_COOLDOWN = 0.25 -- every equip builds a whole model or trail

type Ride = { model: Model, humanoid: Humanoid, hipHeight: number }
type State = {
	ready: boolean, -- the current character is alive and has its final size
	ride: Ride?,
	trailParts: { Instance },
	connections: { RBXScriptConnection },
	died: RBXScriptConnection?,
	nextEquip: number,
}
type Buyable = { id: string, name: string, cost: number, rebirths: number }

local MountTrailService = {}
local states: { [Player]: State } = {}

local function getRig(player: Player, state: State): (Humanoid?, BasePart?)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if state.ready and humanoid and humanoid.Health > 0 and root and root:IsA("BasePart") then
		return humanoid, root
	end
	return nil, nil
end

-- Mounts ----------------------------------------------------------------------
local function dismount(state: State)
	local ride = state.ride
	if ride then
		state.ride = nil
		ride.model:Destroy()
		ride.humanoid.HipHeight = ride.hipHeight
	end
end

-- Height of the top of the body above the model's ground pivot.
local function backHeight(model: Model): number
	local body = model:FindFirstChild("Body", true)
	if body and body:IsA("BasePart") then
		local relative = model:GetPivot():ToObjectSpace(body.CFrame)
		local half = body.Size / 2
		local halfHeight = math.abs(relative.RightVector.Y) * half.X
			+ math.abs(relative.UpVector.Y) * half.Y
			+ math.abs(relative.LookVector.Y) * half.Z
		return math.max(relative.Position.Y + halfHeight, 0.1)
	end
	return math.max(model:GetExtentsSize().Y * 0.7, 0.1)
end

local function weld(part0: BasePart, part1: BasePart)
	local constraint = Instance.new("WeldConstraint")
	constraint.Part0 = part0
	constraint.Part1 = part1
	constraint.Parent = part1
end

local function mountUp(player: Player, state: State, def: Types.MountDef): boolean
	local humanoid, root = getRig(player, state)
	if not humanoid or not root then
		return false
	end
	local model: Model = AssetLibrary.dino(def.archetype, def.color, def.accent, "Mount_" .. def.id)
	local primary = model.PrimaryPart
	if not primary then
		model:Destroy()
		return false
	end

	local size = model:GetExtentsSize()
	local fit = math.min(
		MAX_BACK_HEIGHT / backHeight(model),
		MAX_LENGTH / math.max(size.Z, 0.1),
		MAX_WIDTH / math.max(size.X, 0.1)
	)
	model:ScaleTo(model:GetScale() * fit)

	local hipHeight = humanoid.HipHeight
	local raise = math.max(backHeight(model) - LEG_SINK, 0.5)
	-- R6 HipHeight excludes its two-stud legs.
	local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else 0
	model:PivotTo(root.CFrame * CFrame.new(0, -(hipHeight + legs + root.Size.Y / 2 + raise), 0))

	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CanCollide = false
			part.CanTouch = false
			part.CanQuery = false
			part.Massless = true
			part.Anchored = false
			if part ~= primary then
				weld(primary, part)
			end
		end
	end
	weld(root, primary)

	model.Name = `Mount_{player.UserId}`
	model:SetAttribute("OwnerUserId", player.UserId)
	CollectionService:AddTag(model, "MountModel")
	RarityLook.mark(model, "Mount", RarityLook.mount(def.id))
	local world = Workspace:FindFirstChild("World")
	model.Parent = (world and world:FindFirstChild("Mounts")) or Workspace

	humanoid.HipHeight = hipHeight + raise
	state.ride = { model = model, humanoid = humanoid, hipHeight = hipHeight }
	return true
end

local function applyMount(player: Player)
	local state = states[player]
	local data = DataService.get(player)
	if not state or not data then
		return
	end
	dismount(state)
	local def = GameConfig.mount(data.equippedMount)
	local riding = def ~= nil and player:GetAttribute("Carrying") ~= true and mountUp(player, state, def)
	StatService.setStrengthModifier(player, MOUNT_KEY, if def then def.strengthMult else nil)
	StatService.setSpeedModifier(player, MOUNT_KEY, if def and riding then def.speedMult else nil)
end

-- Trails ----------------------------------------------------------------------
local function removeTrail(state: State)
	for _, instance in state.trailParts do
		instance:Destroy()
	end
	table.clear(state.trailParts)
end

local function toColorSequence(colors: { Color3 }): ColorSequence
	if #colors < 2 then
		return ColorSequence.new(colors[1] or Color3.new(1, 1, 1))
	end
	local keypoints = {}
	for index, color in colors do
		table.insert(keypoints, ColorSequenceKeypoint.new((index - 1) / (#colors - 1), color))
	end
	return ColorSequence.new(keypoints)
end

local function trailAttachment(root: BasePart, y: number): Attachment
	local attachment = Instance.new("Attachment")
	attachment.Name = "PlayerTrailAttachment"
	attachment.Position = Vector3.new(0, y, 0.4)
	attachment.Parent = root
	return attachment
end

local function applyTrail(player: Player)
	local state = states[player]
	local data = DataService.get(player)
	if not state or not data then
		return
	end
	removeTrail(state)
	local def = GameConfig.trail(data.equippedTrail)
	StatService.setStrengthModifier(player, TRAIL_KEY, if def then def.strengthMult else nil)
	StatService.setSpeedModifier(player, TRAIL_KEY, if def then def.speedMult else nil)

	local _, root = getRig(player, state)
	if not def or not root then
		return
	end
	local trail = Instance.new("Trail")
	local top, bottom = trailAttachment(root, 0.9), trailAttachment(root, -0.9)
	trail.Name = "PlayerTrail"
	trail.Attachment0 = top
	trail.Attachment1 = bottom
	trail.Color = toColorSequence(def.colors)
	trail.Transparency = NumberSequence.new(0.1, 1)
	trail.WidthScale = NumberSequence.new(1, 0.2)
	trail.Lifetime = 0.7
	trail.LightEmission = 0.5
	trail.LightInfluence = 0
	trail.FaceCamera = true
	trail.Parent = root
	state.trailParts = { top, bottom, trail }

	-- Dearer trails are wider, last longer and shed more sparkles.
	local order = table.find(GameConfig.Trails, def) or 1
	top.Position += Vector3.new(0, order * 0.15, 0)
	bottom.Position -= Vector3.new(0, order * 0.15, 0)
	trail.Lifetime = 0.5 + order * 0.2
	local sparkles = Instance.new("ParticleEmitter")
	sparkles.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	sparkles.Color = trail.Color
	sparkles.Rate = order * 5
	sparkles.Lifetime = NumberRange.new(0.5, 0.6 + order * 0.2)
	sparkles.Size = NumberSequence.new(0.3 + order * 0.1, 0)
	sparkles.Speed = NumberRange.new(0.5, 1.5)
	sparkles.SpreadAngle = Vector2.new(180, 180)
	sparkles.LightEmission = 1
	sparkles.LightInfluence = 0
	sparkles.Parent = bottom
end

-- Characters ------------------------------------------------------------------
local function clearCharacter(state: State)
	state.ready = false
	dismount(state)
	removeTrail(state)
	if state.died then
		state.died:Disconnect()
		state.died = nil
	end
end

local function onCharacter(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	local root = character:WaitForChild("HumanoidRootPart", 10)
	-- Loading the avatar rescales it and rewrites HipHeight, so mount only afterwards.
	local deadline = os.clock() + APPEARANCE_TIMEOUT
	while player.Character == character and not player:HasAppearanceLoaded() and os.clock() < deadline do
		task.wait(0.1)
	end
	local state = states[player]
	if not state or not root or not humanoid or not humanoid:IsA("Humanoid") or player.Character ~= character then
		return
	end
	clearCharacter(state)
	if humanoid.Health <= 0 then
		return
	end
	state.ready = true
	state.died = humanoid.Died:Once(function()
		clearCharacter(state)
	end)
	local data = DataService.get(player)
	if data then
		RarityLook.mark(character, "Player", RarityLook.rebirths(data.rebirths))
	end
	applyMount(player)
	applyTrail(player)
end

-- Remotes ---------------------------------------------------------------------
local function buy(player: Player, def: Buyable?, ownedKey: "ownedMounts" | "ownedTrails"): Types.ActionResult
	local data = DataService.get(player)
	if not def or not data then
		return { ok = false, message = "That is not available." }
	end
	local owned = if ownedKey == "ownedMounts" then data.ownedMounts else data.ownedTrails
	if owned[def.id] then
		return { ok = false, message = `You already own {def.name}.` }
	end
	if data.rebirths < def.rebirths then
		return {
			ok = false,
			message = `{def.name} needs {def.rebirths} rebirth{if def.rebirths == 1 then "" else "s"}.`,
		}
	end
	if not EconomyService.trySpend(player, def.cost) then
		return { ok = false, message = `Not enough cash for {def.name}.` }
	end
	owned[def.id] = true
	DataService.changed(player, ownedKey)
	return { ok = true, message = `You bought {def.name}!` }
end

local function equip(player: Player, id: unknown, isMount: boolean): Types.ActionResult
	local data = DataService.get(player)
	if type(id) ~= "string" or not data then
		return { ok = false, message = "That is not available." }
	end
	local owned = if isMount then data.ownedMounts else data.ownedTrails
	local exists = if isMount then GameConfig.mount(id) ~= nil else GameConfig.trail(id) ~= nil
	if id ~= "" and not (exists and owned[id]) then
		return { ok = false, message = "You don't own that yet." }
	end
	local state = states[player]
	local now = os.clock()
	if not state or now < state.nextEquip then
		return { ok = false, message = "Slow down a moment." }
	end
	state.nextEquip = now + EQUIP_COOLDOWN
	if isMount and data.equippedMount ~= id then
		data.equippedMount = id
		DataService.changed(player, "equippedMount")
		applyMount(player)
	elseif not isMount and data.equippedTrail ~= id then
		data.equippedTrail = id
		DataService.changed(player, "equippedTrail")
		applyTrail(player)
	end
	return { ok = true }
end

-- Lifecycle -------------------------------------------------------------------
function MountTrailService.init()
	Remotes.func("BuyMount").OnServerInvoke = function(player: Player, id: unknown): Types.ActionResult
		return buy(player, if type(id) == "string" then GameConfig.mount(id) else nil, "ownedMounts")
	end
	Remotes.func("BuyTrail").OnServerInvoke = function(player: Player, id: unknown): Types.ActionResult
		return buy(player, if type(id) == "string" then GameConfig.trail(id) else nil, "ownedTrails")
	end
	Remotes.func("EquipMount").OnServerInvoke = function(player: Player, id: unknown): Types.ActionResult
		return equip(player, id, true)
	end
	Remotes.func("EquipTrail").OnServerInvoke = function(player: Player, id: unknown): Types.ActionResult
		return equip(player, id, false)
	end
end

function MountTrailService.onPlayerReady(player: Player)
	local state: State = { ready = false, ride = nil, trailParts = {}, connections = {}, died = nil, nextEquip = 0 }
	states[player] = state
	state.connections = {
		player.CharacterAdded:Connect(function(character)
			onCharacter(player, character)
		end),
		player.CharacterRemoving:Connect(function()
			clearCharacter(state)
		end),
		player:GetAttributeChangedSignal("Carrying"):Connect(function()
			applyMount(player)
		end),
	}
	if player.Character then
		task.spawn(onCharacter, player, player.Character)
	end
end

function MountTrailService.onPlayerLeaving(player: Player)
	local state = states[player]
	if not state then
		return
	end
	states[player] = nil
	for _, connection in state.connections do
		connection:Disconnect()
	end
	-- StatService drops its own per-player modifiers.
	clearCharacter(state)
end

return MountTrailService
