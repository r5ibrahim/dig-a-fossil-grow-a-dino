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
local out = {}
for zone = 1, ZONES do
	local stage = stageFor(zone)
	local obstacles = Layout.around(Placer.boxes(Placer.stageName(zone)), PROP_CLEARANCE)
	local state = (zone * 104729 + 7919) % 2147483647
	local function random(): number
		state = (state * 48271) % 2147483647
		return state / 2147483647
	end
	local wanted = {}
	for i = 1, COUNT do
		wanted[i] = if i == 1 then 3 elseif i <= 3 then 2 else 1
	end
	local list = Plan.fill(stage, RULES, shapesFor(zone), wanted, random, obstacles)
	for _, m in list do
		(m :: any).yaw = 180 + (random() * 2 - 1) * 40
	end
	table.insert(out, { z = GameConfig.zoneCenterZ(zone), meteors = list })
end
fs.writeFile("build/joint/layout.json", require("@lune/serde").encode("json", out))
print("dumped", #out)
