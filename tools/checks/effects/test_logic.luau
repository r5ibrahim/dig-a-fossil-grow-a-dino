-- Pure-logic tests for the meteor effects. Run from the project root:
--   lune run <this file>
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local function load(path: string, modules: { [string]: any }?, scriptStub: any?): any
	local environment = {
		Color3 = roblox.Color3,
		Vector3 = roblox.Vector3,
		Vector2 = roblox.Vector2,
		CFrame = roblox.CFrame,
		Enum = roblox.Enum,
		require = function(token)
			return assert((modules or {})[token], "unknown module " .. tostring(token))
		end,
		script = scriptStub,
		game = {
			GetService = function()
				return {}
			end,
		},
	}
	return luau.load(fs.readFile(path), { debugName = path, environment = environment, injectGlobals = true })()
end

local Types = {}
local GameConfig = load("src/shared/GameConfig.luau", { Types = Types }, { Parent = { Types = "Types" } })
local RarityLook = load("src/shared/RarityLook.luau", { GameConfig = GameConfig }, { Parent = { GameConfig = "GameConfig" } })
local Plan = load("src/client/controllers/MeteorPlan.luau")

local checks, failures = 0, 0
local function check(ok: boolean, message: string)
	checks += 1
	if not ok then
		failures += 1
		if failures <= 25 then
			print("FAIL " .. message)
		end
	end
end

