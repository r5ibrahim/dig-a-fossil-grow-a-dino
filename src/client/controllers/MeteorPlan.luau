--!strict
-- The data and pure rules behind meteor effects: what each rank and stage gets, which meteors get how much
-- of it (budgets), and how cracks grow. No instances here, so it also runs outside Roblox (tests).
-- Tune the looks in ELEMENTS and the budgets in CAPS.

export type Texture = "sparkle" | "star" | "smoke" | "ember" | "square"
-- Where particles start: on the rock, on a wider shell, above it or at its foot.
export type Shape = "surface" | "inward" | "top" | "ground"
export type Tint = "glow" | "accent" | "stage" | "white" | "dark" | "prism" | "nebula"
export type Emitter = {
	texture: Texture,
	shape: Shape,
	tint: Tint,
	rate: number,
	size: number, -- studs
	life: number,
	speed: number,
	rise: number, -- upward acceleration, negative falls
	light: number, -- LightEmission
	clear: number, -- transparency while fully visible
	squash: number,
}
export type Parts = {
	emitters: { Emitter },
	orbit: number, -- pieces circling the meteor
	spiral: number, -- coloured stars in two arms
	ground: boolean, -- light on the ground
	ring: boolean, -- ring bending round the rock
	halo: boolean, -- hoop above and rays of light
	beam: { height: number, width: number }?,
	light: { brightness: number, range: number }?,
}
export type Item = { key: any, rank: number, zone: number, distance: number, active: boolean }
export type Grant = { level: number, light: boolean, beam: boolean, pieces: number }
export type Caps = {
	full: number,
	mid: number,
	far: number,
	plain: number, -- unmutated meteors, which only get a few motes
	emitters: number,
	lights: number,
	beams: number,
	pieces: number,
	fullRange: number,
	midRange: number,
	farRange: number,
	plainRange: number,
}
export type CrackPoint = { azimuth: number, elevation: number }
export type Crack = { points: { CrackPoint }, width: number }

local MeteorPlan = {}

MeteorPlan.MAX_RANK = 9
MeteorPlan.ZONES = 17
local FULL, MID, FAR = 3, 2, 1
local RANK_PULL = 18 -- studs a meteor counts as nearer per rank, so rare ones win the budget
local KEEP = 0.85 -- active effects count as nearer, so ones at the edge do not flicker

local CAPS: { [string]: Caps } = {
	high = {
		full = 5,
		mid = 8,
		far = 16,
		plain = 4,
		emitters = 60,
		lights = 8,
		beams = 8,
		pieces = 140, -- enough for every full slot, so pieces never come and go
		fullRange = 80,
		midRange = 160,
		farRange = 520,
		plainRange = 60,
	},
	low = {
		full = 2,
		mid = 3,
		far = 4,
		plain = 0,
		emitters = 12,
		lights = 2,
		beams = 3,
		pieces = 0,
		fullRange = 55,
		midRange = 100,
		farRange = 360,
		plainRange = 0,
	},
}

local function emitter(
	texture: Texture,
	shape: Shape,
	tint: Tint,
	share: number,
	size: number,
	life: number,
	speed: number,
	rise: number,
	light: number,
	clear: number,
	squash: number?
): Emitter
	return {
		texture = texture,
		shape = shape,
		tint = tint,
		rate = share, -- a share of the rank's particle rate until features() scales it
		size = size,
		life = life,
		speed = speed,
		rise = rise,
		light = light,
		clear = clear,
		squash = squash or 0,
	}
end

-- What gives each rarity its own character. The first entry is the one that survives at a distance.
local ELEMENTS: { { Emitter } } = {
	{ emitter("sparkle", "surface", "stage", 1, 0.5, 1.6, 0.6, 1.5, 0.9, 0.2) }, -- Normal: a few motes
	{ -- Gold: glints and falling coins of light
		emitter("star", "surface", "white", 0.55, 2.2, 0.6, 0, 0, 1, 0),
		emitter("square", "top", "glow", 0.45, 0.55, 1.8, 1.5, -9, 1, 0),
	},
	{ -- Diamond: prism sparkles
		emitter("star", "surface", "prism", 0.7, 2.6, 0.7, 0, 0, 1, 0),
		emitter("sparkle", "surface", "glow", 0.3, 0.8, 1.2, 1.2, 0.5, 1, 0),
	},
	{ -- Magma: embers, heat and dripping lava
		emitter("ember", "surface", "accent", 0.5, 0.8, 1.6, 3, 7, 1, 0),
		emitter("square", "surface", "glow", 0.3, 0.55, 0.9, 0.5, -26, 1, 0, 1.2),
		emitter("smoke", "top", "dark", 0.2, 4, 2.2, 2, 3, 0.2, 0.75),
	},
	{ -- Frozen: mist and snow crystals
		emitter("smoke", "ground", "white", 0.4, 5, 2.6, 1.5, 0.3, 0.3, 0.7),
		emitter("star", "top", "white", 0.6, 0.9, 2.4, 1.5, -3, 0.8, 0),
	},
	{ -- Void: everything is pulled inwards
		emitter("sparkle", "inward", "glow", 0.6, 1.1, 0.9, 8, 0, 1, 0),
		emitter("smoke", "inward", "dark", 0.4, 3.2, 1.1, 6, 0, 0, 0.45),
	},
	{ -- Astral: drifting stars
		emitter("star", "surface", "glow", 0.6, 1.6, 2, 1, 0.6, 1, 0),
		emitter("sparkle", "inward", "accent", 0.4, 0.7, 1.6, 2, 0, 1, 0),
	},
	{ -- Divine: feathers of light
		emitter("sparkle", "top", "white", 0.55, 1.1, 2.8, 2, -1.5, 1, 0.1, 1.6),
		emitter("star", "surface", "glow", 0.45, 1.8, 1.2, 1, 2.5, 1, 0),
	},
	{ -- Galaxy: coloured stars and nebula
		emitter("star", "surface", "nebula", 0.65, 2, 1.8, 2, 0, 1, 0),
		emitter("smoke", "surface", "nebula", 0.35, 5, 2.4, 0.8, 0, 0.6, 0.72),
	},
}
-- Particles per second from the element itself, by rank.
local RATES = { 0.8, 6, 8, 10, 11, 13, 14, 16, 19 }

