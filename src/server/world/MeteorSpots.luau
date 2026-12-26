--!strict
-- Which meteor shapes and sizes go where in a stage: a full layout at the start, then one spot at a
-- time for respawns. Pure like MeteorLayout, so lune can test it.
local MeteorLayout = require(script.Parent.MeteorLayout)

export type Shape = { variant: string, radius: number, height: number }
export type Rules = {
	-- Look scales for the meteor sizes, smallest first. Index 1 is the normal size.
	sizes: { number },
	-- A normal meteor wider than this is drawn smaller, so that a whole stage fits.
	maxRadius: number,
}
export type Meteor = {
	x: number,
	z: number,
	r: number,
	h: number,
	variant: string,
	size: number, -- index into Rules.sizes
	scale: number, -- what the model is scaled by
}

type Stage = MeteorLayout.Stage
type Circle = MeteorLayout.Circle
type Obstacle = MeteorLayout.Obstacle

local ATTEMPTS = 16
local KEEP_SIZES = 8 -- attempts before big meteors start to shrink
-- How much narrower a respawn may be drawn when the hole it has to fill is tight.
local SQUEEZE = { 0.9, 0.8 }

local MeteorSpots = {}

function MeteorSpots.scaleOf(rules: Rules, shape: Shape, size: number): number
	return math.min(1, rules.maxRadius / shape.radius) * rules.sizes[size]
end

local function tryPlace(
	stage: Stage,
	others: { Circle },
	obstacles: { Obstacle },
	rules: Rules,
	shape: Shape,
	size: number,
	rng: () -> number
): Meteor?
	local scale = MeteorSpots.scaleOf(rules, shape, size)
	local body = { r = shape.radius * scale, h = shape.height * scale }
	local point = MeteorLayout.find(stage, others, obstacles, body, rng)
	if not point then
		return nil
	end
	return {
		x = point.x,
		z = point.z,
		r = body.r,
		h = body.h,
		variant = shape.variant,
		size = size,
		scale = scale,
	}
end

-- One meteor beside the ones already there. Tries the wanted size with each shape, then smaller sizes.
function MeteorSpots.spot(
	stage: Stage,
	others: { Circle },
	obstacles: { Obstacle },
	rules: Rules,
	shapes: { Shape },
	wanted: number,
	rng: () -> number
): Meteor?
	local order = table.clone(shapes)
	table.sort(order, function(a, b)
		return a.radius < b.radius
	end)
	table.insert(order, 1, shapes[math.min(1 + math.floor(rng() * #shapes), #shapes)])
	for size = wanted, 1, -1 do
		local failed = math.huge
		for _, shape in order do
			-- A shape at least as wide as one that did not fit will not fit either.
			local radius = math.min(shape.radius, rules.maxRadius)
			if radius < failed then
				local meteor = tryPlace(stage, others, obstacles, rules, shape, size, rng)
				if meteor then
					return meteor
				end
				failed = radius
			end
		end
	end
	for _, factor in SQUEEZE do
		local narrow = { sizes = rules.sizes, maxRadius = rules.maxRadius * factor }
		local meteor = tryPlace(stage, others, obstacles, narrow, order[2], 1, rng)
		if meteor then
			return meteor
		end
	end
	return nil
end

-- A whole stage, widest first. `wanted` holds one size index per meteor. Returns the meteors in no
-- particular order; fewer than asked only if nothing else helps.
function MeteorSpots.fill(
	stage: Stage,
	rules: Rules,
	shapes: { Shape },
	wanted: { number },
	rng: () -> number,
	obstacles: { Obstacle }?
): { Meteor }
	local fixed: { Obstacle } = obstacles or {}
	local picks: { { shape: Shape, size: number } } = {}
	local start = math.floor(rng() * #shapes)
	for index, size in wanted do
		table.insert(picks, { shape = shapes[(start + index) % #shapes + 1], size = size })
	end
	local function radius(pick: { shape: Shape, size: number }): number
		return pick.shape.radius * MeteorSpots.scaleOf(rules, pick.shape, pick.size)
	end

	local best: { Meteor } = {}
	for attempt = 1, ATTEMPTS do
		table.sort(picks, function(a, b)
			return radius(a) > radius(b)
		end)
		local meteors: { Meteor } = {}
		local circles: { Circle } = {}
		for _, pick in picks do
			local meteor = tryPlace(stage, circles, fixed, rules, pick.shape, pick.size, rng)
			if not meteor then
				break
			end
			table.insert(meteors, meteor)
			table.insert(circles, { x = meteor.x, z = meteor.z, r = meteor.r })
		end
		if #meteors == #wanted then
			return meteors
		end
		if #meteors > #best then
			best = meteors
		end
		-- Still no room: make the biggest one a size smaller.
		if attempt >= KEEP_SIZES and picks[1].size > 1 then
			picks[1].size -= 1
		end
	end

	-- Very unlucky: keep the best try and squeeze the rest in wherever something fits.
	local circles: { Circle } = {}
	for _, meteor in best do
		table.insert(circles, { x = meteor.x, z = meteor.z, r = meteor.r })
	end
	while #best < #wanted do
		local meteor = MeteorSpots.spot(stage, circles, fixed, rules, shapes, 1, rng)
		if not meteor then
			break
		end
		table.insert(best, meteor)
		table.insert(circles, { x = meteor.x, z = meteor.z, r = meteor.r })
	end
	return best
end

return MeteorSpots
