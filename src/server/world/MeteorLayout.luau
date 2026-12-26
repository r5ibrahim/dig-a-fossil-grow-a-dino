--!strict
-- Where meteors (and the boss, and dropped loot) can go in a stage. Plain numbers only, no Roblox
-- services, so lune can test it.
-- Stage space: x across the lane, z along it with +z towards the hub, origin at the stage centre.
-- A circle is the upright collision cylinder seen from above.

export type Point = { x: number, z: number }
export type Circle = { x: number, z: number, r: number }
-- Something to stay away from: at least `clearance` studs between its edge and a meteor's edge.
export type Obstacle = { x: number, z: number, r: number, clearance: number }
export type Body = { r: number, h: number }
export type Rules = {
	width: number, -- lane, between the wall feet
	depth: number,
	zoneGap: number, -- floor before the entrance that belongs to this stage
	gap: number, -- least distance between two meteors
	trailWidth: number,
	trail: { Point }?, -- nil or too short means a straight line down the middle
	closedEnd: boolean?, -- a wall across the far end
}
export type Stage = {
	rules: Rules,
	trail: { Point },
	minX: number,
	maxX: number,
	minZ: number,
	maxZ: number,
	poles: { Obstacle },
	grid: { number }?, -- flat list of x, z, trail distance; built on first use
}

local WALL_MARGIN = 4.5 -- also keeps meteors off the wire poles beside the walls
local BANNER_Z = 48
local BANNER_HALF = 31 -- half the cloth, plus a little
local BANNER_POLE_X = 34
local BANNER_POLE_RADIUS = 2.2
local BANNER_CLEAR_HEIGHT = 17 -- the cloth hangs down to about 17.6
local GRID_STEP = 1.5
local CANDIDATE_JITTER = 7
local RELAX_STEPS = 260
local PACK_ATTEMPTS = 24
local SAMPLES = 80
local EPSILON = 0.05

local MeteorLayout = {}

function MeteorLayout.stage(rules: Rules): Stage
	local halfDepth, halfWidth = rules.depth / 2, rules.width / 2
	local entrance = halfDepth + rules.zoneGap
	local trail = rules.trail
	if not trail or #trail < 2 then
		trail = { { x = 0, z = entrance }, { x = 0, z = -halfDepth } }
	end
	local poles: { Obstacle } = {}
	for _, side in { -1, 1 } do
		table.insert(
			poles,
			{ x = side * BANNER_POLE_X, z = BANNER_Z, r = BANNER_POLE_RADIUS, clearance = rules.gap }
		)
	end
	return {
		rules = rules,
		trail = trail :: { Point },
		minX = -halfWidth + WALL_MARGIN,
		maxX = halfWidth - WALL_MARGIN,
		-- The next stage starts right behind; its meteors stop `zoneGap` short of its own entrance.
		minZ = -halfDepth + (if rules.closedEnd then WALL_MARGIN else 0),
		maxZ = entrance - rules.gap,
		poles = poles,
		grid = nil,
	}
end

-- Distance to the middle of the trail, and the closest point on it.
function MeteorLayout.trailDistance(stage: Stage, x: number, z: number): (number, number, number)
	local best, bestX, bestZ = math.huge, 0, 0
	local trail = stage.trail
	for index = 1, #trail - 1 do
		local a, b = trail[index], trail[index + 1]
		local dx, dz = b.x - a.x, b.z - a.z
		local length = dx * dx + dz * dz
		local t = if length > 0 then math.clamp(((x - a.x) * dx + (z - a.z) * dz) / length, 0, 1) else 0
		local px, pz = a.x + dx * t, a.z + dz * t
		local distance = (x - px) * (x - px) + (z - pz) * (z - pz)
		if distance < best then
			best, bestX, bestZ = distance, px, pz
		end
	end
	return math.sqrt(best), bestX, bestZ
end

-- The trail's x where it passes `z`, for putting things on it.
function MeteorLayout.trailX(stage: Stage, z: number): number
	local trail = stage.trail
	for index = 1, #trail - 1 do
		local a, b = trail[index], trail[index + 1]
		if (z - a.z) * (z - b.z) <= 0 and a.z ~= b.z then
			return a.x + (b.x - a.x) * (z - a.z) / (b.z - a.z)
		end
	end
	return 0
end

local function bannerDistance(x: number, z: number): (number, number, number)
	local px = math.clamp(x, -BANNER_HALF, BANNER_HALF)
	local pz = math.clamp(z, BANNER_Z - 0.5, BANNER_Z + 1.5)
	return math.sqrt((x - px) * (x - px) + (z - pz) * (z - pz)), px, pz
end

