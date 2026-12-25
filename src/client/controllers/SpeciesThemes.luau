--!strict
-- What each species sheds, breathes and kicks up. Data for SpeciesVfx; the rarity aura itself is RarityVfx.
export type Place = "Body" | "Above" | "Feet" | "Tail" | "Mouth"
export type Spec = {
	place: Place,
	texture: string,
	colors: { Color3 },
	rate: number,
	life: number,
	size: number, -- for a dino about ten studs across, scaled to fit
	speed: number,
	rise: number, -- vertical acceleration
	glow: number,
	clear: number,
	streak: boolean, -- stretched along its path
	grow: boolean, -- puffs swell, sparks shrink
}
-- breath fires on roars and breath moves, dust on stomps and landings.
export type Theme = { ambient: { Spec }, breath: Spec, dust: { Color3 } }

local rgb = Color3.fromRGB
local SPARKLE = "rbxasset://textures/particles/sparkles_main.dds"
local STAR = "rbxasset://textures/sparkle.png"
local SMOKE = "rbxasset://textures/particles/smoke_main.dds"
local FIRE = "rbxasset://textures/particles/fire_main.dds"
local SPARK = "rbxasset://textures/particles/fire_sparks_main.dds"
local WHITE = rgb(255, 255, 255)
local EARTH = { rgb(215, 195, 160) }

local function spec(
	place: Place,
	texture: string,
	colors: { Color3 },
	rate: number,
	life: number,
	size: number,
	speed: number,
	rise: number,
	glow: number
): Spec
	local isPuff = texture == SMOKE
	return {
		place = place,
		texture = texture,
		colors = colors,
		rate = rate,
		life = life,
		size = size,
		speed = speed,
		rise = rise,
		glow = glow,
		clear = if isPuff then 0.6 else 0.05,
		streak = false,
		grow = isPuff,
	}
end

local function streak(base: Spec): Spec
	base.streak = true
	return base
end

local function breath(texture: string, colors: { Color3 }, size: number, speed: number, glow: number): Spec
	local result = spec("Mouth", texture, colors, 0, 0.9, size, speed, if texture == SMOKE then 1 else 0, glow)
	result.clear = 0.25
	result.grow = true
	return result
end

local PLAIN_BREATH = breath(SMOKE, { rgb(235, 235, 235) }, 0.8, 7, 0)

