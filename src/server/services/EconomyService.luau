--!strict
-- The only writer of cash and strength gains, plus tools, selling, settings and the daily reward.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local GameConfig = require(Shared.GameConfig)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)
local StatService = require(script.Parent.StatService)

type ActionResult = Types.ActionResult
type Remainder = { cash: number, strength: number }

local MAX_BALANCE = 1e300 -- keeps balances finite
local ACTION_COOLDOWN = 0.15
local SETTINGS_WINDOW = 5
local SETTINGS_PER_WINDOW = 20
local SECONDS_PER_DAY = 86400
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc" }

local EconomyService = {}

-- Fractions left over after rounding, so small multipliers still pay out over time.
local remainders: { [Player]: Remainder } = {}
local lastAction: { [Player]: { [string]: number } } = {}
local settingsWindow: { [Player]: { startedAt: number, count: number } } = {}

local function result(ok: boolean, message: string): ActionResult
	return { ok = ok, message = message }
end

local function isValidAmount(amount: unknown): boolean
	return type(amount) == "number" and amount == amount and amount >= 0 and amount < math.huge
end

local function throttled(player: Player, action: string): boolean
	local times = lastAction[player]
	if not times then
		times = {}
		lastAction[player] = times
	end
	local now = os.clock()
	local last = times[action]
	if last and now - last < ACTION_COOLDOWN then
		return true
	end
	times[action] = now
	return false
end

-- Splits an amount into whole units to pay now and a fraction to keep for later.
local function takeWhole(player: Player, key: "cash" | "strength", amount: number): number
	local remainder = remainders[player]
	if not remainder then
		remainder = { cash = 0, strength = 0 }
		remainders[player] = remainder
	end
	local total = amount + (if key == "cash" then remainder.cash else remainder.strength)
	local whole = math.floor(total)
	if key == "cash" then
		remainder.cash = total - whole
	else
		remainder.strength = total - whole
	end
	return whole
end

