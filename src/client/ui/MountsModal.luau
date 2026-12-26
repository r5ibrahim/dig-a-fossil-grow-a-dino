--!strict
-- Mounts and trails: buy, equip, take off.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ToolsModal = require(script.Parent:WaitForChild("ToolsModal"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local MountsModal = {}

local function details(def: any): string
	local text = `{def.speedMult}x speed, {def.strengthMult}x strength`
	return if def.rebirths > 0 then `{text}, {def.rebirths}+ rebirths` else text
end

function MountsModal.start()
	local _, content = UIKit.modal("Mounts", "Mounts & Trails")
	ToolsModal.list(content)
	ToolsModal.heading(content, 1, "Mounts")
	local renderMounts = ToolsModal.shelf(content, 2, {
		defs = GameConfig.Mounts,
		owned = "ownedMounts",
		equipped = "equippedMount",
		buy = "BuyMount",
		equip = "EquipMount",
		removable = true,
		details = details,
		colors = function()
			return { UIKit.Theme.colors.slotEmpty }
		end,
		build = function(library, def)
			return library.dino(def.archetype, def.color, def.accent, "Mount_" .. def.id)
		end,
	})
	ToolsModal.heading(content, 3, "Trails")
	local renderTrails = ToolsModal.shelf(content, 4, {
		defs = GameConfig.Trails,
		owned = "ownedTrails",
		equipped = "equippedTrail",
		buy = "BuyTrail",
		equip = "EquipTrail",
		removable = true,
		details = details,
		colors = function(def)
			return def.colors
		end,
	})
	local keys = { "cash", "rebirths", "ownedMounts", "equippedMount", "ownedTrails", "equippedTrail" }
	ToolsModal.watch("Mounts", keys, function()
		renderMounts()
		renderTrails()
	end)
end

-- Shop summary: how many are owned and the next one to buy.
function MountsModal.summary(defs: { any }, owned: { [string]: boolean }): string
	local count = 0
	local nextDef: any = nil
	for _, def in defs do
		if owned[def.id] or def.cost == 0 then
			count += 1
		elseif not nextDef then
			nextDef = def
		end
	end
	local upcoming = if nextDef then `Next: {nextDef.name}, {Format.cash(nextDef.cost)}` else "You own them all!"
	return `{count}/{#defs} owned\n{upcoming}`
end

return MountsModal
