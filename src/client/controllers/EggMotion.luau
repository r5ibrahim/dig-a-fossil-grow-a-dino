--!strict
-- The idle personality of each egg tier. Pure maths: time in, an offset from the resting place and a swell out.
export type Moves = { offset: CFrame, swell: number, stretch: number } -- swell grows it, stretch makes it taller
type Style = (t: number) -> (Vector3, Vector3, number, number) -- shift (studs), turn (radians), swell, stretch

local EggMotion = {}
local sin, cos, abs, pi = math.sin, math.cos, math.abs, math.pi
local v = Vector3.new
local ZERO = Vector3.zero

-- 0 outside the window, otherwise 0 to 1 through it. The window opens once per period.
local function window(t: number, period: number, length: number): number
	local phase = t % period
	return if phase < length then phase / length else 0
end

-- A bump that rises and falls once per window.
local function bump(t: number, period: number, length: number): number
	return sin(window(t, period, length) * pi)
end

-- Smooth noise between -1 and 1.
local function drift(t: number, lane: number): number
	return math.clamp(math.noise(t, lane * 13.7) * 2, -1, 1)
end

local styles: { Style } = {
	function(t) -- Stone: rocks from side to side with a clunk
		local tilt = sin(t * 2.4)
		return v(tilt * 0.06, 0, 0), v(0, 0, -tilt * abs(tilt) * 0.13), 0, 0
	end,
	function(t) -- Moss: slow lazy sway
		return ZERO, v(sin(t * 0.7) * 0.05, sin(t * 0.4) * 0.15, sin(t * 0.9) * 0.09), 0, sin(t * 0.9) * 0.015
	end,
	function(t) -- Amber: thick and syrupy
		local ooze = sin(t * 1.1 + sin(t * 1.1) * 0.6)
		return ZERO, v(0, 0, ooze * 0.04), 0, ooze * 0.05
	end,
	function(t) -- Fern: a breeze that gusts and twists it
		local gust = 0.4 + bump(t, 4, 2)
		return ZERO, v(0, sin(t * 1.3) * 0.2 * gust, sin(t * 2.1) * 0.08 * gust), 0, 0
	end,
	function(t) -- Raptor: quick darting glances
		local side = if math.floor(t / 1.6) % 2 == 0 then 1 else -1
		local dart = math.min(window(t, 1.6, 1.6) * 7, 1)
		return v(0, bump(t, 1.6, 0.2) * 0.15, 0), v(0, side * (dart * 2 - 1) * 0.35, side * 0.03), 0, 0
	end,
	function(t) -- Trike: paws the ground, then charges
		local paw = sin(t * 14) * bump(t, 3, 1)
		local charge = bump(t - 1, 3, 0.45)
		return v(0, 0, 0.12 * bump(t, 3, 1) - 0.45 * charge), v(-0.16 * charge + paw * 0.03, 0, 0), 0, -0.05 * charge
	end,
	function(t) -- Stego: a tail wag that ends in a thump
		local wag = bump(t, 2.6, 1.8)
		return ZERO, v(0, sin(t * 7) * 0.14 * wag, 0), 0, -0.12 * bump(t - 1.9, 2.6, 0.3)
	end,
	function(t) -- Ptero: flutters and nearly takes off
		local flight = bump(t, 3.2, 1.6)
		return v(0, flight * (0.45 + sin(t * 22) * 0.08), 0), v(0, 0, sin(t * 22) * 0.05 * flight), 0, 0.04 * flight
	end,
	function(t) -- Spino: rolls like it is swimming
		return v(sin(t * 1.5) * 0.12, 0, 0), v(sin(t * 3) * 0.05, cos(t * 1.5) * 0.16, sin(t * 1.5) * 0.1), 0, 0
	end,
	function(t) -- T-Rex: heavy stomps that ring on
		local phase = t % 1.7
		local ring = math.exp(-phase * 5) * sin(phase * 32)
		return v(0, bump(t + 0.3, 1.7, 0.3) * 0.35, 0), v(ring * 0.05, 0, ring * 0.07), 0, -0.1 * math.exp(-phase * 9)
	end,
	function(t) -- Frost: shivers in fits
		local shiver = (0.25 + bump(t, 2.2, 1.3)) * sin(t * 55)
		return v(shiver * 0.035, 0, 0), v(0, shiver * 0.03, shiver * 0.025), -0.015, 0
	end,
	function(t) -- Magma: heat pulses, with a shudder at the peak
		local heat = bump(t, 1.8, 1.1)
		local shudder = heat * heat * sin(t * 48)
		return v(shudder * 0.04, 0, 0), v(0, 0, shudder * 0.035), heat * 0.07, heat * 0.02
	end,
	function(t) -- Crystal: turns in exact ticks and rings after each
		local tick, phase = math.floor(t), t % 1
		local turn = tick + math.min(phase * 6, 1)
		return ZERO, v(0, turn * pi / 4, sin(phase * 60) * 0.03 * math.exp(-phase * 6)), 0, 0
	end,
	function(t) -- Obsidian: leans in slowly, then snaps back
		local phase = window(t, 3.4, 3.4)
		local lean = if phase < 0.85 then phase / 0.85 else (1 - phase) / 0.15 * cos((phase - 0.85) * 60)
		return ZERO, v(-lean * 0.17, sin(t * 0.5) * 0.2, 0), 0, lean * 0.03
	end,
	function(t) -- Void: glitches out of place and briefly implodes
		local beat = math.floor(t * 14)
		local glitch = if beat % 9 < 2 then 1 else 0.15
		local shift = v(drift(beat * 0.71, 1), drift(beat * 0.71, 2) * 0.5, drift(beat * 0.71, 3)) * 0.2 * glitch
		return shift, v(0, t * 0.4, drift(beat * 0.71, 4) * 0.08 * glitch), -0.14 * bump(t, 4.3, 0.35), 0
	end,
	function(t) -- Astral: drifts in a slow figure of eight
		return v(sin(t * 0.8) * 0.3, sin(t * 1.3) * 0.12, sin(t * 1.6) * 0.18), v(0, t * 0.35, sin(t * 0.8) * 0.1), 0, 0
	end,
	function(t) -- Celestial: floats and slowly turns, glowing brighter with each breath
		return v(0, sin(t * 0.9) * 0.22, 0),
			v(sin(t * 0.6) * 0.04, t * 0.3, cos(t * 0.6) * 0.04),
			sin(t * 0.9) * 0.035,
			0
	end,
}

