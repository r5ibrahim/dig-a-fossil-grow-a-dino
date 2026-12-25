--!strict
-- Decides how strong an effect each thing gets (rank 1 to 8, like GameConfig.RarityOrder) and marks it.
-- The server marks models; the client's RarityVfx draws the aura.
local CollectionService = game:GetService("CollectionService")

local GameConfig = require(script.Parent.GameConfig)

export type Kind = "Dino" | "Mount" | "Tool" | "Egg" | "Loot" | "Trap" | "Training" | "Player"
export type Look = { rank: number, color: Color3, accent: Color3 }

local RarityLook = { TAG = "RarityVfx", MAX_RANK = 8 }

local rgb = Color3.fromRGB
local TOOLS: { [string]: Look } = {
	WoodenShovel = { rank = 1, color = rgb(200, 150, 95), accent = rgb(240, 215, 160) },
	StonePick = { rank = 2, color = rgb(175, 185, 200), accent = rgb(235, 240, 250) },
	IronPick = { rank = 3, color = rgb(120, 190, 255), accent = rgb(240, 250, 255) },
	BoneDrill = { rank = 5, color = rgb(255, 200, 90), accent = rgb(255, 245, 210) },
	LaserExcavator = { rank = 6, color = rgb(255, 60, 80), accent = rgb(255, 170, 90) },
	CosmicJackhammer = { rank = 8, color = rgb(170, 90, 255), accent = rgb(90, 235, 255) },
	BoneClub = { rank = 2, color = rgb(255, 240, 205), accent = rgb(255, 225, 70) },
}
local MOUNT_RANKS: { [string]: number } = { Raptor = 2, Triceratops = 4, Pterodactyl = 5, InfernalRex = 7 }
local PLAIN_LOOT = { Amber = rgb(255, 175, 50), Fossil = rgb(255, 235, 190) }

function RarityLook.mark(instance: Instance, kind: Kind, look: Look?)
	if not look or look.rank < 1 then
		CollectionService:RemoveTag(instance, RarityLook.TAG)
		return
	end
	instance:SetAttribute("VfxKind", kind)
	instance:SetAttribute("VfxColor", look.color)
	instance:SetAttribute("VfxAccent", look.accent)
	instance:SetAttribute("VfxRank", math.clamp(math.floor(look.rank), 1, RarityLook.MAX_RANK)) -- last: clients rebuild on it
	CollectionService:AddTag(instance, RarityLook.TAG)
end

function RarityLook.read(instance: Instance): Look?
	local rank, color = instance:GetAttribute("VfxRank"), instance:GetAttribute("VfxColor")
	local accent = instance:GetAttribute("VfxAccent")
	if type(rank) ~= "number" or typeof(color) ~= "Color3" or typeof(accent) ~= "Color3" then
		return nil
	end
	return { rank = rank, color = color, accent = accent }
end

function RarityLook.dino(dinoId: string): Look?
	local def = GameConfig.DinoById[dinoId]
	if not def then
		return nil
	end
	-- Secret's own colour is nearly black, which would not glow.
	local color = if def.rarity == "Secret" then def.accent else GameConfig.RarityColors[def.rarity]
	return { rank = table.find(GameConfig.RarityOrder, def.rarity) or 1, color = color, accent = def.accent }
end

-- An egg looks as rare as the dino it is named after.
function RarityLook.egg(tier: number): Look?
	local egg = GameConfig.Eggs[tier]
	for _, def in GameConfig.Dinos do
		if egg and def.tier == tier and def.id ~= GameConfig.BossDinoId then
			local look = RarityLook.dino(def.id)
			return if look then { rank = look.rank, color = look.color, accent = egg.accent } else nil
		end
	end
	return nil
end

function RarityLook.tool(id: string): Look?
	return TOOLS[id]
end

function RarityLook.mount(id: string): Look?
	local def = GameConfig.mount(id)
	return if def then { rank = MOUNT_RANKS[id] or 1, color = def.accent, accent = def.color } else nil
end

-- Mutation adds one rank per step and size adds two, so plain loot gets no aura.
function RarityLook.loot(kind: string, mutationId: string, sizeId: string): Look?
	local mutation = GameConfig.mutation(mutationId)
	local sizeSteps = (table.find(GameConfig.Sizes, GameConfig.size(sizeId)) or 1) - 1
	local rank = math.min(mutation.rank - 1 + sizeSteps * 2, RarityLook.MAX_RANK)
	if rank < 1 then
		return nil
	end
	local plain = if kind == "Amber" then PLAIN_LOOT.Amber else PLAIN_LOOT.Fossil
	return { rank = rank, color = if mutation.rank > 1 then mutation.color else plain, accent = plain }
end

function RarityLook.training(level: number): Look
	local rank = 1 + math.floor((level - 1) / 5)
	return { rank = rank, color = rgb(255, 120, 80), accent = rgb(255, 215, 90) }
end

function RarityLook.rebirths(count: number): Look?
	if count < 1 then
		return nil
	end
	local rank = math.min(count, RarityLook.MAX_RANK)
	local color = GameConfig.RarityColors[GameConfig.RarityOrder[rank]]
	return { rank = rank, color = if rank == 7 then rgb(255, 110, 190) else color, accent = rgb(255, 225, 120) }
end

function RarityLook.trap(kind: string): Look
	local color = if kind == "Tar" then rgb(170, 110, 220) else rgb(255, 90, 75)
	return { rank = 3, color = color, accent = color }
end

function RarityLook.boss(): Look
	return { rank = 8, color = rgb(255, 110, 190), accent = rgb(255, 180, 60) }
end

return RarityLook