-- How much room is left around a meteor at (x, z): negative means it does not fit there.
-- Returns the smallest and second smallest spare distance.
local function spare(
	stage: Stage,
	others: { Circle },
	obstacles: { Obstacle },
	x: number,
	z: number,
	body: Body,
	trail: number
): (number, number)
	local r = body.r
	local first = trail - r - stage.rules.trailWidth / 2
	first = math.min(first, x - r - stage.minX, stage.maxX - x - r, z - r - stage.minZ, stage.maxZ - z - r)
	local second = math.huge
	if first < 0 then
		return first, second
	end
	local function add(value: number)
		if value < first then
			first, second = value, first
		elseif value < second then
			second = value
		end
	end
	local gap = stage.rules.gap
	for _, other in others do
		local dx, dz = x - other.x, z - other.z
		add(math.sqrt(dx * dx + dz * dz) - r - other.r - gap)
		if first < 0 then
			return first, second
		end
	end
	for _, list in { stage.poles, obstacles } do
		for _, obstacle in list do
			local dx, dz = x - obstacle.x, z - obstacle.z
			add(math.sqrt(dx * dx + dz * dz) - r - obstacle.r - obstacle.clearance)
		end
	end
	if body.h >= BANNER_CLEAR_HEIGHT then
		add((bannerDistance(x, z)) - r)
	end
	return first, second
end

function MeteorLayout.fits(
	stage: Stage,
	others: { Circle },
	obstacles: { Obstacle },
	x: number,
	z: number,
	body: Body
): boolean
	local trail = (MeteorLayout.trailDistance(stage, x, z))
	return (spare(stage, others, obstacles, x, z, body, trail)) >= 0
end

local function gridOf(stage: Stage): { number }
	local grid = stage.grid
	if grid then
		return grid
	end
	local cells: { number } = {}
	for x = stage.minX, stage.maxX, GRID_STEP do
		for z = stage.minZ, stage.maxZ, GRID_STEP do
			table.insert(cells, x)
			table.insert(cells, z)
			table.insert(cells, (MeteorLayout.trailDistance(stage, x, z)))
		end
	end
	stage.grid = cells
	return cells
end

-- A free spot for one more meteor, snug against what is there so the bigger holes survive. nil if none.
function MeteorLayout.find(
	stage: Stage,
	others: { Circle },
	obstacles: { Obstacle },
	body: Body,
	rng: () -> number
): Point?
	local grid = gridOf(stage)
	local bestX, bestZ, bestScore = 0, 0, math.huge
	for index = 1, #grid, 3 do
		local x, z = grid[index], grid[index + 1]
		local first, second = spare(stage, others, obstacles, x, z, body, grid[index + 2])
		if first >= 0 then
			local score = math.min(first, 8) + math.min(second, 8) + rng() * CANDIDATE_JITTER
			if score < bestScore then
				bestX, bestZ, bestScore = x, z, score
			end
		end
	end
	return if bestScore < math.huge then { x = bestX, z = bestZ } else nil
end

-- Pushes overlapping circles apart until everything fits, or gives up.
local function relax(stage: Stage, circles: { Circle }, bodies: { Body }, rng: () -> number): boolean
	local gap = stage.rules.gap + EPSILON
	local half = stage.rules.trailWidth / 2 + EPSILON
	local count = #circles

	local worst = 0
	-- Moves circle `a` to at least `need` from a fixed point.
	local function away(a: Circle, px: number, pz: number, need: number)
		local dx, dz = a.x - px, a.z - pz
		local distance = math.sqrt(dx * dx + dz * dz)
		if distance >= need then
			return
		end
		if distance < 1e-3 then
			dx, dz, distance = if rng() < 0.5 then -1 else 1, 0, 1
		end
		worst = math.max(worst, need - distance)
		a.x = px + dx / distance * need
		a.z = pz + dz / distance * need
	end

	for _ = 1, RELAX_STEPS do
		worst = 0
		for i = 1, count do
			local a = circles[i]
			for j = i + 1, count do
				local b = circles[j]
				local dx, dz = a.x - b.x, a.z - b.z
				local need = a.r + b.r + gap
				local squared = dx * dx + dz * dz
				if squared < need * need then
					local distance = math.sqrt(squared)
					if distance < 1e-3 then
						dx, dz, distance = rng() - 0.5, rng() - 0.5, 0.7
					end
					local push = (need - distance) / 2 / distance
					worst = math.max(worst, need - distance)
					a.x += dx * push
					a.z += dz * push
					b.x -= dx * push
					b.z -= dz * push
				end
			end
		end
		for i = 1, count do
			local a = circles[i]
			for _, pole in stage.poles do
				away(a, pole.x, pole.z, a.r + pole.r + pole.clearance + EPSILON)
			end
			if bodies[i].h >= BANNER_CLEAR_HEIGHT then
				local _, px, pz = bannerDistance(a.x, a.z)
				away(a, px, pz, a.r + EPSILON)
			end
			local _, tx, tz = MeteorLayout.trailDistance(stage, a.x, a.z)
			away(a, tx, tz, a.r + half)
			local x = math.clamp(a.x, stage.minX + a.r + EPSILON, stage.maxX - a.r - EPSILON)
			local z = math.clamp(a.z, stage.minZ + a.r + EPSILON, stage.maxZ - a.r - EPSILON)
			worst = math.max(worst, math.abs(x - a.x), math.abs(z - a.z))
			a.x, a.z = x, z
		end
		if worst < EPSILON / 2 then
			break
		end
	end
	for i, a in circles do
		local others = table.clone(circles)
		table.remove(others, i)
		if not MeteorLayout.fits(stage, others, {}, a.x, a.z, bodies[i]) then
			return false
		end
	end
	return true
