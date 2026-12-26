--!strict
-- Free ground for the boss and for dropped loot. Pure like MeteorLayout, so lune can test it.
local MeteorLayout = require(script.Parent.MeteorLayout)

type Circle = MeteorLayout.Circle
type Point = MeteorLayout.Point
type Stage = MeteorLayout.Stage

local OpenGround = {}

-- A place for the boss: off the trail, behind the banner, over as few meteors as possible.
-- `people` are positions it should not land on.
function OpenGround.clearing(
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
		for z = stage.minZ + radius, MeteorLayout.BannerZ - 6 - radius, 2 do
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
function OpenGround.freeSpot(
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

return OpenGround
