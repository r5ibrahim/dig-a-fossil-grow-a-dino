--!strict
-- Decides how strong an effect each thing gets (rank 1 to 8, like GameConfig.RarityOrder) and marks it.
-- The server marks models; the client's RarityVfx draws the aura.
local CollectionService = game:GetService("CollectionService")

local GameConfig = require(script.Parent.GameConfig)

export type Kind = "Dino" | "Mount" | "Tool" | "Egg" | "Loot" | "Trap" | "Training" | "Player"
export type Look = { rank: number, color: Color3, accent: Color3, id: string? } -- id is set for tools
-- How one mutation looks on a meteor. rank is the mutation's own, 1 (Normal) to 9 (Galaxy).
export type Meteor = {
	rank: number,
	glow: Color3,
	accent: Color3,
	body: Color3,
	bodyDark: Color3,
	stage: Color3, -- the stage's accent, bright enough to glow
	ground: Color3,
	material: Enum.Material,
	shell: number, -- transparency of the coat over a textured rock: higher keeps more of the stage's look
}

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
for id, look in TOOLS do
	look.id = id
end
local MOUNT_RANKS: { [string]: number } = { Raptor = 2, Triceratops = 4, Pterodactyl = 5, InfernalRex = 7 }
local PLAIN_LOOT = { Amber = rgb(255, 175, 50), Fossil = rgb(255, 235, 190) }

local M = Enum.Material
local function coat(
	glow: Color3,
	accent: Color3,
	body: Color3,
	bodyDark: Color3,
	material: Enum.Material,
	shell: number
)
	return { glow = glow, accent = accent, body = body, bodyDark = bodyDark, material = material, shell = shell }
end

-- Meteor colours per mutation, before the stage tints them. Normal uses its stage's rock and accent instead.
local METEORS = {
	Normal = coat(rgb(255, 160, 50), rgb(255, 215, 140), rgb(111, 98, 128), rgb(94, 82, 112), M.Slate, 1),
	Gold = coat(rgb(255, 215, 50), rgb(255, 250, 185), rgb(245, 180, 30), rgb(205, 130, 15), M.SmoothPlastic, 0.45),
	Diamond = coat(rgb(140, 245, 255), rgb(240, 255, 255), rgb(130, 215, 255), rgb(75, 160, 235), M.Glass, 0.45),
	Magma = coat(rgb(255, 100, 20), rgb(255, 200, 60), rgb(95, 42, 38), rgb(52, 26, 32), M.Basalt, 0.35),
	Frozen = coat(rgb(175, 232, 255), rgb(255, 255, 255), rgb(170, 220, 255), rgb(105, 175, 242), M.Ice, 0.4),
	Void = coat(rgb(195, 55, 255), rgb(255, 140, 255), rgb(52, 18, 96), rgb(30, 10, 58), M.SmoothPlastic, 0.3),
	Astral = coat(rgb(130, 160, 255), rgb(255, 238, 180), rgb(72, 88, 215), rgb(38, 44, 145), M.SmoothPlastic, 0.4),
	Divine = coat(rgb(255, 238, 135), rgb(255, 255, 255), rgb(255, 240, 205), rgb(238, 205, 135), M.Marble, 0.35),
	Galaxy = coat(rgb(255, 95, 228), rgb(90, 230, 255), rgb(95, 35, 180), rgb(48, 18, 105), M.SmoothPlastic, 0.3),
}

-- The two rock shades of each stage's meteors (from the Blender scripts), for chips and debris.
local ROCKS: { { Color3 } } = {
	{ rgb(111, 98, 128), rgb(94, 82, 112) },
	{ rgb(143, 92, 102), rgb(120, 75, 91) },
	{ rgb(125, 118, 156), rgb(105, 99, 135) },
	{ rgb(102, 69, 95), rgb(82, 55, 84) },
	{ rgb(95, 112, 172), rgb(77, 92, 150) },
	{ rgb(150, 112, 106), rgb(124, 90, 100) },
	{ rgb(142, 111, 159), rgb(119, 91, 142) },
	{ rgb(74, 47, 130), rgb(53, 39, 110) },
	{ rgb(237, 184, 106), rgb(214, 148, 75) },
	{ rgb(122, 84, 143), rgb(102, 68, 125) },
	{ rgb(86, 112, 184), rgb(70, 90, 162) },
	{ rgb(99, 90, 140), rgb(60, 50, 104) },
	{ rgb(101, 44, 80), rgb(78, 32, 68) },
	{ rgb(129, 137, 208), rgb(107, 114, 186) },
	{ rgb(116, 68, 180), rgb(92, 52, 154) },
	{ rgb(90, 102, 204), rgb(71, 78, 170) },
	{ rgb(119, 68, 176), rgb(94, 49, 150) },
}

-- Some stage colours are nearly black, which would not glow.
local function bright(color: Color3): Color3
	local hue, saturation, value = color:ToHSV()
	return Color3.fromHSV(hue, saturation, math.max(value, 0.8))
end

function RarityLook.meteor(mutationId: string, zoneId: number?): Meteor
	local mutation = GameConfig.mutation(mutationId)
	local zone = GameConfig.Zones[zoneId or 1] or GameConfig.Zones[1]
	local base = (METEORS :: any)[mutation.id] or METEORS.Normal
	local stage = bright(zone.accent)
	local plain = mutation.rank <= 1
	local rock = ROCKS[zone.id] or ROCKS[1]
	return {
		rank = mutation.rank,
		glow = if plain then stage else (base.glow :: Color3):Lerp(stage, 0.12),
		accent = if plain then stage else (base.accent :: Color3):Lerp(stage, 0.45),
		body = if plain then rock[1] else (base.body :: Color3):Lerp(zone.ground, 0.15),
		bodyDark = if plain then rock[2] else (base.bodyDark :: Color3):Lerp(zone.ground, 0.15),
		stage = stage,
		ground = zone.ground,
		material = base.material,
		shell = base.shell,
	}
end

function RarityLook.mark(instance: Instance, kind: Kind, look: Look?)
	if not look or look.rank < 1 then
		CollectionService:RemoveTag(instance, RarityLook.TAG)
		return
	end
	instance:SetAttribute("VfxKind", kind)
	instance:SetAttribute("VfxColor", look.color)
	instance:SetAttribute("VfxAccent", look.accent)
	instance:SetAttribute("VfxTool", look.id) -- nil for everything but tools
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
