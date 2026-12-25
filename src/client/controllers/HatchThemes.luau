--!strict
-- What a hatch is made of: ice for frost dinos, lava for magma ones, and so on.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local SceneFx = require(script.Parent:WaitForChild("SceneFx"))
local Types = require(Shared:WaitForChild("Types"))
local VfxController = require(script.Parent:WaitForChild("VfxController"))

type Act = "spikes" | "flutter" | "fountain" | "vortex" | "streaks" | "rays" | "meteor"
export type Theme = {
	act: Act,
	shape: SceneFx.Shape,
	material: Enum.Material,
	dust: string,
	rise: number, -- dust acceleration, negative falls
	colors: { Color3 },
}

local HatchThemes = {}
local random = Random.new()
local rgb = Color3.fromRGB
local M = Enum.Material
local T = SceneFx.Textures
local WHITE = Color3.new(1, 1, 1)

local function theme(
	act: Act,
	shape: SceneFx.Shape,
	material: Enum.Material,
	dust: string,
	rise: number,
	colors: { Color3 }
): Theme
	return { act = act, shape = shape, material = material, dust = dust, rise = rise, colors = colors }
end

local THEMES: { [string]: Theme } = {
	rock = theme("spikes", "Block", M.Slate, T.smoke, 1, { rgb(165, 160, 155), rgb(110, 108, 115) }),
	leaf = theme("flutter", "Block", M.Grass, T.square, -4, { rgb(110, 200, 80), rgb(200, 235, 110) }),
	amber = theme("fountain", "Ball", M.Glass, T.sparkle, 2, { rgb(255, 170, 45), rgb(255, 225, 130) }),
	feather = theme("flutter", "Block", M.SmoothPlastic, T.sparkle, 0, { rgb(255, 255, 255), rgb(150, 215, 255) }),
	shield = theme("spikes", "Wedge", M.Metal, T.ember, 0, { rgb(120, 160, 245), rgb(255, 235, 200) }),
	sun = theme("rays", "Wedge", M.Neon, T.ember, 6, { rgb(255, 130, 70), rgb(255, 215, 90) }),
	water = theme("fountain", "Ball", M.Glass, T.smoke, -8, { rgb(80, 190, 235), rgb(215, 245, 255) }),
	bone = theme("spikes", "Wedge", M.Sand, T.smoke, 1, { rgb(248, 238, 212), rgb(205, 180, 135) }),
	ice = theme("spikes", "Wedge", M.Ice, T.sparkle, -5, { rgb(205, 240, 255), rgb(110, 180, 255) }),
	lava = theme("fountain", "Ball", M.Neon, T.ember, 10, { rgb(255, 110, 25), rgb(255, 205, 70) }),
	crystal = theme("spikes", "Wedge", M.Neon, T.star, 0, { rgb(95, 255, 230), rgb(150, 120, 255) }),
	obsidian = theme("spikes", "Wedge", M.Glass, T.sparkle, 3, { rgb(35, 28, 50), rgb(180, 80, 255) }),
	void = theme("vortex", "Ball", M.Neon, T.smoke, 2, { rgb(95, 25, 170), rgb(215, 85, 255) }),
	star = theme("streaks", "Block", M.Neon, T.star, 0, { rgb(175, 215, 255), rgb(255, 255, 255) }),
	meteor = theme("meteor", "Block", M.CrackedLava, T.ember, 8, { rgb(255, 120, 190), rgb(255, 170, 70) }),
	divine = theme("rays", "Block", M.Neon, T.star, 4, { rgb(255, 225, 120), rgb(255, 255, 255) }),
	storm = theme("streaks", "Block", M.Neon, T.ember, 0, { rgb(255, 240, 90), rgb(200, 225, 255) }),
}

