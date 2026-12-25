--!strict
-- Combines multipliers from every system. The only writer of Humanoid.WalkSpeed.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared").GameConfig)
local DataService = require(script.Parent.DataService)

type Modifiers = { [string]: number }
type State = { speed: Modifiers, strength: Modifiers, characterAdded: RBXScriptConnection? }

local StatService = {}
local states: { [Player]: State } = {}

local function product(modifiers: Modifiers): number
	local total = 1
	for _, mult in modifiers do
		total *= mult
	end
	return total
end

-- Returns true when the stored modifier actually changed.
local function setModifier(modifiers: Modifiers, key: string, mult: number?): boolean
	if mult and (mult ~= mult or mult < 0 or mult == math.huge) then
		warn(`[StatService] Ignored invalid multiplier {mult} for "{key}"`)
		return false
	end
	if modifiers[key] == mult then
		return false
	end
	modifiers[key] = mult :: any
	return true
end

function StatService.refresh(player: Player)
	local state = states[player]
	local data = DataService.get(player)
	local character = player.Character
	local humanoid = if character then character:FindFirstChildOfClass("Humanoid") else nil
	if not (state and data and humanoid) then
		return
	end
	local movement = GameConfig.Movement
	local base = movement.baseSpeed + GameConfig.strengthSpeed(data.strength)
	local speed = math.clamp(base * product(state.speed), 0, movement.maxSpeed)
	if math.abs(humanoid.WalkSpeed - speed) > 1e-3 then
		humanoid.WalkSpeed = speed
	end
end

-- nil removes the modifier; 0 roots the player.
function StatService.setSpeedModifier(player: Player, key: string, mult: number?)
	local state = states[player]
	if state and setModifier(state.speed, key, mult) then
		StatService.refresh(player)
	end
end

function StatService.setStrengthModifier(player: Player, key: string, mult: number?)
	local state = states[player]
	if state then
		setModifier(state.strength, key, mult)
	end
end

function StatService.cashMultiplier(player: Player): number
	local data = DataService.get(player)
	return 1 + (if data then data.rebirths else 0) * GameConfig.Rebirth.cashMultPer
end

function StatService.strengthMultiplier(player: Player): number
	local data = DataService.get(player)
	local state = states[player]
	local rebirthMult = 1 + (if data then data.rebirths else 0) * GameConfig.Rebirth.strengthMultPer
	return rebirthMult * (if state then product(state.strength) else 1)
end

function StatService.init()
	DataService.observe("strength", StatService.refresh)
end

function StatService.onPlayerReady(player: Player)
	local state: State = { speed = {}, strength = {}, characterAdded = nil }
	states[player] = state
	state.characterAdded = player.CharacterAdded:Connect(function(character)
		character:WaitForChild("Humanoid", 10)
		if player.Character == character then
			StatService.refresh(player)
		end
	end)
	StatService.refresh(player)
end

function StatService.onPlayerLeaving(player: Player)
	local state = states[player]
	states[player] = nil
	if state and state.characterAdded then
		state.characterAdded:Disconnect()
	end
end

return StatService