end

-- Positions for a whole stage at once, in the order of `bodies`. nil if they could not all be placed.
function MeteorLayout.pack(stage: Stage, bodies: { Body }, rng: () -> number): { Point }?
	local order = {}
	for index in bodies do
		table.insert(order, index)
	end
	table.sort(order, function(a, b)
		if bodies[a].r == bodies[b].r then
			return a < b
		end
		return bodies[a].r > bodies[b].r
	end)
	for _ = 1, PACK_ATTEMPTS do
		local circles: { Circle } = {}
		local sorted: { Body } = {}
		for _, index in order do
			local body = bodies[index]
			local bestX, bestZ, bestRoom = 0, 0, -math.huge
			for _ = 1, SAMPLES do
				local x = stage.minX + body.r + rng() * math.max(stage.maxX - stage.minX - 2 * body.r, 0)
				local z = stage.minZ + body.r + rng() * math.max(stage.maxZ - stage.minZ - 2 * body.r, 0)
				local room = (MeteorLayout.trailDistance(stage, x, z)) - body.r - stage.rules.trailWidth / 2
				for _, other in circles do
					local dx, dz = x - other.x, z - other.z
					room = math.min(room, math.sqrt(dx * dx + dz * dz) - body.r - other.r - stage.rules.gap)
				end
				if room > bestRoom then
					bestX, bestZ, bestRoom = x, z, room
				end
			end
			table.insert(circles, { x = bestX, z = bestZ, r = body.r })
			table.insert(sorted, body)
		end
		if relax(stage, circles, sorted, rng) then
			local points: { Point } = table.create(#bodies)
			for slot, index in order do
				points[index] = { x = circles[slot].x, z = circles[slot].z }
			end
			return points
		end
	end
	return nil
end

-- A place for the boss: off the trail, behind the banner, over as few meteors as possible.
-- `people` are positions it should not land on.
function MeteorLayout.clearing(
	stage: Stage,
	radius: number,
	circles: { Circle },
	people: { Point },
	rng: () -> number
): Point
	local half = stage.rules.trailWidth / 2
	local gap = stage.rules.gap
	local best: Point = { x = stage.minX + radius, z = 0 }
	local bestScore = math.huge
	for x = stage.minX + radius, stage.maxX - radius, 2 do
		for z = stage.minZ + radius, BANNER_Z - 6 - radius, 2 do
			local room = (MeteorLayout.trailDistance(stage, x, z)) - radius - half - 2
			local score = if room < 0 then 1000 - room else rng()
			for _, circle in circles do
				local dx, dz = x - circle.x, z - circle.z
				if math.sqrt(dx * dx + dz * dz) < radius + circle.r + gap then
					score += 10
				end
			end
			for _, person in people do
				local dx, dz = x - person.x, z - person.z
				if math.sqrt(dx * dx + dz * dz) < radius + 4 then
					score += 100
				end
			end
			if score < bestScore then
				best, bestScore = { x = x, z = z }, score
			end
		end
	end
	return best
end

-- The nearest point to (x, z) that is inside the bounds and clear of every circle.
function MeteorLayout.freeSpot(
	x: number,
	z: number,
	circles: { Circle },
	margin: number,
	minX: number,
	maxX: number,
	minZ: number,
	maxZ: number
): (number, number)
	x, z = math.clamp(x, minX, maxX), math.clamp(z, minZ, maxZ)
	local function free(px: number, pz: number): boolean
		if px < minX or px > maxX or pz < minZ or pz > maxZ then
			return false
		end
		for _, circle in circles do
			local dx, dz = px - circle.x, pz - circle.z
			local need = circle.r + margin
			if dx * dx + dz * dz < need * need then
				return false
			end
		end
		return true
	end
	if free(x, z) then
		return x, z
	end
	for ring = 1, 60 do
		local steps = 8 + ring * 2
		for step = 0, steps - 1 do
			local angle = step / steps * math.pi * 2
			local px, pz = x + math.cos(angle) * ring, z + math.sin(angle) * ring
			if free(px, pz) then
				return px, pz
			end
		end
	end
	return x, z
end

return MeteorLayout