local themes: { [string]: Theme } = {
	PebbleRaptor = {
		ambient = { spec("Body", SMOKE, { rgb(120, 120, 128), rgb(90, 90, 98) }, 1.5, 0.8, 0.22, 1, -14, 0) },
		breath = PLAIN_BREATH,
		dust = { rgb(160, 160, 165) },
	},
	MossTrike = {
		ambient = {
			spec("Body", SPARKLE, { rgb(190, 235, 110), rgb(120, 190, 70) }, 2, 2.6, 0.22, 0.6, 0.4, 0.4), -- spores
		},
		breath = breath(SMOKE, { rgb(190, 225, 130) }, 0.8, 6, 0.1),
		dust = { rgb(150, 160, 95) },
	},
	AmberRaptor = {
		ambient = { spec("Body", STAR, { rgb(255, 225, 120), rgb(255, 160, 30) }, 2.5, 0.7, 0.5, 0.2, 0, 1) },
		breath = PLAIN_BREATH,
		dust = { rgb(230, 185, 110) },
	},
	FernStego = {
		ambient = {
			spec("Above", SPARKLE, { rgb(110, 210, 90), rgb(210, 230, 90) }, 2, 2.8, 0.4, 0.8, -1.4, 0.1), -- leaves
			spec("Body", SPARKLE, { rgb(235, 255, 170) }, 1.5, 2, 0.18, 0.5, 0.6, 0.6),
		},
		breath = breath(SPARKLE, { rgb(120, 215, 90), rgb(230, 240, 120) }, 0.4, 8, 0.2),
		dust = { rgb(150, 185, 100) },
	},
	SwiftRaptor = {
		ambient = { streak(spec("Tail", SPARKLE, { WHITE, rgb(110, 225, 255) }, 4, 0.5, 0.4, 7, 0, 0.6)) },
		breath = breath(SMOKE, { rgb(200, 245, 255) }, 0.7, 14, 0.2),
		dust = { rgb(200, 225, 230) },
	},
	ShieldTrike = {
		ambient = {
			spec("Body", STAR, { WHITE, rgb(140, 175, 255) }, 2.5, 0.5, 0.7, 0.1, 0, 1),
			spec("Feet", SMOKE, { rgb(200, 210, 235) }, 1, 1.2, 0.8, 0.8, 0.3, 0),
		},
		breath = breath(SMOKE, { rgb(215, 225, 255) }, 1, 9, 0.1),
		dust = { rgb(190, 200, 225) },
	},
	SunsetStego = {
		ambient = {
			spec("Body", SPARKLE, { rgb(255, 230, 130), rgb(255, 130, 70) }, 4, 2.2, 0.3, 0.8, 1, 1), -- sun motes
			spec("Above", STAR, { rgb(255, 215, 100) }, 1, 1, 0.8, 0.2, 0, 1),
		},
		breath = breath(SPARKLE, { rgb(255, 220, 110), rgb(255, 110, 70) }, 0.5, 9, 1),
		dust = { rgb(245, 185, 130) },
	},
	SkyPtero = {
		ambient = {
			spec("Feet", SMOKE, { WHITE, rgb(215, 235, 255) }, 3, 1.8, 1.3, 0.7, 0.2, 0.2), -- cloud wisps
			streak(spec("Tail", SPARKLE, { WHITE }, 2, 0.6, 0.35, 5, 0, 0.5)),
		},
		breath = breath(SMOKE, { WHITE }, 1.1, 12, 0.3),
		dust = { WHITE },
	},
	RiverSpino = {
		ambient = {
			streak(spec("Body", SPARKLE, { rgb(190, 250, 255), rgb(60, 180, 230) }, 5, 0.8, 0.26, 1, -12, 0.4)), -- drips
			spec("Feet", SMOKE, { rgb(170, 235, 240) }, 1.5, 1.4, 1, 0.8, 0.2, 0.1),
		},
		breath = breath(SPARKLE, { WHITE, rgb(70, 190, 240) }, 0.7, 15, 0.4),
		dust = { rgb(150, 220, 235), rgb(90, 180, 220) },
	},
	TyrantRex = {
		ambient = {
			spec("Above", STAR, { rgb(255, 230, 120) }, 2, 0.6, 0.8, 0.2, 0, 1), -- crown glints
			spec("Feet", SMOKE, EARTH, 2, 1.3, 1.1, 1, 0.4, 0),
		},
		breath = breath(SMOKE, { rgb(255, 235, 205), rgb(225, 190, 150) }, 1.4, 13, 0.1),
		dust = EARTH,
	},
	FrostRex = {
		ambient = {
			spec("Mouth", SMOKE, { WHITE, rgb(190, 230, 255) }, 3, 1.1, 0.7, 2.5, 0.4, 0.3), -- frosty breathing
			spec("Above", SPARKLE, { WHITE }, 4, 2.4, 0.24, 0.8, -1.6, 0.8), -- snowfall
			spec("Feet", SMOKE, { rgb(215, 240, 255) }, 2, 1.6, 1.3, 0.8, -0.2, 0.2),
		},
		breath = breath(SMOKE, { WHITE, rgb(120, 205, 255) }, 1.5, 17, 0.6),
		dust = { WHITE, rgb(190, 230, 255) },
	},
	MagmaRex = {
		ambient = {
			spec("Body", FIRE, { rgb(255, 210, 80), rgb(255, 70, 10) }, 4, 0.9, 0.35, 0.6, -10, 1), -- lava drips
			spec("Above", SMOKE, { rgb(75, 55, 55), rgb(35, 30, 32) }, 3, 1.8, 1.3, 1.4, 1.5, 0),
			spec("Mouth", SPARK, { rgb(255, 170, 50) }, 3, 0.8, 0.3, 2, 3, 1),
		},
		breath = breath(FIRE, { rgb(255, 230, 110), rgb(255, 70, 10) }, 1.5, 18, 1),
		dust = { rgb(90, 65, 60), rgb(255, 120, 40) },
	},
	CrystalSpino = {
		ambient = {
			spec("Body", STAR, { WHITE, rgb(90, 255, 230) }, 6, 0.6, 0.8, 0.2, 0, 1),
			spec("Above", SPARKLE, { rgb(190, 160, 255), rgb(90, 255, 230) }, 3, 1.8, 0.35, 0.8, -1.5, 1),
		},
		breath = breath(STAR, { WHITE, rgb(100, 255, 235), rgb(170, 130, 255) }, 0.8, 16, 1),
		dust = { rgb(170, 150, 255), rgb(130, 255, 235) },
	},
	ObsidianTrike = {
		ambient = {
			spec("Body", SPARK, { rgb(225, 150, 255), rgb(150, 50, 255) }, 6, 0.7, 0.4, 3, -5, 1),
			spec("Feet", SMOKE, { rgb(60, 35, 90), rgb(20, 15, 30) }, 3, 1.5, 1.4, 0.9, 0.3, 0),
		},
		breath = breath(SMOKE, { rgb(200, 110, 255), rgb(50, 20, 90) }, 1.5, 15, 0.7),
		dust = { rgb(70, 50, 100), rgb(180, 80, 255) },
	},
	VoidTitan = {
		ambient = {
			spec("Above", SMOKE, { rgb(150, 40, 230), rgb(20, 5, 40) }, 4, 1.8, 1.4, 1, 0.8, 0.2), -- wisps
			streak(spec("Above", SPARKLE, { rgb(255, 160, 255), rgb(160, 60, 255) }, 4, 0.9, 0.4, 3, 0, 1)),
			spec("Feet", SMOKE, { rgb(70, 20, 120), rgb(15, 5, 30) }, 3, 1.8, 1.8, 0.8, 0.2, 0),
		},
		breath = breath(SMOKE, { rgb(230, 120, 255), rgb(40, 5, 80) }, 2, 16, 0.8),
		dust = { rgb(90, 30, 150), rgb(30, 10, 55) },
	},
	AstralPtero = {
		ambient = {
			streak(spec("Above", STAR, { WHITE, rgb(140, 200, 255) }, 2, 0.8, 0.8, 13, -6, 1)), -- shooting stars
			spec("Body", STAR, { WHITE, rgb(170, 180, 255) }, 5, 1.4, 0.45, 0.6, 0, 1),
			spec("Tail", SPARKLE, { WHITE, rgb(120, 200, 255) }, 6, 0.9, 0.5, 1, 0, 1), -- comet tail
		},
		breath = breath(STAR, { WHITE, rgb(130, 190, 255), rgb(110, 90, 255) }, 1, 17, 1),
		dust = { rgb(180, 210, 255), rgb(110, 110, 230) },
	},
	MeteorRex = {
		ambient = {
			spec("Body", SPARK, { rgb(255, 220, 130), rgb(255, 80, 170) }, 7, 1.2, 0.5, 2.5, 4, 1),
			spec("Tail", FIRE, { rgb(255, 210, 120), rgb(255, 60, 160) }, 5, 0.7, 0.9, 1.5, 3, 1),
			spec("Above", SMOKE, { rgb(110, 60, 95), rgb(40, 28, 42) }, 3, 1.8, 1.5, 1.5, 1.4, 0),
		},
		breath = breath(FIRE, { rgb(255, 235, 170), rgb(255, 90, 180), rgb(130, 30, 110) }, 1.8, 19, 1),
		dust = { rgb(110, 75, 105), rgb(255, 130, 180) },
	},
	CelestialTitan = {
		ambient = {
			streak(spec("Above", STAR, { WHITE, rgb(255, 220, 110) }, 5, 1.6, 0.8, 4, -4, 1)), -- starfall
			spec("Body", SPARKLE, { WHITE, rgb(255, 225, 130) }, 5, 2.2, 0.45, 0.8, 0.9, 1),
			spec("Feet", SMOKE, { WHITE, rgb(255, 240, 200) }, 3, 2, 1.8, 0.7, 0.2, 0.4),
		},
		breath = breath(STAR, { WHITE, rgb(255, 225, 120), rgb(150, 215, 255) }, 1.2, 18, 1),
		dust = { rgb(255, 245, 215), rgb(255, 220, 120) },
	},
	Mount_Raptor = {
		ambient = { spec("Body", SPARKLE, { rgb(150, 235, 120), rgb(255, 215, 90) }, 2, 1.4, 0.25, 0.8, 0.3, 0.5) },
		breath = PLAIN_BREATH,
		dust = EARTH,
	},
	Mount_Triceratops = {
		ambient = { spec("Body", STAR, { WHITE, rgb(255, 220, 110) }, 3, 0.6, 0.6, 0.2, 0, 1) },
		breath = breath(SMOKE, { rgb(230, 235, 255) }, 1, 9, 0.1),
		dust = EARTH,
	},
	Mount_Pterodactyl = {
		ambient = {
			streak(spec("Tail", SPARKLE, { WHITE, rgb(110, 210, 255) }, 5, 0.6, 0.45, 6, 0, 0.8)),
			spec("Feet", SMOKE, { WHITE }, 2, 1.2, 1, 0.8, 0.2, 0.2),
		},
		breath = breath(SMOKE, { WHITE, rgb(150, 220, 255) }, 1, 13, 0.3),
		dust = { WHITE },
	},
	Mount_InfernalRex = {
		ambient = {
			spec("Feet", FIRE, { rgb(255, 200, 70), rgb(255, 60, 10) }, 6, 0.6, 0.8, 1, 3, 1), -- burning tracks
			spec("Tail", FIRE, { rgb(255, 180, 60), rgb(255, 50, 10) }, 4, 0.6, 0.7, 1, 3, 1),
			spec("Mouth", SMOKE, { rgb(80, 50, 50) }, 2, 1, 0.8, 2, 2, 0),
		},
		breath = breath(FIRE, { rgb(255, 230, 110), rgb(255, 60, 10) }, 1.5, 18, 1),
		dust = { rgb(90, 55, 50), rgb(255, 120, 40) },
	},
}

return themes
