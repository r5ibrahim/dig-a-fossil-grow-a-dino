--!strict
-- Where meteors can go in a stage. Plain numbers only, no Roblox
-- services, so lune can test it.
-- Stage space: x across the lane, z along it with +z towards the hub, origin at the stage centre.
-- A circle is the upright collision cylinder seen from above.

export type Point = { x: number, z: number }
export type Circle = { x: number, z: number, r: number }
-- Something to stay away from: at least `clearance` studs between its edge and a meteor's edge.
export type Obstacle = { x: number, z: number, r: number, clearance: number }
export type Body = { r: number, h: number }
-- A solid of the map seen from above: half sizes, turned `rot` radians about Y.
export type Box = { x: number, z: number, hx: number, hz: number, rot: number }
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

local MeteorLayout = {}

local SIDE_LIMIT = 52 -- side props stand between here and the wall feet
local END_MARGIN = 4 -- off the closing wall of the last stage
MeteorLayout.BannerZ = 48
local BANNER_HALF = 31 -- half the cloth, plus a little
local BANNER_POLE_X = 34
local BANNER_POLE_RADIUS = 2.2
local PROP_LIMIT = 20 -- longer half sizes are walls, which SIDE_LIMIT already covers
local BANNER_CLEAR_HEIGHT = 19 -- the cloth hangs down to about 17.6; lower tops may pass under it
local BANNER_SHARE = 0.6 -- tops are rounded, so only the middle of a meteor has to stay clear
local GRID_STEP = 1.5
local CANDIDATE_JITTER = 7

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
			{ x = side * BANNER_POLE_X, z = MeteorLayout.BannerZ, r = BANNER_POLE_RADIUS, clearance = rules.gap }
		)
	end
	return {
		rules = rules,
		trail = trail :: { Point },
		minX = -math.min(SIDE_LIMIT, halfWidth),
		maxX = math.min(SIDE_LIMIT, halfWidth),
		-- The next stage starts right behind; its meteors stop `zoneGap` short of its own entrance.
		minZ = -halfDepth + (if rules.closedEnd then END_MARGIN else 0),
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

-- Distance to the banner cloth seen from above, and the closest point of it.
function MeteorLayout.bannerDistance(x: number, z: number): (number, number, number)
	local px = math.clamp(x, -BANNER_HALF, BANNER_HALF)
	local pz = math.clamp(z, MeteorLayout.BannerZ - 0.5, MeteorLayout.BannerZ + 1.5)
	return math.sqrt((x - px) * (x - px) + (z - pz) * (z - pz)), px, pz
end

-- Circles that stand in for the side props, so that no meteor leaves too little room to walk past one.
function MeteorLayout.around(boxes: { Box }, clearance: number): { Obstacle }
	local obstacles: { Obstacle } = {}
	for _, box in boxes do
		local long, short = math.max(box.hx, box.hz), math.min(box.hx, box.hz)
		if long > PROP_LIMIT or short <= 0 then
			continue
		end
		local count = math.ceil(long / short) + (if long > short then 1 else 0)
		local cos, sin = math.cos(box.rot), math.sin(box.rot)
		for index = 1, count do
			local t = if count == 1 then 0 else (index - 1) / (count - 1) * 2 - 1
			local along = t * (long - short)
			local lx, lz = if box.hx >= box.hz then along else 0, if box.hx >= box.hz then 0 else along
			table.insert(obstacles, {
				x = box.x + lx * cos + lz * sin,
				z = box.z - lx * sin + lz * cos,
				r = short * 1.15,
				clearance = clearance,
			})
		end
	end
	return obstacles
end

function MeteorLayout.underBanner(body: Body): (boolean, number)
	return body.h >= BANNER_CLEAR_HEIGHT, body.r * BANNER_SHARE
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
	if MeteorLayout.underBanner(body) then
		add((MeteorLayout.bannerDistance(x, z)) - r * BANNER_SHARE)
	end
	return first, second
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

return MeteorLayout
