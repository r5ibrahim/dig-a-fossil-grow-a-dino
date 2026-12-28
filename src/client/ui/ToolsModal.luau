--!strict
-- Tools: buy and equip.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local ToolsModal = {}

function ToolsModal.color(def: any): Color3
	local look = RarityLook.tool(def.id)
	return Widgets.rarityOfRank(if look then look.rank else 1)
end

function ToolsModal.start()
	local _, content = UIKit.modal("Tools", "Dig Tools")
	Widgets.list(content)
	local render = Widgets.shelf(content, 1, {
		defs = GameConfig.Tools,
		owned = "ownedTools",
		equipped = "equippedTool",
		buy = "BuyTool",
		equip = "EquipTool",
		removable = false,
		details = function(def)
			return `{Format.number(def.power)} Power\n+{Format.number(def.strengthGain)} Strength per hit`
		end,
		color = ToolsModal.color,
		build = function(library, def)
			return library.tool(def.id)
		end,
	})
	Widgets.watch("Tools", { "cash", "ownedTools", "equippedTool" }, render)
end

return ToolsModal