-- 1. Every mutation x zone pair gives a look and a set of effects, and rank only adds.
local pairsSeen = 0
for zone = 1, #GameConfig.Zones do
	for _, low in { false, true } do
		for level = 1, 3 do
			local previous, previousBeam = -1, 0
			for _, mutation in GameConfig.Mutations do
				local look = RarityLook.meteor(mutation.id, zone)
				check(look.rank == mutation.rank and look.glow ~= nil and look.body ~= nil and look.material ~= nil,
					`look {mutation.id} {zone}`)
				local parts = Plan.features(mutation.rank, zone, level, low)
				local strength = Plan.strength(parts)
				check(strength >= previous, `rank {mutation.id} weaker: zone {zone} level {level} low {low} {strength} < {previous}`)
				previous = strength
				local beam = if parts.beam then parts.beam.height else 0
				check(beam >= previousBeam, `beam shrank {mutation.id} {zone}`)
				previousBeam = beam
				if level == 3 and not low then
					pairsSeen += 1
					check(#parts.emitters >= 1, `no emitter for {mutation.id} zone {zone}`)
				end
				for _, emitter in parts.emitters do
					check(emitter.rate > 0 and emitter.size > 0 and emitter.life > 0, `bad emitter {mutation.id} {zone}`)
				end
			end
		end
	end
end
check(pairsSeen == 9 * 17, "pairs")

-- 2. Later stages are stronger; each rank adds its layer.
for _, mutation in GameConfig.Mutations do
	local first = Plan.strength(Plan.features(mutation.rank, 1, 3, false))
	local last = Plan.strength(Plan.features(mutation.rank, 17, 3, false))
	check(last > first, `stage 17 not stronger for {mutation.id}`)
	local previous = -1
	for zone = 1, 17 do
		local strength = Plan.strength(Plan.features(mutation.rank, zone, 3, false))
		check(strength >= previous - 1e-6, `zone {zone} weaker than {zone - 1} for {mutation.id}`)
		previous = strength
	end
end
do
	local function f(rank)
		return Plan.features(rank, 1, 3, false)
	end
	check(f(1).light == nil and f(2).light ~= nil, "glow from gold")
	check(f(3).orbit == 0 and f(4).orbit > 0, "orbit from magma")
	check(not f(4).ground and f(5).ground, "ground from frozen")
	check(not f(5).ring and f(6).ring, "ring from void")
	check(not f(6).beam and f(7).beam, "beam from astral")
	check(not f(7).halo and f(8).halo, "halo from divine")
	check(f(8).spiral == 0 and f(9).spiral > 0, "spiral on galaxy")
	local g1, g17 = Plan.features(2, 1, 3, false), Plan.features(2, 17, 3, false)
	print(string.format("Gold strength: stage 1 %.1f (emitters %d, orbit %d), stage 17 %.1f (emitters %d, orbit %d)",
		Plan.strength(g1), #g1.emitters, g1.orbit, Plan.strength(g17), #g17.emitters, g17.orbit))
	print("strength by rank (stage 1 / stage 17):")
	for _, mutation in GameConfig.Mutations do
		local a, b = Plan.features(mutation.rank, 1, 3, false), Plan.features(mutation.rank, 17, 3, false)
		print(string.format("  %-8s %6.1f / %6.1f  emitters %d/%d pieces %d/%d", mutation.id, Plan.strength(a),
			Plan.strength(b), #a.emitters, #b.emitters, a.orbit + a.spiral, b.orbit + b.spiral))
	end
end

-- 3. Distance levels
for rank = 1, 9 do
	for _, low in { false, true } do
		local previous = 4
		for distance = 0, 700, 5 do
			local level = Plan.level(rank, distance, low)
			check(level <= previous, `level rises with distance rank {rank}`)
			previous = level
		end
		check(Plan.level(rank, 0, low) == (if rank == 1 and low then 0 else 3), `near level {rank} {low}`)
		check(Plan.level(rank, 1000, low) == 0, "far off")
	end
end

-- 4. Budgets on 272 meteors: random spreads, all-rarest, all near.
local function weights()
	local list = {}
	for index, def in GameConfig.Mutations do
		list[index] = def.weight
	end
	return list
end
math.randomseed(1234)
local function rollRank(): number
	local list, total = weights(), 0
	for _, w in list do
		total += w
	end
	local roll = math.random() * total
	for index, w in list do
		roll -= w
		if roll <= 0 then
			return index
		end
	end
	return 1
end

local worst = {}
local function run(name: string, items, low: boolean)
	local caps = Plan.caps(low)
	local grants = Plan.allocate(items, low)
	local used = { full = 0, mid = 0, far = 0, plain = 0, emitters = 0, lights = 0, beams = 0, pieces = 0 }
	local byKey = {}
	for _, item in items do
		byKey[item.key] = item
	end
	for key, grant in grants do
		local item = byKey[key]
		local parts = Plan.features(item.rank, item.zone, grant.level, low)
		if item.rank == 1 then
			used.plain += 1
		elseif grant.level == 3 then
			used.full += 1
		elseif grant.level == 2 then
			used.mid += 1
		else
			used.far += 1
		end
		used.emitters += #parts.emitters
		used.lights += if grant.light then 1 else 0
		used.beams += if grant.beam then 1 else 0
		used.pieces += grant.pieces
		check(grant.level <= math.max(Plan.level(item.rank, item.distance * (if item.active then 0.85 else 1), low), 0)
			or item.rank == 1, `{name}: level above distance`)
		check(grant.pieces <= parts.orbit + parts.spiral, `{name}: too many pieces`)
	end
	for key, value in used do
		check(value <= caps[key], `{name} low={low}: {key} {value} > {caps[key]}`)
		local slot = `{if low then "low" else "high"} {key}`
		worst[slot] = math.max(worst[slot] or 0, value)
	end
end

for trial = 1, 200 do
	local items = {}
	local spread = ({ 120, 400, 1200, 2200 })[(trial - 1) % 4 + 1]
	for index = 1, 272 do
		items[index] = {
			key = index,
			rank = if trial % 10 == 0 then 9 else rollRank(),
			zone = (index - 1) // 16 + 1,
			distance = math.random() * spread,
			active = math.random() < 0.2,
		}
	end
	run(`trial {trial}`, items, false)
	run(`trial {trial}`, items, true)
end
for rank = 1, 9 do
	local items = {}
	for index = 1, 272 do
		items[index] = { key = index, rank = rank, zone = 17, distance = 10, active = false }
	end
	run(`all rank {rank} near`, items, false)
	run(`all rank {rank} near`, items, true)
end
do
	-- A rare one beats commoner ones at a similar distance, and a lone Galaxy far away still has its beam.
	local items = {}
	for index = 1, 20 do
		items[index] = { key = index, rank = 2, zone = 1, distance = 30 + index, active = false }
	end
	items[21] = { key = 21, rank = 9, zone = 1, distance = 70, active = false }
	items[22] = { key = 22, rank = 9, zone = 1, distance = 450, active = false }
	local grants = Plan.allocate(items, false)
	check(grants[21] and grants[21].level == 3, "rare one gets a full slot")
	check(grants[22] and grants[22].beam and grants[22].level == 1, "far galaxy keeps a beam")
	local low = Plan.allocate(items, true)
	check(low[22] == nil or low[22].level <= 1, "low far")
end
print("worst budget use over all runs:")
for _, side in { "high", "low" } do
	local line = {}
	for _, key in { "full", "mid", "far", "plain", "emitters", "lights", "beams", "pieces" } do
		table.insert(line, `{key} {worst[`{side} {key}`]}/{Plan.caps(side == "low")[key]}`)
	end
	print(`  {side}: {table.concat(line, ", ")}`)
end

-- 5. Cracks
local stages = { { 100, 0 }, { 76, 0 }, { 75, 1 }, { 51, 1 }, { 50, 2 }, { 26, 2 }, { 25, 3 }, { 1, 3 }, { 0, 3 } }
for _, case in stages do
	check(Plan.crackStage(case[1], 100) == case[2], `crackStage {case[1]}`)
end
check(Plan.crackStage(5, 0) == 0 and Plan.crackStage(120, 100) == 0 and Plan.crackStage(0 / 0, 100) == 0, "odd hp")
for _, low in { false, true } do
	for n = 1, 300 do
		local seed = Plan.seed(`node_{n}`)
		check(#Plan.crackLayout(0, seed, low) == 0, "stage 0 empty")
		local previous = Plan.crackLayout(1, seed, low)
		for stage = 2, 3 do
			local now = Plan.crackLayout(stage, seed, low)
			check(#now > #previous, "more cracks")
			for index, crack in previous do
				check(#now[index].points > #crack.points and now[index].width > crack.width, "cracks grow")
				for i, point in crack.points do
					check(point.azimuth == now[index].points[i].azimuth
						and point.elevation == now[index].points[i].elevation, "earlier crack moved")
				end
			end
			previous = now
		end
	end
	local segments = {}
	for stage = 1, 3 do
		local count = 0
		for _, crack in Plan.crackLayout(stage, Plan.seed("node_1"), low) do
			count += #crack.points - 1
		end
		table.insert(segments, count)
	end
	print(`crack segments low={low}: {table.concat(segments, " / ")}`)
end

-- 6. Tool ids travel with tool looks only
for _, id in { "WoodenShovel", "StonePick", "IronPick", "BoneDrill", "LaserExcavator", "CosmicJackhammer", "BoneClub" } do
	check(RarityLook.tool(id).id == id, `tool id {id}`)
end
check(RarityLook.loot("Fossil", "Gold", "Normal").id == nil, "loot has no tool id")

print(`{checks - failures}/{checks} checks passed`)
if failures > 0 then
	require("@lune/process").exit(1)
end
