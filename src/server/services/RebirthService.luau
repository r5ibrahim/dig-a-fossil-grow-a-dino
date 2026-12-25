--!strict
-- Trades run progress for permanent multipliers.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local GameConfig = require(Shared.GameConfig)
local RarityLook = require(Shared.RarityLook)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)
local EconomyService = require(script.Parent.EconomyService)
local StatService = require(script.Parent.StatService)

type ActionResult = Types.ActionResult

local RebirthService = {}

local function result(ok: boolean, message: string): ActionResult
	return { ok = ok, message = message }
end

local function rebirth(player: Player): ActionResult
	local data = DataService.get(player)
	if not data then
		return result(false, "Your data is still loading.")
	end
	if player:GetAttribute("Carrying") then
		return result(false, "Drop or secure your loot first!")
	end
	local cost = GameConfig.rebirthCost(data.rebirths)
	if not EconomyService.trySpend(player, cost) then
		return result(false, `You need ${EconomyService.format(cost)} to rebirth.`)
	end

	-- Dinos, mounts, trails, codes, index and pen slots are kept.
	local starterTool = GameConfig.Tools[1].id
	data.rebirths += 1
	data.cash = 0
	data.strength = 0
	table.clear(data.ownedTools)
	data.ownedTools[starterTool] = true
	data.equippedTool = starterTool
	data.trainingLevel = 1
	data.eggTier = 1
	data.eggXp = 0
	data.eggMutation = GameConfig.Mutations[1].id
	table.clear(data.stash)

	DataService.changed(
		player,
		"rebirths",
		"cash",
		"strength",
		"ownedTools",
		"equippedTool",
		"trainingLevel",
		"eggTier",
		"eggXp",
		"eggMutation",
		"stash"
	)
	StatService.refresh(player)
	if player.Character then
		RarityLook.mark(player.Character, "Player", RarityLook.rebirths(data.rebirths))
	end
	return result(true, `Rebirth {data.rebirths} complete! Your multipliers went up.`)
end

function RebirthService.init()
	Remotes.func("Rebirth").OnServerInvoke = rebirth
end

return RebirthService
