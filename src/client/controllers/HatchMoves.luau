--!strict
-- How the egg moves before it bursts and how the dino arrives, one of each per rarity rank.
-- p runs 0 to 1. Offsets are relative to the pedestal top.
local ModelRig = require(script.Parent:WaitForChild("ModelRig"))

type Move = (p: number, t: number) -> (CFrame, Vector3)

local HatchMoves = {}
local sin, cos, abs, exp, pi = math.sin, math.cos, math.abs, math.exp, math.pi
local angles = CFrame.Angles
local v = Vector3.new

local function at(y: number): CFrame
	return CFrame.new(0, y, 0)
end

local function even(scale: number): Vector3
	return Vector3.one * scale
end

local function tall(amount: number): Vector3 -- stretch upwards, thinner sideways
	return v(1 - amount * 0.5, 1 + amount, 1 - amount * 0.5)
end

local function smooth(p: number): number
	p = math.clamp(p, 0, 1)
	return p * p * (3 - 2 * p)
end

-- Overshoots and settles at 1.
local function spring(p: number): number
	return if p >= 1 then 1 else 1 - exp(-6 * p) * cos(p * 11)
end

HatchMoves.eggs = {
	function(p, t) -- Common: rocks harder and harder
		return angles(0, 0, sin(t * 26) * 0.22 * p * p), tall(sin(t * 26) * 0.04 * p)
	end,
	function(p, t) -- Uncommon: three hops, each higher
		local hop = abs(sin(p * 3 * pi))
		return at(hop * (0.6 + p * 1.6)) * angles(0, 0, sin(t * 30) * 0.08 * p), tall((hop - 0.45) * 0.22)
	end,
	function(p, t) -- Rare: rises, turning, and trembles at the top
		local tremble = sin(t * 50) * 0.05 * p ^ 3
		return at(smooth(p * 1.3) * 2.2) * angles(tremble, p * p * 9, tremble), tall(p * 0.06)
	end,
	function(p, t) -- Epic: pulled up the beam into a blur
		return at(smooth(p) * 3) * angles(0, p ^ 3 * 45, sin(t * 40) * 0.04 * p), tall(p * p * 0.25)
	end,
	function(p, t) -- Legendary: a heartbeat that gets faster
		local beat = (p * (3 + p * 5)) % 1
		local thump = exp(-beat * 9) + 0.6 * exp(-abs(beat - 0.28) * 14)
		return at(smooth(p) * 1.6) * angles(0, t * 0.6, sin(t * 34) * 0.05 * p), even(1 + thump * (0.08 + p * 0.16))
	end,
	function(p, t) -- Mythic: crushed by its own gravity
		local crush = 1 - smooth((p - 0.35) / 0.65) * 0.5
		local tremble = sin(t * 60) * 0.12 * p * p
		return CFrame.new(tremble, 2.4 * smooth(p * 1.5), 0) * angles(tremble, p * p * 14, tremble), even(crush)
	end,
	function(p, t) -- Secret: flickers from place to place, then goes perfectly still
		local beat = math.floor(t * 11)
		local reach = if p < 0.8 then smooth(p * 1.6) * 1.8 else 0
		local shift = v(sin(beat * 12.9), abs(sin(beat * 4.1)) * 0.8, cos(beat * 7.7)) * reach
		return CFrame.new(shift + v(0, 1.8 * smooth(p * 1.3), 0)) * angles(0, beat * reach, 0), even(1 + p * 0.08)
	end,
	function(p, t) -- Celestial: ascends slowly and swells with light
		local rise = smooth(p) * 5.5
		return at(rise + sin(t * 2) * 0.15) * angles(sin(t) * 0.08, t * 0.9 + p ^ 4 * 12, 0), even(1 + p * p * 0.22)
	end,
} :: { Move }

-- Every entrance ends at rest with scale 1, except the last two ranks which stay in the air.
HatchMoves.dinos = {
	function(p) -- Common: pops up like toast
		return at(sin(p * pi) * 2.6) * angles(0, 0, sin(p * 9) * 0.12 * (1 - p)), even(spring(p * 1.4))
	end,
	function(p) -- Uncommon: somersault
		local flip = smooth(p * 1.2)
		return at(sin(math.min(p * 1.2, 1) * pi) * 4) * angles(-flip * pi * 2, 0, 0), even(smooth(p * 3))
	end,
	function(p) -- Rare: spirals up through the ring
		return at((1 - smooth(p)) * -2.5) * angles(0, (1 - smooth(p)) * 11, 0), even(smooth(p * 1.6))
	end,
	function(p) -- Epic: comes down the beam and lands
		local fall = 1 - smooth(p * 1.3)
		return at(fall * 13) * angles(0, fall * 6, 0),
			tall(if p > 0.77 then -0.3 * sin((p - 0.77) / 0.23 * pi) else 0.1)
	end,
	function(p) -- Legendary: a leap towards the camera and back into a stomp
		local jump = sin(smooth(p) * pi)
		return CFrame.new(0, jump * 4.5, -jump * 4) * angles(jump * 0.35, 0, 0), even(smooth(p * 2.5) + jump * 0.25)
	end,
	function(p) -- Mythic: climbs out of the dark, shaking it off
		local shake = sin(p * 40) * 0.12 * (1 - p)
		return at((1 - smooth(p)) * -7) * angles(0, shake, shake), tall((1 - p) * 0.35)
	end,
	function(p) -- Secret: falls like a comet, stops dead above the ground
		local fall = (1 - math.min(p * 1.8, 1)) ^ 2
		return CFrame.new(fall * 10, 1.2 + fall * 34, fall * 8) * angles(-fall * 3, fall * 5, 0), even(1)
	end,
	function(p) -- Celestial: gathers itself out of light while turning
		return at(2.4 + (1 - smooth(p)) * 5) * angles(0, (1 - smooth(p)) * pi * 2, 0), even(spring(p))
	end,
} :: { Move }

-- Once it has arrived: a roar that opens up over the first moments, then breathing.
function HatchMoves.rest(rank: number, t: number): (CFrame, Vector3)
	local hover = if rank == 7 then 1.2 elseif rank == 8 then 2.4 else 0
	local bob = if rank >= 7 then sin(t * 2) * 0.3 else 0
	return at(hover + bob) * angles(0, sin(t * 0.8) * 0.1, 0), tall(sin(t * 3) * 0.015)
end

-- amount 0 to 1. Rarer dinos strike a bigger pose.
function HatchMoves.roar(rank: number, amount: number, t: number): ModelRig.Pose
	local open = amount * (0.35 + rank * 0.03)
	local tremble = sin(t * 45) * 0.02 * amount
	local spread = amount * (0.35 + rank * 0.05) + sin(t * 5) * 0.12 * amount
	return {
		Head = angles(open * 0.7 + tremble, tremble, 0),
		Jaw = angles(-open, 0, 0),
		Tail = angles(-open * 0.4, sin(t * 6) * 0.2 * amount, 0),
		ArmL = angles(open * 1.6, 0, -spread * 0.6),
		ArmR = angles(open * 1.6, 0, spread * 0.6),
		WingL = angles(0, 0, -spread),
		WingR = angles(0, 0, spread),
	}
end

HatchMoves.smooth = smooth

return HatchMoves