-- First match in the dino's id wins, so new species get a fitting theme from their name.
local WORDS: { { string } } = {
	{ "Meteor", "meteor" },
	{ "Celest", "divine" },
	{ "Divine", "divine" },
	{ "Astral", "star" },
	{ "Star", "star" },
	{ "Cosmic", "star" },
	{ "Galaxy", "star" },
	{ "Nebula", "star" },
	{ "Void", "void" },
	{ "Shadow", "void" },
	{ "Obsidian", "obsidian" },
	{ "Crystal", "crystal" },
	{ "Magma", "lava" },
	{ "Lava", "lava" },
	{ "Infern", "lava" },
	{ "Molten", "lava" },
	{ "Frost", "ice" },
	{ "Ice", "ice" },
	{ "Glacier", "ice" },
	{ "Thunder", "storm" },
	{ "Storm", "storm" },
	{ "Sun", "sun" },
	{ "River", "water" },
	{ "Reef", "water" },
	{ "Coral", "water" },
	{ "Tide", "water" },
	{ "Sky", "feather" },
	{ "Swift", "feather" },
	{ "Shield", "shield" },
	{ "Tyrant", "bone" },
	{ "Bone", "bone" },
	{ "Amber", "amber" },
	{ "Moss", "leaf" },
	{ "Fern", "leaf" },
	{ "Mushroom", "leaf" },
}

function HatchThemes.forDino(def: Types.DinoDef): Theme
	for _, word in WORDS do
		if string.find(def.id, word[1], 1, true) then
			return THEMES[word[2]]
		end
	end
	return if def.archetype == "Ptero" then THEMES.feather else THEMES.rock
end

local MUTATIONS: { [string]: string } = {
	Gold = "amber",
	Diamond = "crystal",
	Magma = "lava",
	Frozen = "ice",
	Void = "void",
	Astral = "star",
	Divine = "divine",
	Galaxy = "star",
}

function HatchThemes.forMutation(mutation: string): Theme
	return THEMES[MUTATIONS[mutation] or "rock"]
end

function HatchThemes.named(name: string): Theme
	return THEMES[name] or THEMES.rock
end

local function around(angle: number, radius: number): Vector3
	return Vector3.new(math.cos(angle), 0, math.sin(angle)) * radius
end

local acts: { [string]: (stage: SceneFx.Stage, center: Vector3, ground: number, look: Theme, rank: number) -> () } = {}