function EconomyService.format(amount: number): string
	if amount < 1000 then
		return tostring(math.floor(amount))
	end
	local tier = math.min(math.floor(math.log10(amount) / 3), #SUFFIXES - 1)
	local scaled = amount / 1000 ^ tier
	local step = if scaled < 10 then 100 elseif scaled < 100 then 10 else 1
	local rounded = math.floor(scaled * step + 1e-6) / step -- three digits, never rounded up
	return `{string.format("%.12g", rounded)}{SUFFIXES[tier + 1]}`
end

function EconomyService.addCash(player: Player, base: number, applyMult: boolean?): number
	local data = DataService.get(player)
	if not data or not isValidAmount(base) then
		return 0
	end
	local amount = if applyMult then base * StatService.cashMultiplier(player) else base
	if not isValidAmount(amount) then
		return 0
	end
	local before = data.cash
	data.cash = math.min(before + takeWhole(player, "cash", amount), MAX_BALANCE)
	local added = data.cash - before
	if added > 0 then
		DataService.changed(player, "cash")
	end
	return added
end

function EconomyService.addStrength(player: Player, base: number): number
	local data = DataService.get(player)
	if not data or not isValidAmount(base) then
		return 0
	end
	local amount = base * StatService.strengthMultiplier(player)
	if not isValidAmount(amount) then
		return 0
	end
	local before = data.strength
	data.strength = math.min(before + takeWhole(player, "strength", amount), MAX_BALANCE)
	local added = data.strength - before
	if added > 0 then
		DataService.changed(player, "strength")
		StatService.refresh(player) -- walk speed depends on strength
	end
	return added
end

function EconomyService.trySpend(player: Player, cost: number): boolean
	local data = DataService.get(player)
	if not data or not isValidAmount(cost) or data.cash < cost then
		return false
	end
	data.cash -= cost
	DataService.changed(player, "cash")
	return true
end

local function sellItem(player: Player, itemUid: unknown): ActionResult
	local data = DataService.get(player)
	if not data then
		return result(false, "Your data is still loading.")
	end
	if type(itemUid) ~= "string" or #itemUid > 64 then
		return result(false, "That item can't be sold.")
	end
	if throttled(player, "SellItem") then
		return result(false, "Slow down a moment.")
	end

	local value = 0
	local count = 0
	for index = #data.stash, 1, -1 do
		local item = data.stash[index]
		if itemUid == "ALL" or item.uid == itemUid then
			table.remove(data.stash, index)
			count += 1
			if isValidAmount(item.value) then
				value += item.value
			end
			if itemUid ~= "ALL" then
				break
			end
		end
	end
	if count == 0 then
		return result(
			false,
			if itemUid == "ALL" then "Your stash is empty." else "That item is no longer in your stash."
		)
	end

	DataService.changed(player, "stash")
	local earned = EconomyService.addCash(player, value, true)
	local noun = if count == 1 then "item" else "items"
	return result(true, `Sold {count} {noun} for ${EconomyService.format(earned)}!`)
end

local function buyTool(player: Player, id: unknown): ActionResult
	local data = DataService.get(player)
	if not data then
		return result(false, "Your data is still loading.")
	end
	local def = if type(id) == "string" then GameConfig.tool(id) else nil
	if not def then
		return result(false, "That tool doesn't exist.")
	end
	if throttled(player, "BuyTool") then
		return result(false, "Slow down a moment.")
	end
	if data.ownedTools[def.id] then
		return result(false, "You already own that tool.")
	end
	if not EconomyService.trySpend(player, def.cost) then
		return result(false, `You need ${EconomyService.format(def.cost)}.`)
	end
	data.ownedTools[def.id] = true
	data.equippedTool = def.id
	DataService.changed(player, "ownedTools", "equippedTool")
	return result(true, `{def.name} bought and equipped!`)
end

local function equipTool(player: Player, id: unknown): ActionResult
	local data = DataService.get(player)
	if not data then
		return result(false, "Your data is still loading.")
	end
	local def = if type(id) == "string" then GameConfig.tool(id) else nil
	if not def then
		return result(false, "That tool doesn't exist.")
	end
	if throttled(player, "EquipTool") then
		return result(false, "Slow down a moment.")
	end
	if not data.ownedTools[def.id] then
		return result(false, "You don't own that tool yet.")
	end
	if data.equippedTool ~= def.id then
		data.equippedTool = def.id
		DataService.changed(player, "equippedTool")
	end
	return result(true, `{def.name} equipped.`)
end

local function setSetting(player: Player, key: unknown, value: unknown)
	local data = DataService.get(player)
	if not data or type(value) ~= "boolean" then
		return
	end
	local now = os.clock()
	local current = settingsWindow[player]
	local window = if current and now - current.startedAt <= SETTINGS_WINDOW
		then current
		else { startedAt = now, count = 0 }
	settingsWindow[player] = window
	window.count += 1
	if window.count > SETTINGS_PER_WINDOW then
		return
	end

	if key == "music" then
		data.settings.music = value
	elseif key == "sfx" then
		data.settings.sfx = value
	elseif key == "lowGraphics" then
		data.settings.lowGraphics = value
	else
		return
	end
	DataService.changed(player, "settings")
end

local function claimDaily(player: Player): ActionResult
	local data = DataService.get(player)
	if not data then
		return result(false, "Your data is still loading.")
	end
	local now = os.time()
	local today = now // SECONDS_PER_DAY
	if data.dailyLastDay >= today then
		local minutes = math.ceil((SECONDS_PER_DAY - now % SECONDS_PER_DAY) / 60)
		return result(false, `Come back in {minutes // 60}h {minutes % 60}m.`)
	end

	-- dailyStreak is the reward day (1 to 7) of the latest claim.
	local streak = 1
	if data.dailyLastDay == today - 1 then
		streak = data.dailyStreak % #GameConfig.Daily + 1
	end
	data.dailyLastDay = today
	data.dailyStreak = streak
	DataService.changed(player, "dailyLastDay", "dailyStreak")
	local earned = EconomyService.addCash(player, GameConfig.Daily[streak].cash)
	return result(true, `Day {streak} reward: ${EconomyService.format(earned)}!`)
end

function EconomyService.init()
	Remotes.func("SellItem").OnServerInvoke = sellItem
	Remotes.func("BuyTool").OnServerInvoke = buyTool
	Remotes.func("EquipTool").OnServerInvoke = equipTool
	Remotes.func("ClaimDaily").OnServerInvoke = claimDaily
	Remotes.event("SetSetting").OnServerEvent:Connect(setSetting)
end

function EconomyService.onPlayerLeaving(player: Player)
	remainders[player] = nil
	lastAction[player] = nil
	settingsWindow[player] = nil
end

return EconomyService
