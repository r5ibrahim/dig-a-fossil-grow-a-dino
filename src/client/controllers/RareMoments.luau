--!strict
-- Notices rare finds, purchases and rebirths from what the client already hears, and picks the effect for each.
-- A mutated break and the pick-up it causes count as one find, so they are never both celebrated in full.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetLibrary = require(Shared:WaitForChild("assets"):WaitForChild("AssetLibrary"))
local AudioController = require(script.Parent:WaitForChild("AudioController"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local HatchScene = require(script.Parent:WaitForChild("HatchScene"))
local HatchThemes = require(script.Parent:WaitForChild("HatchThemes"))
local MomentFx = require(script.Parent:WaitForChild("MomentFx"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local RewardFx = require(script.Parent:WaitForChild("RewardFx"))
local Types = require(Shared:WaitForChild("Types"))
local UIKit = require(script.Parent.Parent:WaitForChild("ui"):WaitForChild("UIKit"))
local VfxController = require(script.Parent:WaitForChild("VfxController"))

local SAME_FIND_SECONDS = 1.5
local SAME_FIND_STUDS = 40
local OTHERS_RANK = 3 -- how rare another player's find must be to show here
local PENDING_SECONDS = 60 -- a purchase older than this is no longer news

local TOOL_THEMES: { [string]: string } = {
	StonePick = "rock",
	IronPick = "shield",
	BoneDrill = "bone",
	LaserExcavator = "lava",
	CosmicJackhammer = "star",
}
local MOUNT_THEMES: { [string]: string } =
	{ Raptor = "leaf", Triceratops = "shield", Pterodactyl = "feather", InfernalRex = "lava" }
local TRAIL_RANKS: { [string]: number } = { Amber = 2, Lava = 4, Rainbow = 6, Galaxy = 8 }
local REBIRTH_THEMES = { "leaf", "water", "feather", "crystal", "sun", "lava", "star", "divine" }

local RareMoments = {}
local localPlayer = Players.LocalPlayer
local lastBreak = { at = -math.huge, position = Vector3.zero, mutation = "" }
local carried: Types.LootItem? = nil -- the last item this player held, until it is secured
local modalOpen = false
local pending: { at: number, run: () -> () }? = nil
local flushing = false

local function feetOf(player: Player): MomentFx.Follow
	return function()
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		return if root and root:IsA("BasePart") then root.Position - Vector3.new(0, 2.8, 0) else nil
	end
end
local myFeet = feetOf(localPlayer)

local function describe(item: Types.LootItem): string
	local words = {}
	for _, word in { item.size, item.mutation } do
		if word ~= "Normal" then
			table.insert(words, string.upper(word))
		end
	end
	table.insert(words, string.upper(item.kind))
	return table.concat(words, " ")
end

local function announce(text: string, color: Color3, height: number)
	local feet = myFeet()
	if feet then
		VfxController.popup(text, color, feet + Vector3.new(0, height, 0))
	end
end

-- Called by FeedbackController for every mutated node that breaks, whoever broke it.
function RareMoments.broke(position: Vector3, mutation: string)
	local look = RarityLook.loot("Fossil", mutation, "Normal")
	if look then
		lastBreak = { at = os.clock(), position = position, mutation = mutation }
		MomentFx.eruption(position, look, HatchThemes.forMutation(mutation))
	end
end

-- True when the item comes from a break that was celebrated a moment ago.
local function alreadyShown(item: Types.LootItem, feet: Vector3): boolean
	return item.mutation == lastBreak.mutation
		and os.clock() - lastBreak.at < SAME_FIND_SECONDS
		and (feet - lastBreak.position).Magnitude < SAME_FIND_STUDS
end

local function onCarryChanged(userId: number, item: Types.LootItem?)
	if not item then
		return -- dropped, stolen or secured; the stash tells which
	end
	local mine = userId == localPlayer.UserId
	if mine then
		carried = item
	end
	local player = Players:GetPlayerByUserId(userId)
	local look = RarityLook.loot(item.kind, item.mutation, item.size)
	if not player or not look or (not mine and look.rank < OTHERS_RANK) then
		return
	end
	local follow = feetOf(player)
	local feet = follow()
	if not feet then
		return
	end
	if alreadyShown(item, feet) then
		-- The break covered the mutation, so only an unusual size is still worth showing.
		local sizeLook = RarityLook.loot(item.kind, "Normal", item.size)
		if not sizeLook then
			return
		end
		look = { rank = sizeLook.rank, color = look.color, accent = look.accent }
	end
	MomentFx.claim(follow, look, HatchThemes.forMutation(item.mutation))
	if mine then
		announce(`{describe(item)}!`, look.color, 8)
		AudioController.play("Success")
	end
end

local function onStash(stash: { Types.LootItem })
	local item = carried
	if not item then
		return
	end
	for _, stored in stash do
		if stored.uid == item.uid then
			carried = nil
			local look = RarityLook.loot(item.kind, item.mutation, item.size)
			if look then
				MomentFx.secured(myFeet, look, HatchThemes.forMutation(item.mutation))
				announce("SECURED!", look.color, 7)
				AudioController.play("Evolve")
			end
			return
		end
	end
end

-- Purchases happen inside a menu, so their moment waits until the player can see the world.
local function flush()
	if flushing then
		return
	end
	flushing = true
	while pending and not modalOpen do
		if HatchScene.isPlaying() then
			task.wait(0.5)
			continue
		end
		local moment = pending
		pending = nil
		if moment and os.clock() - moment.at < PENDING_SECONDS then
			xpcall(moment.run, function(message: unknown)
				warn(`[RareMoments] {message}`)
			end)
		end
	end
	flushing = false
end

local function later(run: () -> ())
	pending = { at = os.clock(), run = run } -- only the newest purchase is shown
	flush()
end

-- Calls back with each id that becomes owned after joining.
local function onNewlyOwned(key: string, callback: (id: string) -> ())
	local known: { [string]: boolean }? = nil
	ClientState.observe(key, function(owned: { [string]: boolean })
		local before = known
		known = table.clone(owned)
		if before then
			for id, has in owned do
				if has and not before[id] then
					callback(id)
				end
			end
		end
	end)
end

local function onTool(id: string)
	local def, look = GameConfig.tool(id), RarityLook.tool(id)
	if def and look then
		later(function()
			AudioController.play("Evolve")
			announce(`{def.name}!`, look.color, 13)
			local theme = HatchThemes.named(TOOL_THEMES[id] or "rock")
			RewardFx.showcase(myFeet, look, theme, AssetLibrary.tool(id), 4 + look.rank * 0.25)
		end)
	end
end

local function onMount(id: string)
	local def, look = GameConfig.mount(id), RarityLook.mount(id)
	if def and look then
		later(function()
			AudioController.play("Evolve")
			announce(`{def.name}!`, look.color, 9)
			local model = AssetLibrary.dino(def.archetype, def.color, def.accent, def.id)
			RewardFx.gallop(myFeet, look, HatchThemes.named(MOUNT_THEMES[id] or "rock"), model)
		end)
	end
end

local function onTrail(id: string)
	local def = GameConfig.trail(id)
	if def then
		later(function()
			local colors = def.colors
			local look = { rank = TRAIL_RANKS[id] or 2, color = colors[1], accent = colors[#colors] }
			AudioController.play("Evolve")
			announce(`{def.name}!`, look.color, 9)
			RewardFx.ribbons(myFeet, look, colors)
		end)
	end
end

local function onRebirth(count: number)
	local look = RarityLook.rebirths(count)
	if look then
		UIKit.closeAll()
		later(function()
			AudioController.play("BossEnd")
			announce(`REBIRTH {count}!`, look.color, 9)
			RewardFx.rebirth(myFeet, look, HatchThemes.named(REBIRTH_THEMES[look.rank]))
		end)
	end
end

function RareMoments.start()
	UIKit.onModalChanged(function(openId: string?)
		modalOpen = openId ~= nil
		if not modalOpen then
			flush()
		end
	end)
	Remotes.event("CarryChanged").OnClientEvent:Connect(onCarryChanged)
	ClientState.observe("stash", onStash)
	onNewlyOwned("ownedTools", onTool)
	onNewlyOwned("ownedMounts", onMount)
	onNewlyOwned("ownedTrails", onTrail)
	local rebirths: number? = nil
	ClientState.observe("rebirths", function(count: number)
		local before = rebirths
		rebirths = count
		if before and count > before then
			onRebirth(count)
		end
	end)
end

return RareMoments
