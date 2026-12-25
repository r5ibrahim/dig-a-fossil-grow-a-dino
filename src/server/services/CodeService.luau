--!strict
-- Promo codes, once per player.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local GameConfig = require(Shared.GameConfig)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)
local EconomyService = require(script.Parent.EconomyService)

type ActionResult = Types.ActionResult

local MAX_RAW_LENGTH = 64
local MAX_CODE_LENGTH = 24
local ATTEMPT_COOLDOWN = 1

local CodeService = {}

local lastAttempt: { [Player]: number } = {}

local function result(ok: boolean, message: string): ActionResult
	return { ok = ok, message = message }
end

local function normalize(raw: unknown): string?
	if type(raw) ~= "string" or #raw > MAX_RAW_LENGTH then
		return nil
	end
	local trimmed = string.match(raw, "^%s*(.-)%s*$") or ""
	if trimmed == "" or #trimmed > MAX_CODE_LENGTH then
		return nil
	end
	return string.upper(trimmed)
end

local function redeem(player: Player, raw: unknown): ActionResult
	local data = DataService.get(player)
	if not data then
		return result(false, "Your data is still loading.")
	end
	local now = os.clock()
	local last = lastAttempt[player]
	if last and now - last < ATTEMPT_COOLDOWN then
		return result(false, "Slow down a moment.")
	end
	lastAttempt[player] = now

	local code = normalize(raw)
	local reward = if code then GameConfig.Codes[code] else nil
	if not code or not reward then
		return result(false, "That code isn't valid.")
	end
	if data.codes[code] then
		return result(false, "You already used that code.")
	end

	data.codes[code] = true
	DataService.changed(player, "codes")
	local parts: { string } = {}
	if reward.cash > 0 then
		table.insert(parts, `${EconomyService.format(EconomyService.addCash(player, reward.cash))}`)
	end
	if reward.strength > 0 then
		table.insert(parts, `{EconomyService.format(EconomyService.addStrength(player, reward.strength))} Strength`)
	end
	return result(true, `Code redeemed: {table.concat(parts, " and ")}!`)
end

function CodeService.init()
	Remotes.func("RedeemCode").OnServerInvoke = redeem
end

function CodeService.onPlayerLeaving(player: Player)
	lastAttempt[player] = nil
end

return CodeService