function MeteorPlan.stageFactor(zone: number): number
	return math.clamp((zone - 1) / (MeteorPlan.ZONES - 1), 0, 1)
end

local function copy(source: Emitter, rate: number, size: number): Emitter
	local result = table.clone(source)
	result.rate = rate
	result.size = source.size * size
	return result
end

-- The soft glow: big faint puffs on the skin of the rock. Kept under 10 studs, the most a particle can be.
local function soft(rank: number, stage: number): Emitter
	local size = math.min(5 + rank * 0.3 + stage * 1.6, 9.5)
	return emitter("smoke", "surface", "glow", 1.5 + rank * 0.2 + stage * 0.6, size, 2, 0.5, 0.4, 1, 0.82)
end

-- Everything a meteor of this rank and stage draws at this level (3 near, 2 middle, 1 far).
-- Each rank keeps what the one below has and adds to it.
function MeteorPlan.features(rank: number, zone: number, level: number, low: boolean): Parts
	rank = math.clamp(math.floor(rank), 1, MeteorPlan.MAX_RANK)
	local stage = MeteorPlan.stageFactor(zone)
	local rate = RATES[rank] * (0.7 + 0.8 * stage)
	local size = 0.85 + 0.4 * stage
	local result: Parts = {
		emitters = {},
		orbit = 0,
		spiral = 0,
		ground = false,
		ring = false,
		halo = false,
		beam = nil,
		light = nil,
	}
	if level < FAR or (rank == 1 and level < FULL) then
		return result
	end
	local list = result.emitters
	local elements = ELEMENTS[rank]
	if rank == 1 then
		table.insert(list, copy(elements[1], rate, size))
		return result
	end
	if rank >= 7 then
		result.beam = {
			height = ({ 170, 230, 320 })[rank - 6],
			width = ({ 2, 3.5, 6 })[rank - 6] * (0.8 + 0.4 * stage),
		}
	end
	if level == FAR then
		if rank >= 4 then
			table.insert(list, copy(elements[1], 1, size * 1.8))
		end
		return result
	end

	result.light = { brightness = (0.3 + rank * 0.09) * (0.8 + 0.5 * stage), range = 12 + rank * 2 + stage * 10 }
	result.ground = rank >= 5
	if level == MID or low then
		table.insert(list, copy(elements[1], rate * 0.6, size))
	else
		for _, element in elements do
			table.insert(list, copy(element, rate * element.rate, size))
		end
	end
	if level == MID then
		return result
	end

	result.ring = rank >= 6
	table.insert(list, soft(rank, stage))
	if rank >= 3 then
		local spark = emitter("ember", "surface", "glow", (1 + rank * 0.6) * (0.7 + stage), 0.6, 0.9, 7, -3, 1, 0)
		table.insert(list, copy(spark, spark.rate, size))
	end
	if low then
		return result
	end
	if zone >= 7 then
		local tint = emitter("sparkle", "surface", "stage", 2 + 5 * stage, 0.9, 1.4, 2, 1.5, 1, 0)
		table.insert(list, copy(tint, tint.rate, size))
	end
	local bonus = math.floor(stage * 3 + 0.01)
	result.orbit = (if rank >= 4 then rank - 2 else 0) + bonus
	result.halo = rank >= 8
	result.spiral = if rank >= 9 then 12 + bonus * 2 else 0
	return result
end

-- A rough measure of how much is drawn, used by tests to check that rarity only ever adds.
function MeteorPlan.strength(parts: Parts): number
	local total = parts.orbit * 2 + parts.spiral
	for _, item in parts.emitters do
		total += item.rate
	end
	total += (if parts.ground then 5 else 0) + (if parts.ring then 5 else 0) + (if parts.halo then 8 else 0)
	total += if parts.beam then parts.beam.height / 10 + parts.beam.width else 0
	total += if parts.light then parts.light.brightness * 3 else 0
	return total
