local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local process = require("@lune/process")

local ROOT = ""
local modules: { [string]: any } = {}

-- Loads the game's own modules, with just enough of Roblox around them. script.Parent.X and
-- ReplicatedStorage.Shared.X both come out as the name "X", which require looks up.
local names = setmetatable({}, { __index = function(_, key) return key end })
local function load(path: string, name: string)
	local shared = setmetatable({ assets = names }, { __index = function(_, key) return key end })
	local env = {
		script = { Parent = names },
		game = { GetService = function() return { Shared = shared } end },
		require = function(target) return assert(modules[target], "no stub for " .. tostring(target)) end,
		Vector3 = roblox.Vector3,
		CFrame = roblox.CFrame,
		Color3 = roblox.Color3,
		Enum = roblox.Enum,
	}
	local result = luau.load(fs.readFile(ROOT .. path), { debugName = name, environment = env, injectGlobals = true })()
	modules[name] = result
	return result
end

modules.Types = {}
modules.AssetLibrary = {}
local GameConfig = load("src/shared/GameConfig.luau", "GameConfig")
local Layout = load("src/server/world/MeteorLayout.luau", "MeteorLayout")
local Plan = load("src/server/world/MeteorSpots.luau", "MeteorSpots")
local Ground = load("src/server/world/OpenGround.luau", "OpenGround")
local MapData = load("src/server/world/MapData.luau", "MapData")
local Placer = load("src/server/world/MapPlacer.luau", "MapPlacer")
local Shapes = load("src/shared/MeteorShapes.luau", "MeteorShapes")

local mode = process.args[1] or "real"
local SEEDS = tonumber(process.args[2]) or 200
local ZONES = 17
local SIZES, WEIGHTS = {}, {}
for _, def in GameConfig.Sizes do
	table.insert(SIZES, def.meteorScale)
	table.insert(WEIGHTS, def.weight)
end
local RULES = { sizes = SIZES, maxRadius = GameConfig.Meteors.maxRadius }
local COUNT, GAP, TRAIL = GameConfig.Meteors.perStage, GameConfig.Meteors.gap, GameConfig.Meteors.trailWidth
local WIDTH, DEPTH, ZGAP = GameConfig.World.stageWidth, GameConfig.World.zoneDepth, GameConfig.World.zoneGap
local BOSS_R, BOSS_H = GameConfig.Boss.radius, GameConfig.Boss.height
local PLAYER = 2
local PROP_CLEARANCE = 4.5 -- as MeteorWorld

local function stageFor(zone: number)
	local area = MapData.Areas[Placer.stageName(zone)]
	return Placer.stage(zone), area ~= nil and #area.trail >= 2
end

local function shapesFor(zone: number)
	if mode == "worst" then
		return { { variant = "A", radius = 11, height = 22 } }
	end
	return Shapes.get(zone)
end

local function boxDistance(box, x: number, z: number): number
	local dx, dz = x - box.x, z - box.z
	-- into the box's own frame (CFrame.Angles about Y)
	local c, s = math.cos(box.rot), math.sin(box.rot)
	local lx, lz = dx * c - dz * s, dx * s + dz * c
	local ex, ez = math.max(math.abs(lx) - box.hx, 0), math.max(math.abs(lz) - box.hz, 0)
	return math.sqrt(ex * ex + ez * ez)
end

local function rollSize(rng): number
	local value = rng:NextNumber() * 100
	for i, w in WEIGHTS do
		value -= w
		if value <= 0 then
			return i
		end
	end
	return 1
end

-- Checks every rule; returns a list of failures.
local function check(stage, meteors, zone): { string }
	local bad = {}
	for i, a in meteors do
		if Layout.trailDistance(stage, a.x, a.z) - a.r < TRAIL / 2 - 1e-6 then
			table.insert(bad, "trail blocked")
		end
		if math.abs(a.x) + a.r > 52 + 1e-6 or a.z - a.r < -DEPTH / 2 - 1e-6 or a.z + a.r > DEPTH / 2 + ZGAP - GAP + 1e-6 then
			table.insert(bad, "out of bounds")
		end
		if zone == ZONES and a.z - a.r < -DEPTH / 2 then
			table.insert(bad, "through the end wall")
		end
		for _, pole in stage.poles do
			if math.sqrt((a.x - pole.x) ^ 2 + (a.z - pole.z) ^ 2) - a.r - pole.r < GAP - 1e-6 then
				table.insert(bad, "pole")
			end
		end
		for j = i + 1, #meteors do
			local b = meteors[j]
			if math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) - a.r - b.r < GAP - 1e-6 then
				table.insert(bad, "overlap")
			end
		end
	end
	return bad
