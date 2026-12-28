--!strict
-- Mounts and trails: buy, equip, take off.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local MountsModal = {}

local TRAIL_RARITY = { Amber = "Uncommon", Lava = "Rare", Rainbow = "Epic", Galaxy = "Mythic" }

local function details(def: any): string
	return `x{def.speedMult} Speed\nx{def.strengthMult} Strength`
end

function MountsModal.mountColor(def: any): Color3
	local look = RarityLook.mount(def.id)
	return Widgets.rarityOfRank(if look then look.rank else 1)
end

function MountsModal.trailColor(def: any): Color3
	return Skin.rarity[TRAIL_RARITY[def.id] or "Common"]
end

function MountsModal.start()
	local _, content = UIKit.modal("Mounts", "Mounts & Trails")
	Widgets.list(content)
	Widgets.heading(content, 1, "Mounts", "footprint")
	local renderMounts = Widgets.shelf(content, 2, {
		defs = GameConfig.Mounts,
		owned = "ownedMounts",
		equipped = "equippedMount",
		buy = "BuyMount",
		equip = "EquipMount",
		removable = true,
		details = details,
		color = MountsModal.mountColor,
		build = function(library, def)
			return library.dino(def.archetype, def.color, def.accent, "Mount_" .. def.id)
		end,
	})
	Widgets.heading(content, 3, "Trails", "sparkle")
	local renderTrails = Widgets.shelf(content, 4, {
		defs = GameConfig.Trails,
		owned = "ownedTrails",
		equipped = "equippedTrail",
		buy = "BuyTrail",
		equip = "EquipTrail",
		removable = true,
		details = details,
		color = MountsModal.trailColor,
		swatch = function(def)
			return def.colors
		end,
	})
	local keys = { "cash", "rebirths", "ownedMounts", "equippedMount", "ownedTrails", "equippedTrail" }
	Widgets.watch("Mounts", keys, function()
		renderMounts()
		renderTrails()
	end)
end

return MountsModal
