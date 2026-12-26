--!strict
-- All tuning lives here. Pure data and pure functions only.
local Types = require(script.Parent.Types)

local rgb = Color3.fromRGB
local GameConfig = {}

-- World layout (studs). Floor top is y = 0 everywhere. Hub is z > 0, zones run towards -z.
GameConfig.World = {
	safeLineZ = 0,
	hubWidth = 256,
	hubDepth = 250,
	stageWidth = 120, -- between the feet of the two walls
	wallDepth = 24,
	zoneDepth = 120,
	zoneGap = 8,
	plotCount = 8,
	plotSize = Vector3.new(54, 1, 72),
	spawn = Vector3.new(0, 0, 44), -- facing the gate
}

-- The meteors of one stage. Distances are between upright collision cylinders.
GameConfig.Meteors = {
	perStage = 16,
	gap = 5,
	trailWidth = 12, -- kept clear along the middle of the stage
	-- Wider meteor models are drawn smaller. Above about 8, 16 no longer fit beside a winding trail.
	maxRadius = 8,
}

function GameConfig.zoneCenterZ(zoneId: number): number
	local w = GameConfig.World
	return -(w.zoneGap + w.zoneDepth / 2 + (zoneId - 1) * (w.zoneDepth + w.zoneGap))
end

function GameConfig.zoneAt(z: number): number? -- nil in the hub
	local w = GameConfig.World
	if z >= w.safeLineZ then
		return nil
	end
	return math.clamp(math.ceil(-z / (w.zoneDepth + w.zoneGap)), 1, #GameConfig.Zones)
end

local function zone(id: number, name: string, strengthReq: number, ground: Color3, accent: Color3): Types.ZoneDef
	return {
		id = id,
		name = name,
		strengthReq = strengthReq,
		nodeHp = math.floor(6 * 2.1 ^ (id - 1)),
		baseXp = math.floor(10 * 2.2 ^ (id - 1)),
		baseValue = math.floor(15 * 2.5 ^ (id - 1)),
		ground = ground,
		accent = accent,
	}
end

GameConfig.Zones = {
	zone(1, "Amber Meadow", 0, rgb(120, 200, 80), rgb(255, 170, 40)),
	zone(2, "Tar Pits", 100, rgb(110, 90, 70), rgb(35, 30, 35)),
	zone(3, "Fern Valley", 400, rgb(60, 160, 80), rgb(130, 230, 90)),
	zone(4, "Volcano Ridge", 1500, rgb(90, 60, 60), rgb(255, 90, 30)),
	zone(5, "Glacier Cavern", 5e3, rgb(190, 230, 255), rgb(90, 190, 255)),
	zone(6, "Meteor Crater", 1.5e4, rgb(120, 90, 110), rgb(255, 120, 200)),
	zone(7, "Crystal Hollow", 4.5e4, rgb(100, 80, 170), rgb(90, 255, 230)),
	zone(8, "Obsidian Abyss", 1.3e5, rgb(45, 40, 60), rgb(170, 70, 255)),
	zone(9, "Bone Desert", 4e5, rgb(240, 205, 130), rgb(255, 250, 225)),
	zone(10, "Mushroom Marsh", 1.2e6, rgb(80, 130, 110), rgb(255, 90, 130)),
	zone(11, "Sunken Reef", 3.5e6, rgb(70, 180, 200), rgb(255, 140, 110)),
	zone(12, "Thunder Plateau", 1e7, rgb(110, 120, 150), rgb(255, 240, 80)),
	zone(13, "Molten Core", 3e7, rgb(130, 35, 25), rgb(255, 180, 30)),
	zone(14, "Sky Ruins", 9e7, rgb(215, 235, 255), rgb(255, 215, 90)),
	zone(15, "Void Rift", 2.7e8, rgb(35, 20, 60), rgb(200, 60, 255)),
	zone(16, "Starfall Expanse", 8e8, rgb(40, 50, 120), rgb(140, 220, 255)),
	zone(17, "Cosmic Nebula", 2.4e9, rgb(75, 30, 120), rgb(255, 110, 240)),
} :: { Types.ZoneDef }

GameConfig.Mutations = {
	{ id = "Normal", rank = 1, mult = 1, weight = 7000, color = rgb(255, 255, 255) },
	{ id = "Gold", rank = 2, mult = 2, weight = 1600, color = rgb(255, 205, 40) },
	{ id = "Diamond", rank = 3, mult = 4, weight = 750, color = rgb(120, 235, 255) },
	{ id = "Magma", rank = 4, mult = 8, weight = 350, color = rgb(255, 90, 25) },
	{ id = "Frozen", rank = 5, mult = 12, weight = 170, color = rgb(150, 210, 255) },
	{ id = "Void", rank = 6, mult = 20, weight = 80, color = rgb(120, 40, 200) },
	{ id = "Astral", rank = 7, mult = 40, weight = 32, color = rgb(110, 130, 255) },
	{ id = "Divine", rank = 8, mult = 50, weight = 13, color = rgb(255, 245, 170) },
	{ id = "Galaxy", rank = 9, mult = 75, weight = 5, color = rgb(230, 90, 255) },
} :: { Types.MutationDef }

GameConfig.Sizes = {
	-- scale is the look of dinos and loot, meteorScale of the meteor they come from; hpMult is how much tougher that meteor is
	{ id = "Normal", scale = 1, meteorScale = 1, hpMult = 1, xpMult = 1, valueMult = 1, weight = 88 },
	{ id = "Giant", scale = 1.5, meteorScale = 1.25, hpMult = 2.25, xpMult = 2.5, valueMult = 2, weight = 10 },
	{ id = "Colossal", scale = 2, meteorScale = 1.5, hpMult = 4, xpMult = 4, valueMult = 3.5, weight = 2 },
} :: { Types.SizeDef }

GameConfig.AmberChance = 0.3
GameConfig.AmberXpMult = 1.5
GameConfig.FossilMutationTransferChance = 0.25 -- amber always transfers a higher-ranked mutation

GameConfig.RarityOrder =
	{ "Common", "Uncommon", "Rare", "Epic", "Legendary", "Mythic", "Secret", "Celestial" } :: { Types.Rarity }
GameConfig.RarityColors = {
	Common = rgb(190, 195, 205),
	Uncommon = rgb(95, 215, 95),
	Rare = rgb(70, 150, 255),
	Epic = rgb(180, 85, 255),
	Legendary = rgb(255, 175, 40),
	Mythic = rgb(255, 65, 95),
	Secret = rgb(40, 40, 55),
	Celestial = rgb(120, 245, 255),
} :: { [string]: Color3 }

local function dino(
	id: string,
	name: string,
	archetype: string,
	rarity: Types.Rarity,
	tier: number,
	color: Color3,
	accent: Color3
): Types.DinoDef
	return {
		id = id,
		name = name,
		archetype = archetype,
		rarity = rarity,
		tier = tier,
		cashPerSec = math.floor(2 * 2.4 ^ (tier - 1)),
		color = color,
		accent = accent,
	}
end

-- Archetypes: Raptor, Trike, Stego, Spino, TRex, Ptero, Titan
GameConfig.Dinos = {
	dino("PebbleRaptor", "Pebble Raptor", "Raptor", "Common", 1, rgb(160, 160, 165), rgb(110, 110, 120)),
	dino("MossTrike", "Moss Trike", "Trike", "Common", 2, rgb(110, 175, 80), rgb(230, 220, 180)),
	dino("AmberRaptor", "Amber Raptor", "Raptor", "Common", 3, rgb(255, 165, 45), rgb(150, 80, 30)),
	dino("FernStego", "Fern Stego", "Stego", "Uncommon", 4, rgb(70, 185, 90), rgb(255, 210, 70)),
	dino("SwiftRaptor", "Swift Raptor", "Raptor", "Uncommon", 5, rgb(50, 175, 200), rgb(255, 120, 60)),
	dino("ShieldTrike", "Shield Trike", "Trike", "Rare", 6, rgb(80, 120, 230), rgb(255, 235, 200)),
	dino("SunsetStego", "Sunset Stego", "Stego", "Rare", 7, rgb(235, 100, 80), rgb(255, 200, 60)),
	dino("SkyPtero", "Sky Pterodactyl", "Ptero", "Rare", 8, rgb(120, 200, 255), rgb(255, 160, 60)),
	dino("RiverSpino", "River Spino", "Spino", "Epic", 9, rgb(40, 140, 150), rgb(255, 90, 90)),
	dino("TyrantRex", "Tyrant Rex", "TRex", "Epic", 10, rgb(130, 90, 60), rgb(230, 200, 140)),
	dino("FrostRex", "Frost Rex", "TRex", "Legendary", 11, rgb(180, 230, 255), rgb(70, 140, 230)),
	dino("MagmaRex", "Magma Rex", "TRex", "Legendary", 12, rgb(70, 35, 35), rgb(255, 100, 20)),
	dino("CrystalSpino", "Crystal Spino", "Spino", "Legendary", 13, rgb(110, 90, 210), rgb(90, 255, 230)),
	dino("ObsidianTrike", "Obsidian Trike", "Trike", "Mythic", 14, rgb(40, 35, 55), rgb(180, 80, 255)),
	dino("VoidTitan", "Void Titan", "Titan", "Mythic", 15, rgb(50, 20, 90), rgb(200, 60, 255)),
	dino("AstralPtero", "Astral Pterodactyl", "Ptero", "Secret", 16, rgb(70, 80, 200), rgb(160, 230, 255)),
	dino("CelestialTitan", "Celestial Titan", "Titan", "Celestial", 17, rgb(240, 245, 255), rgb(255, 215, 90)),
	dino("MeteorRex", "Meteor Rex", "TRex", "Secret", 16, rgb(90, 60, 90), rgb(255, 110, 190)), -- boss only
} :: { Types.DinoDef }

GameConfig.BossDinoId = "MeteorRex"
GameConfig.DinoById = {} :: { [string]: Types.DinoDef }
for _, def in GameConfig.Dinos do
	GameConfig.DinoById[def.id] = def
end

local function egg(tier: number, name: string, color: Color3, accent: Color3): Types.EggDef
	return { tier = tier, name = name, xpRequired = math.floor(40 * 2.6 ^ (tier - 1)), color = color, accent = accent }
end

-- xpRequired is the XP needed to evolve from this tier to the next
GameConfig.Eggs = {
	egg(1, "Stone Egg", rgb(150, 150, 155), rgb(100, 100, 110)),
	egg(2, "Moss Egg", rgb(120, 170, 90), rgb(70, 110, 60)),
	egg(3, "Amber Egg", rgb(255, 165, 40), rgb(255, 220, 110)),
	egg(4, "Fern Egg", rgb(60, 180, 90), rgb(170, 240, 110)),
	egg(5, "Raptor Egg", rgb(50, 170, 200), rgb(255, 120, 60)),
	egg(6, "Trike Egg", rgb(80, 120, 230), rgb(255, 235, 200)),
	egg(7, "Stego Egg", rgb(235, 110, 80), rgb(255, 205, 60)),
	egg(8, "Ptero Egg", rgb(130, 205, 255), rgb(255, 160, 60)),
	egg(9, "Spino Egg", rgb(40, 140, 150), rgb(255, 90, 90)),
	egg(10, "T-Rex Egg", rgb(140, 95, 60), rgb(235, 205, 145)),
	egg(11, "Frost Rex Egg", rgb(185, 230, 255), rgb(70, 140, 230)),
	egg(12, "Magma Rex Egg", rgb(75, 35, 35), rgb(255, 100, 20)),
	egg(13, "Crystal Egg", rgb(120, 95, 215), rgb(90, 255, 230)),
	egg(14, "Obsidian Egg", rgb(40, 35, 55), rgb(180, 80, 255)),
	egg(15, "Void Titan Egg", rgb(50, 20, 90), rgb(210, 70, 255)),
	egg(16, "Astral Egg", rgb(75, 85, 205), rgb(165, 235, 255)),
	egg(17, "Celestial Dino Egg", rgb(245, 248, 255), rgb(255, 215, 90)),
} :: { Types.EggDef }

-- Weighted hatch pool for an egg tier; the UI shows these odds.
function GameConfig.hatchPool(tier: number): { { id: string, weight: number } }
	local weights = { [-1] = 30, [0] = 50, [1] = 17, [2] = 3 }
	local pool = {}
	for _, def in GameConfig.Dinos do
		local weight = weights[def.tier - tier]
		if weight and def.id ~= GameConfig.BossDinoId then
			table.insert(pool, { id = def.id, weight = weight })
		end
	end
	return pool
end

GameConfig.Tools = {
	{ id = "WoodenShovel", name = "Wooden Shovel", order = 1, cost = 0, power = 1, strengthGain = 1, cooldown = 0.5 },
	{ id = "StonePick", name = "Stone Pick", order = 2, cost = 500, power = 3, strengthGain = 4, cooldown = 0.48 },
	{ id = "IronPick", name = "Iron Pick", order = 3, cost = 1.5e4, power = 10, strengthGain = 20, cooldown = 0.45 },
	{ id = "BoneDrill", name = "Bone Drill", order = 4, cost = 7.5e5, power = 40, strengthGain = 250, cooldown = 0.38 },
	{
		id = "LaserExcavator",
		name = "Laser Excavator",
		order = 5,
		cost = 6e7,
		power = 200,
		strengthGain = 6e3,
		cooldown = 0.32,
	},
	{
		id = "CosmicJackhammer",
		name = "Cosmic Jackhammer",
		order = 6,
		cost = 8e9,
		power = 1200,
		strengthGain = 2e5,
		cooldown = 0.25,
	},
} :: { Types.ToolDef }

function GameConfig.digDamage(toolPower: number, strength: number): number
	return math.max(1, math.floor(toolPower * (1 + (math.max(strength, 0) / 100) ^ 0.35)))
end

GameConfig.Mounts = {
	{
		id = "Raptor",
		name = "Raptor",
		archetype = "Raptor",
		cost = 2.5e4,
		rebirths = 0,
		speedMult = 1.35,
		strengthMult = 1.1,
		color = rgb(80, 190, 90),
		accent = rgb(255, 200, 60),
	},
	{
		id = "Triceratops",
		name = "Triceratops",
		archetype = "Trike",
		cost = 2e6,
		rebirths = 1,
		speedMult = 1.55,
		strengthMult = 1.3,
		color = rgb(90, 130, 230),
		accent = rgb(255, 235, 200),
	},
	{
		id = "Pterodactyl",
		name = "Pterodactyl",
		archetype = "Ptero",
		cost = 2e8,
		rebirths = 3,
		speedMult = 1.8,
		strengthMult = 1.6,
		color = rgb(255, 140, 70),
		accent = rgb(110, 210, 255),
	},
	{
		id = "InfernalRex",
		name = "Infernal Rex",
		archetype = "TRex",
		cost = 5e10,
		rebirths = 6,
		speedMult = 2.1,
		strengthMult = 2.2,
		color = rgb(60, 25, 30),
		accent = rgb(255, 80, 20),
	},
} :: { Types.MountDef }

GameConfig.Trails = {
	{
		id = "Amber",
		name = "Amber Trail",
		cost = 5e3,
		rebirths = 0,
		speedMult = 1.05,
		strengthMult = 1.05,
		colors = { rgb(255, 170, 40), rgb(255, 230, 130) },
	},
	{
		id = "Lava",
		name = "Lava Trail",
		cost = 5e5,
		rebirths = 0,
		speedMult = 1.1,
		strengthMult = 1.15,
		colors = { rgb(255, 60, 20), rgb(255, 190, 40) },
	},
	{
		id = "Rainbow",
		name = "Rainbow Trail",
		cost = 5e7,
		rebirths = 2,
		speedMult = 1.15,
		strengthMult = 1.3,
		colors = { rgb(255, 80, 80), rgb(255, 220, 70), rgb(80, 220, 120), rgb(80, 150, 255), rgb(200, 90, 255) },
	},
	{
		id = "Galaxy",
		name = "Galaxy Trail",
		cost = 1e10,
		rebirths = 5,
		speedMult = 1.25,
		strengthMult = 1.6,
		colors = { rgb(70, 40, 160), rgb(230, 90, 255), rgb(120, 230, 255) },
	},
} :: { Types.TrailDef }

GameConfig.Codes = {
	FOSSIL = { cash = 500, strength = 25 },
	DINO = { cash = 1000, strength = 0 },
	METEOR = { cash = 2500, strength = 100 },
	RELEASE = { cash = 1500, strength = 50 },
} :: { [string]: Types.CodeDef } -- matched after trimming and upper-casing

GameConfig.Movement = {
	baseSpeed = 18,
	maxSpeed = 60,
	carryMult = 0.85,
}
function GameConfig.strengthSpeed(strength: number): number -- added to baseSpeed
	return math.min(14, 1.5 * math.log10(math.max(strength, 0) + 1))
end

-- range is measured from the surface of the meteor (Reach), not from its middle
GameConfig.Dig = { range = 7, respawnSeconds = 12, dropLifetime = 45, zoneDropReqFactor = 1 }
GameConfig.Club = { range = 9, cooldown = 1.2, stunSeconds = 1.2, stealProtectSeconds = 1.5 }
GameConfig.Traps = {
	maxPerPlayer = 3,
	placeCooldown = 8,
	lifetime = 120,
	maxDistanceFromLine = 60, -- traps go outside the Safe Line, within this distance
	radius = 4,
	bearSeconds = 2.5, -- rooted, drops carried loot
	tarSeconds = 4, -- slowed
	tarSpeedMult = 0.4,
}
GameConfig.Stash = { capacity = 40 }
GameConfig.Pen = { startSlots = 4, maxSlots = 16, offlineCapSeconds = 8 * 3600, offlineRate = 0.5 }
function GameConfig.penSlotCost(currentSlots: number): number
	return math.floor(1000 * 5 ^ (currentSlots - GameConfig.Pen.startSlots))
end
function GameConfig.dinoIncome(record: Types.DinoRecord): number -- before rebirth multipliers
	local def = GameConfig.DinoById[record.id]
	local mutation = GameConfig.mutation(record.mutation)
	local size = GameConfig.size(record.size)
	return if def then def.cashPerSec * mutation.mult * size.valueMult else 0
end
-- Kept low so that hatching and selling cheap eggs never beats digging or keeping the dino.
function GameConfig.dinoSellValue(record: Types.DinoRecord): number
	return math.floor(GameConfig.dinoIncome(record) * 8)
end

GameConfig.Training = { cooldown = 0.4, range = 14, maxLevel = 40 }
function GameConfig.trainingGain(level: number): number
	return math.floor(2 * 1.55 ^ (level - 1))
end
function GameConfig.trainingCost(level: number): number -- cost to go from level to level + 1
	return math.floor(250 * 1.95 ^ (level - 1))
end

GameConfig.Rebirth = { cashMultPer = 0.5, strengthMultPer = 0.5 }
function GameConfig.rebirthCost(rebirths: number): number
	return math.floor(1e6 * 6 ^ rebirths)
end

GameConfig.Daily = {
	{ cash = 500 },
	{ cash = 1500 },
	{ cash = 4000 },
	{ cash = 1e4 },
	{ cash = 2.5e4 },
	{ cash = 6e4 },
	{ cash = 2e5 },
} :: { { cash: number } }

GameConfig.Boss = {
	intervalSeconds = 3600,
	firstDelaySeconds = 300,
	durationSeconds = 240,
	hpPerPlayer = 400,
	dinoChance = 0.15,
	range = 10, -- from its surface
	radius = 14.5, -- collision cylinder, as the model is authored
	height = 29.9,
}

-- Lookups and rolls ---------------------------------------------------------
function GameConfig.mutation(id: string): Types.MutationDef
	for _, def in GameConfig.Mutations do
		if def.id == id then
			return def
		end
	end
	return GameConfig.Mutations[1]
end

function GameConfig.size(id: string): Types.SizeDef
	for _, def in GameConfig.Sizes do
		if def.id == id then
			return def
		end
	end
	return GameConfig.Sizes[1]
end

function GameConfig.tool(id: string): Types.ToolDef?
	for _, def in GameConfig.Tools do
		if def.id == id then
			return def
		end
	end
	return nil
end

function GameConfig.mount(id: string): Types.MountDef?
	for _, def in GameConfig.Mounts do
		if def.id == id then
			return def
		end
	end
	return nil
end

function GameConfig.trail(id: string): Types.TrailDef?
	for _, def in GameConfig.Trails do
		if def.id == id then
			return def
		end
	end
	return nil
end

-- Returns an index into a list of entries that each carry a weight.
function GameConfig.rollIndex(weights: { number }, random: Random): number
	local total = 0
	for _, weight in weights do
		total += weight
	end
	local roll = random:NextNumber() * total
	for index, weight in weights do
		roll -= weight
		if roll <= 0 then
			return index
		end
	end
	return #weights
end

function GameConfig.makeLoot(
	uid: string,
	kind: Types.LootKind,
	zoneId: number,
	mutation: string,
	size: string
): Types.LootItem
	local zoneDef = GameConfig.Zones[zoneId]
	local mutationDef = GameConfig.mutation(mutation)
	local sizeDef = GameConfig.size(size)
	local kindMult = if kind == "Amber" then GameConfig.AmberXpMult else 1
	return {
		uid = uid,
		kind = kind,
		zone = zoneId,
		mutation = mutation,
		size = size,
		xp = math.floor(zoneDef.baseXp * kindMult * sizeDef.xpMult * math.sqrt(mutationDef.mult)),
		value = math.floor(zoneDef.baseValue * sizeDef.valueMult * mutationDef.mult),
	}
end

return GameConfig