-- How high rare eggs hover above the pedestal.
function EggMotion.lift(rank: number): number
	return if rank >= 6 then 0.35 + (rank - 6) * 0.2 else 0
end

-- excite is 0 to 1: how close the egg is to evolving. calm leaves out everything sudden.
function EggMotion.idle(tier: number, rank: number, t: number, excite: number, calm: boolean): Moves
	local breath = sin(t * (1.4 + rank * 0.08)) * (0.008 + rank * 0.003)
	local wobble = CFrame.Angles(sin(t * 1.1) * 0.02, 0, sin(t * 1.4 + 1) * 0.025)
	if calm then
		return { offset = CFrame.new(0, EggMotion.lift(rank), 0) * wobble, swell = breath, stretch = 0 }
	end
	local style = styles[tier] or styles[1]
	local shift, turn, swell, stretch = style(t)
	local y = EggMotion.lift(rank) * (1 + sin(t * 1.2) * 0.3)
	local roll = 0
	if excite > 0 then
		local period = 3.4 - excite * 2
		roll = sin(t * 38) * bump(t, period, 0.45) * (0.03 + excite * 0.05) -- shake, hop, land
		y += bump(t - 0.45, period, 0.32) * (0.25 + excite * 0.45)
		stretch += bump(t - 0.45, period, 0.32) * 0.09 - bump(t - 0.77, period, 0.2) * 0.14 * excite
	end
	return {
		offset = CFrame.new(shift + v(0, y, 0)) * wobble * CFrame.Angles(turn.X, turn.Y, turn.Z + roll),
		swell = breath + swell,
		stretch = stretch,
	}
end

-- Squash and stretch after eating, settling over about half a second.
function EggMotion.gulp(elapsed: number): number
	return if elapsed < 0.7 then sin(elapsed * 20) * 0.2 * math.exp(-elapsed * 6) else 0
end

return EggMotion