end

-- Flood fill on a 1 stud grid from the entrance for a player of radius 2.
local function reach(stage, meteors, boxes): { string }
	local minX, maxX = -WIDTH / 2 + PLAYER, WIDTH / 2 - PLAYER
	local minZ, maxZ = (if stage.rules.closedEnd then -DEPTH / 2 + PLAYER else -DEPTH / 2 - 8), DEPTH / 2 + ZGAP
	local circles = {}
	for _, m in meteors do
		table.insert(circles, { x = m.x, z = m.z, r = m.r })
	end
	for _, pole in stage.poles do
		table.insert(circles, { x = pole.x, z = pole.z, r = pole.r })
	end
	local cols, rows = math.floor(maxX - minX) + 1, math.floor(maxZ - minZ) + 1
	local free = table.create(cols * rows, true)
	for _, c in circles do
		local r = c.r + PLAYER
		for i = math.max(0, math.floor(c.x - r - minX)), math.min(cols - 1, math.ceil(c.x + r - minX)) do
			for j = math.max(0, math.floor(c.z - r - minZ)), math.min(rows - 1, math.ceil(c.z + r - minZ)) do
				local x, z = minX + i, minZ + j
				if (x - c.x) ^ 2 + (z - c.z) ^ 2 < r * r then
					free[j * cols + i + 1] = false
				end
			end
		end
	end
	for _, box in boxes do
		local r = math.sqrt(box.hx ^ 2 + box.hz ^ 2) + PLAYER
		for i = math.max(0, math.floor(box.x - r - minX)), math.min(cols - 1, math.ceil(box.x + r - minX)) do
			for j = math.max(0, math.floor(box.z - r - minZ)), math.min(rows - 1, math.ceil(box.z + r - minZ)) do
				if boxDistance(box, minX + i, minZ + j) < PLAYER then
					free[j * cols + i + 1] = false
				end
			end
		end
	end
	local seen = table.create(cols * rows, false)
	local start = (rows - 1) * cols + math.floor(Layout.trailX(stage, maxZ) - minX + 0.5) + 1
	local queue, head = { start }, 1
	seen[start] = true
	while head <= #queue do
		local cell = queue[head]
		head += 1
		local i, j = (cell - 1) % cols, (cell - 1) // cols
		for _, step in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 }, { 1, 1 }, { 1, -1 }, { -1, 1 }, { -1, -1 } } do
			local ni, nj = i + step[1], j + step[2]
			if ni >= 0 and ni < cols and nj >= 0 and nj < rows then
				local n = nj * cols + ni + 1
				if free[n] and not seen[n] then
					seen[n] = true
					table.insert(queue, n)
				end
			end
		end
	end
	local bad = {}
	for _, m in meteors do
		local found = false
		local limit = m.r + PLAYER + 1.5
		for i = math.max(0, math.floor(m.x - limit - minX)), math.min(cols - 1, math.ceil(m.x + limit - minX)) do
			for j = math.max(0, math.floor(m.z - limit - minZ)), math.min(rows - 1, math.ceil(m.z + limit - minZ)) do
				if seen[j * cols + i + 1] and (minX + i - m.x) ^ 2 + (minZ + j - m.z) ^ 2 <= limit * limit then
					found = true
				end
			end
		end
		if not found then
			table.insert(bad, "meteor not reachable")
		end
	end
	-- no free pocket a player could be stuck in (cells inside a side prop's own nooks do not count)
	for index = 1, cols * rows do
		local i = (index - 1) % cols
		if free[index] and not seen[index] and math.abs(minX + i) < 52 then
			table.insert(bad, "enclosed pocket")
			local i, j = (index - 1) % cols, (index - 1) // cols
			local near = {}
			for _, m in meteors do
				if math.sqrt((m.x - minX - i) ^ 2 + (m.z - minZ - j) ^ 2) - m.r < 6 then
					table.insert(near, string.format("meteor(%.1f,%.1f r%.1f)", m.x, m.z, m.r))
				end
			end
			for _, b in boxes do
				if boxDistance(b, minX + i, minZ + j) < 6 then
					table.insert(near, string.format("box(%.1f,%.1f %.1fx%.1f)", b.x, b.z, b.hx * 2, b.hz * 2))
				end
			end
			local count = 0
			for k = 1, cols * rows do
				if free[k] and not seen[k] then
					count += 1
				end
			end
			print(`  pocket of {count} cells at x {minX + i}, z {minZ + j}; near {table.concat(near, " ")}`)
			break
		end
	end
	return bad
end

local RESPAWN_RUNS = math.min(SEEDS, 10)
local RESPAWN_STEPS = 100
local respawns, short, lowestLive = 0, 0, math.huge
local removedByBoss, bossSide = 0, math.huge
local drops, worstDrop = 0, 0
local lowest, lowestAt = math.huge, ""
local failures = {}
local asked, kept = { 0, 0, 0 }, { 0, 0, 0 }
local variants = 0
local started = os.clock()
local slowest = 0
local reachChecks = 0
local FIRST, LAST = tonumber(process.args[3]) or 1, tonumber(process.args[4]) or ZONES
for zone = FIRST, LAST do
	local stage, hasTrail = stageFor(zone)
	local shapes = shapesFor(zone)
	local boxes = Placer.boxes(Placer.stageName(zone))
	local obstacles = Layout.around(boxes, PROP_CLEARANCE)
	local zoneLow = COUNT
	local trailFree, narrowest = math.huge, math.huge
	-- Narrowest free width: along the trail, and between any two solid things a meteor is one of.
	local function measure(meteors)
		for i, a in meteors do
			trailFree = math.min(trailFree, 2 * (Layout.trailDistance(stage, a.x, a.z) - a.r))
			narrowest = math.min(narrowest, WIDTH / 2 - math.abs(a.x) - a.r)
			for _, pole in stage.poles do
				narrowest = math.min(narrowest, math.sqrt((a.x - pole.x) ^ 2 + (a.z - pole.z) ^ 2) - a.r - pole.r)
			end
			for _, box in boxes do
				narrowest = math.min(narrowest, boxDistance(box, a.x, a.z) - a.r)
			end
			for j = i + 1, #meteors do
				local b = meteors[j]
				narrowest = math.min(narrowest, math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) - a.r - b.r)
			end
		end
		for _, box in boxes do
			if math.abs(box.x) < 40 and math.abs(box.z - 48) > 3 and box.z > -60 then
				trailFree = math.min(trailFree, 2 * boxDistance(box, Layout.trailX(stage, box.z), box.z))
			end
		end
	end
	for seed = 1, SEEDS do
		local state = (seed * 7919 + zone * 104729) % 2147483647
		local function random(): number
			state = (state * 48271) % 2147483647
			return state / 2147483647
		end
		local wrapper = { NextNumber = function()
			return random()
		end }
		local wanted = {}
		for i = 1, COUNT do
			wanted[i] = rollSize(wrapper)
			asked[wanted[i]] += 1
		end
		local t = os.clock()
		local meteors = Plan.fill(stage, RULES, shapes, wanted, random, obstacles)
		slowest = math.max(slowest, os.clock() - t)
		for _, m in meteors do
			kept[m.size] += 1
		end
		if #meteors < lowest then
			lowest, lowestAt = #meteors, `zone {zone} seed {seed}`
		end
		zoneLow = math.min(zoneLow, #meteors)
		measure(meteors)
		-- Loot dropped beside each meteor, from four sides, as CarryService would put it.
		local circles = {}
		for _, m in meteors do
			table.insert(circles, { x = m.x, z = m.z, r = m.r })
		end
		for _, pole in stage.poles do
			table.insert(circles, { x = pole.x, z = pole.z, r = pole.r })
		end
		local farZ = -DEPTH / 2 - (if zone == ZONES then -4 else 64)
		for index, m in meteors do
			if seed % 10 == 0 or index == 1 then
				for _, side in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
					local tx, tz = m.x + side[1] * (m.r + 2.5), m.z + side[2] * (m.r + 2.5)
					local x, z = Ground.freeSpot(tx, tz, circles, 1.5, -(WIDTH / 2 - 8), WIDTH / 2 - 8, farZ, DEPTH / 2 + ZGAP)
					drops += 1
					worstDrop = math.max(worstDrop, math.sqrt((x - tx) ^ 2 + (z - tz) ^ 2))
					for _, c in circles do
						if math.sqrt((x - c.x) ^ 2 + (z - c.z) ^ 2) < c.r + 1.5 - 1e-6 then
							failures["loot inside something"] = (failures["loot inside something"] or 0) + 1
						end
					end
				end
			end
		end
		for _, f in check(stage, meteors, zone) do
			failures[f] = (failures[f] or 0) + 1
		end
		reachChecks += 1
		for _, f in reach(stage, meteors, boxes) do
			failures[f] = (failures[f] or 0) + 1
			if seed <= 200 then
				failures[`{f} (zone {zone})`] = (failures[`{f} (zone {zone})`] or 0) + 1
			end
		end
	end
	-- Respawn play: break a few meteors, then bring them back one at a time.
	local state = zone * 977 + 13
	local function random(): number
		state = (state * 48271) % 2147483647
		return state / 2147483647
	end
	local wrapper = { NextNumber = function()
		return random()
	end }
	for seed = 1, RESPAWN_RUNS do
		local wanted = {}
		for i = 1, COUNT do
			wanted[i] = rollSize(wrapper)
		end
		local meteors = Plan.fill(stage, RULES, shapes, wanted, random, obstacles)
		for _ = 1, RESPAWN_STEPS do
			local broken = 1 + math.floor(random() * 4)
			for _ = 1, math.min(broken, #meteors) do
				table.remove(meteors, 1 + math.floor(random() * #meteors))
			end
			while #meteors < COUNT do
				local circles = {}
				for _, m in meteors do
					table.insert(circles, { x = m.x, z = m.z, r = m.r })
				end
				local meteor = Plan.spot(stage, circles, obstacles, RULES, shapes, rollSize(wrapper), random)
				if not meteor then
					break
				end
				table.insert(meteors, meteor)
				respawns += 1
			end
			lowestLive = math.min(lowestLive, #meteors)
			if #meteors < COUNT then
				short += 1
			end
		end
		measure(meteors)
		for _, f in check(stage, meteors, zone) do
			failures[f] = (failures[f] or 0) + 1
		end
		for _, f in reach(stage, meteors, boxes) do
			failures[f] = (failures[f] or 0) + 1
		end
		-- The boss: clear what it lands on, then everything must still be reachable.
		local circles = {}
		for _, m in meteors do
			table.insert(circles, { x = m.x, z = m.z, r = m.r })
		end
		if zone == 1 then
			local spot = Ground.clearing(stage, BOSS_R, circles, {}, random)
			local kept = { { x = spot.x, z = spot.z, r = BOSS_R, h = BOSS_H } }
			for _, m in meteors do
				if math.sqrt((m.x - spot.x) ^ 2 + (m.z - spot.z) ^ 2) - m.r - BOSS_R >= GAP then
					table.insert(kept, m)
				end
			end
			removedByBoss = math.max(removedByBoss, #meteors + 1 - #kept)
			bossSide = math.min(bossSide, math.max(WIDTH / 2 - (spot.x + BOSS_R), spot.x - BOSS_R + WIDTH / 2))
			for _, f in check(stage, kept, zone) do
				failures["boss " .. f] = (failures["boss " .. f] or 0) + 1
			end
			for _, f in reach(stage, kept, boxes) do
				failures["boss " .. f] = (failures["boss " .. f] or 0) + 1
			end
		end
	end
	print(string.format("zone %d: trail %s, %d shapes, %d solids, lowest count %d, trail width free >= %.1f, narrowest gap >= %.2f", zone, if hasTrail then "MapData" else "default", #shapes, #boxes, zoneLow, trailFree, narrowest))
end
print(`mode {mode}: {(LAST - FIRST + 1) * SEEDS} layouts, lowest count {lowest} ({lowestAt}); {reachChecks} flood fills`)
print(`sizes asked {asked[1]}/{asked[2]}/{asked[3]}, placed {kept[1]}/{kept[2]}/{kept[3]}`)
print(`respawn play: {respawns} respawns, lowest live count after refill {lowestLive}, steps left short {short}/{RESPAWN_RUNS * RESPAWN_STEPS * (LAST - FIRST + 1)}`)
print(string.format("loot drop spots: %d checked, furthest moved from the meteor's side %.1f studs", drops, worstDrop))
print(`boss: at most {removedByBoss} meteors cleared, at least {bossSide} studs free on one side`)
print("failures:", next(failures) and failures or "none")
print(string.format("time %.1fs, slowest fill %.0f ms", os.clock() - started, slowest * 1000))