-- Rocks, ice or crystals burst out of the ground in a crown.
function acts.spikes(stage, center, ground, look, rank)
	local count = 5 + rank
	for index = 1, count do
		local angle = index / count * math.pi * 2
		local tall = random:NextNumber(1.8, 3) + rank * 0.25
		local foot = Vector3.new(center.X, ground, center.Z) + around(angle, 4.5 + index % 2 * 1.2)
		local up = CFrame.new(foot) * CFrame.Angles(0, -angle - math.pi / 2, 0) * CFrame.Angles(-0.35, 0, 0)
		local part = SceneFx.part(stage, {
			shape = look.shape,
			size = Vector3.new(1.1, tall, 1.1),
			cframe = up * CFrame.new(0, -tall, 0),
			color = look.colors[index % #look.colors + 1],
			material = look.material,
		})
		task.delay(index * 0.025, function()
			SceneFx.tween(part, 0.35, { CFrame = up * CFrame.new(0, tall * 0.4, 0) }, Enum.EasingStyle.Back)
		end)
	end
end

-- Leaves or feathers thrown up that drift down again.
function acts.flutter(stage, center, _, look, rank)
	SceneFx.debris(stage, {
		count = 14 + rank * 3,
		from = center,
		size = 0.8,
		colors = look.colors,
		material = look.material,
		speed = 16,
		up = 14,
		gravity = 5,
		life = 3,
		sway = 3,
	})
end

-- Droplets of water, amber or lava jump up and fall, with a splash ring below.
function acts.fountain(stage, center, ground, look, rank)
	for wave = 0, 2 do
		task.delay(wave * 0.16, function()
			if stage.alive then
				SceneFx.debris(stage, {
					count = 6 + rank,
					from = center,
					shape = "Ball",
					size = 0.7,
					colors = look.colors,
					material = look.material,
					speed = 9,
					up = 24 + rank,
					gravity = 55,
					life = 1.4,
				})
				local floor = Vector3.new(center.X, ground + 0.2, center.Z)
				VfxController.shockwave(floor, look.colors[wave % #look.colors + 1], 6 + wave * 2)
			end
		end)
	end
end

-- Orbs spiral inwards to the middle and vanish.
function acts.vortex(stage, center, _, look, rank)
	local orbit =
		SceneFx.orbit(stage, center, 8 + rank, Vector3.one * 0.7, look.colors[1], look.colors[2], look.material)
	orbit.radius, orbit.spin, orbit.wave = 11, 5, 1.5
	SceneFx.every(stage, function(dt)
		orbit.radius = math.max(orbit.radius - dt * 8, 0)
		orbit.spin += dt * 8
		if orbit.radius > 0 then
			return true
		end
		for _, part in orbit.parts do
			part:Destroy()
		end
		orbit.parts = {}
		return false
	end)
end

-- One glowing streak that falls from the sky to a spot on the ground.
function HatchThemes.streak(stage: SceneFx.Stage, target: Vector3, color: Color3, size: number)
	local from = target + Vector3.new(random:NextNumber(-14, 14), 42, random:NextNumber(-14, 14))
	local along = target - from
	local part = SceneFx.part(stage, {
		size = Vector3.new(0.22, 0.22, 7) * size,
		cframe = CFrame.lookAt(from, target),
		color = color,
	})
	SceneFx.tween(
		part,
		0.45,
		{ CFrame = CFrame.lookAt(target, target + along) },
		Enum.EasingStyle.Quad,
		Enum.EasingDirection.In
	)
	task.delay(0.45, function()
		if stage.alive then
			part:Destroy()
			VfxController.burst(target, color, 8)
		end
	end)
end

function acts.streaks(stage, center, ground, look, rank)
	for index = 1, 5 + rank do
		task.delay(index * 0.12, function()
			if stage.alive then
				local spot = Vector3.new(center.X, ground, center.Z)
					+ around(random:NextNumber(0, 6.3), random:NextNumber(4, 12))
				HatchThemes.streak(stage, spot, look.colors[index % #look.colors + 1], 1)
			end
		end)
	end
end

-- Long flat rays fanning out behind the reveal.
function acts.rays(stage, center, _, look, rank)
	local count = 8 + math.floor(rank / 2) * 2
	local beams: { Beam } = {}
	for index = 1, count do
		local beam = SceneFx.beam(stage, center, center, look.colors[index % #look.colors + 1], 0.2, 2)
		beam.Transparency = NumberSequence.new(0.5, 1)
		table.insert(beams, beam)
	end
	SceneFx.every(stage, function(_, now)
		for index, beam in beams do
			local angle = index / count * math.pi * 2 + now * 0.4
			local tip = beam.Attachment1
			if tip then
				tip.WorldPosition = center + around(angle, 13) + Vector3.new(0, math.sin(index * 2.4) * 7, 0)
			end
		end
		return true
	end)
end

-- A burning rock slams in from the side. It lands as the shell bursts.
function acts.meteor(stage, center, ground, look, rank)
	local from = center + Vector3.new(26, 40, 14)
	local rock = SceneFx.part(stage, {
		shape = "Ball",
		size = Vector3.one * 3.5,
		cframe = CFrame.new(from),
		color = look.colors[1],
		material = look.material,
	})
	local tail = SceneFx.beam(stage, center, from, look.colors[2], 3, 0.4)
	SceneFx.tween(rock, 0.4, { CFrame = CFrame.new(center) }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	task.delay(0.4, function()
		if not stage.alive then
			return
		end
		rock:Destroy()
		tail:Destroy()
		VfxController.shockwave(Vector3.new(center.X, ground + 0.3, center.Z), look.colors[1], 22)
		VfxController.shake(0.8)
		SceneFx.debris(stage, {
			count = 14 + rank,
			from = center,
			size = 1.1,
			colors = look.colors,
			material = look.material,
			speed = 26,
			up = 12,
			gravity = 50,
			life = 1.5,
		})
	end)
end

function HatchThemes.act(stage: SceneFx.Stage, center: Vector3, ground: number, look: Theme, rank: number)
	acts[look.act](stage, center, ground, look, rank)
end

-- Two emitters in the theme's colours: the theme's own dust and a white glint.
function HatchThemes.dust(stage: SceneFx.Stage, center: Vector3, look: Theme, rank: number): { ParticleEmitter }
	local size = if look.dust == T.smoke then 3 else 0.9 + rank * 0.06
	return {
		SceneFx.emitter(stage, center, look.dust, look.colors, size, 14 + rank, look.rise, 1.5),
		SceneFx.emitter(stage, center, T.sparkle, { look.colors[1], WHITE }, 0.8, 9 + rank, 1, 1.1),
	}
end

return HatchThemes