end

function MeteorPlan.caps(low: boolean): Caps
	return if low then CAPS.low else CAPS.high
end

-- The most detail a meteor may have at this distance.
function MeteorPlan.level(rank: number, distance: number, low: boolean): number
	local caps = MeteorPlan.caps(low)
	if rank <= 1 then
		return if caps.plain > 0 and distance <= caps.plainRange then FULL else 0
	elseif distance <= caps.fullRange then
		return FULL
	elseif distance <= caps.midRange then
		return MID
	elseif distance <= caps.farRange and rank >= 4 then
		return FAR
	end
	return 0
end

-- Hands out the budgets, nearest and rarest first. Meteors that get nothing are left out of the result.
function MeteorPlan.allocate(items: { Item }, low: boolean): { [any]: Grant }
	local caps = MeteorPlan.caps(low)
	local scored: { { item: Item, score: number } } = {}
	for _, item in items do
		local score = item.distance * (if item.active then KEEP else 1) - (item.rank - 1) * RANK_PULL
		table.insert(scored, { item = item, score = score })
	end
	table.sort(scored, function(a, b)
		return a.score < b.score
	end)

	local result: { [any]: Grant } = {}
	local room = { [FULL] = caps.full, [MID] = caps.mid, [FAR] = caps.far }
	local plain, emitters, lights, beams, pieces = caps.plain, caps.emitters, caps.lights, caps.beams, caps.pieces
	for _, entry in scored do
		local item = entry.item
		-- What is already lit keeps its level a little further out.
		local level = MeteorPlan.level(item.rank, item.distance * (if item.active then KEEP else 1), low)
		if item.rank <= 1 then
			if level > 0 and plain > 0 and emitters > 0 then
				plain -= 1
				emitters -= 1
				result[item.key] = { level = FULL, light = false, beam = false, pieces = 0 }
			end
			continue
		end
		while level > 0 do
			local parts = MeteorPlan.features(item.rank, item.zone, level, low)
			if room[level] > 0 and #parts.emitters <= emitters then
				break
			end
			level -= 1
		end
		if level == 0 then
			continue
		end
		local parts = MeteorPlan.features(item.rank, item.zone, level, low)
		local light = parts.light ~= nil and lights > 0
		local beam = parts.beam ~= nil and beams > 0
		if level == FAR and #parts.emitters == 0 and not beam then
			continue
		end
		local granted = math.min(parts.orbit + parts.spiral, pieces)
		room[level] -= 1
		emitters -= #parts.emitters
		pieces -= granted
		lights -= if light then 1 else 0
		beams -= if beam then 1 else 0
		result[item.key] = { level = level, light = light, beam = beam, pieces = granted }
	end
	return result
end

-- Damage -------------------------------------------------------------------

-- 0 whole, then 1, 2 and 3 at three quarters, half and a quarter of the health.
function MeteorPlan.crackStage(hp: number, maxHp: number): number
	if maxHp <= 0 or hp ~= hp or hp >= maxHp then
		return 0
	end
	local share = hp / maxHp
	return if share <= 0.25 then 3 elseif share <= 0.5 then 2 elseif share <= 0.75 then 1 else 0
end

-- A stable number from a node id, so a meteor keeps the same cracks while they grow.
function MeteorPlan.seed(text: string): number
	local value = 7
	for index = 1, #text do
		value = (value * 31 + string.byte(text, index)) % 2147483647
	end
	return value
end

local CRACKS = { high = { 3, 5, 7 }, low = { 2, 3, 4 } }
local POINTS = { 4, 6, 8 }
local STEP = 0.22 -- radians across the rock per segment

-- Zig-zag paths over the rock. Higher stages keep the earlier cracks, make them longer and add more.
-- Azimuth 0 is the side the cracks should face first.
function MeteorPlan.crackLayout(stage: number, seed: number, low: boolean): { Crack }
	local cracks: { Crack } = {}
	stage = math.clamp(math.floor(stage), 0, 3)
	if stage == 0 then
		return cracks
	end
	local count = (if low then CRACKS.low else CRACKS.high)[stage]
	for index = 1, count do
		local state = (seed + index * 7919) % 2147483647
		local function random(): number -- 0..1
			state = (state * 48271 + 1) % 2147483647
			return state / 2147483647
		end
		local azimuth = if index == 1 then 0 else (index - 1) * 2.4 + (random() - 0.5) * 0.5
		local elevation = -0.15 + random() * 0.8
		local heading = random() * math.pi * 2
		local points = { { azimuth = azimuth, elevation = elevation } }
		for step = 2, POINTS[stage] do
			local bend = (if step % 2 == 0 then 0.75 else -0.75) + (random() - 0.5) * 0.6
			azimuth += math.cos(heading + bend) * STEP
			elevation = math.clamp(elevation + math.sin(heading + bend) * STEP, -0.55, 1.25)
			points[step] = { azimuth = azimuth, elevation = elevation }
		end
		table.insert(cracks, { points = points, width = 0.3 + stage * 0.16 })
	end
	return cracks
end

return MeteorPlan
