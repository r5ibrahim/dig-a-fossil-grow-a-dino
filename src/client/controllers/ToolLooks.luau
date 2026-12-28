--!strict
-- How every tool looks and feels. Tune tools here; ToolVfx does the drawing.
local FxKit = require(script.Parent:WaitForChild("FxKit"))

export type Burst = { spray: FxKit.Spray, colors: ColorSequence, count: number }
export type Trail = { color: Color3, accent: Color3, life: number, clear: number, light: number, reach: number }
export type Idle = { texture: FxKit.Texture, rate: number, size: number, light: number }
export type Special = "drill" | "laser" | "cosmic" | "club"
export type Look = {
	color: Color3,
	accent: Color3,
	trail: Trail, -- reach: how far down from the tip the arc starts, as a share of the tool
	hit: { Burst }, -- sparks and dust where it strikes
	chips: { count: number, size: number, speed: number, glow: boolean }, -- glow adds pieces in the tool's colour
	broke: { bursts: { Burst }, chips: number }, -- on top of the meteor's own burst
	kick: number, -- camera nudge in degrees
	shake: number,
	idle: Idle?,
	special: Special?,
}

local rgb = Color3.fromRGB
local WHITE = Color3.new(1, 1, 1)

local function spray(
	key: string,
	texture: FxKit.Texture,
	size: number,
	speed: number,
	life: number,
	rise: number,
	drag: number,
	light: number,
	clear: number,
	streak: boolean?
): FxKit.Spray
	return {
		key = key,
		texture = texture,
		size = size,
		speed = speed,
		life = life,
		rise = rise,
		drag = drag,
		light = light,
		clear = clear,
		streak = streak,
	}
end

local function burst(shape: FxKit.Spray, from: Color3, to: Color3, count: number): Burst
	return { spray = shape, colors = ColorSequence.new(from, to), count = count }
end

local dust = spray("toolDust", "smoke", 2.2, 9, 0.9, 1, 5, 0, 0.35)
local grit = spray("toolGrit", "square", 0.35, 18, 0.6, -60, 1, 0, 0)
local sparks = spray("toolSparks", "ember", 0.5, 26, 0.4, -40, 2, 1, 0, true)
local metal = spray("toolMetal", "sparkle", 1, 42, 0.45, -50, 2, 1, 0, true)
local flash = spray("toolFlash", "star", 4, 0.5, 0.18, 0, 0, 1, 0)
local embers = spray("toolEmbers", "ember", 0.6, 9, 1.3, 9, 2, 1, 0)
local stars = spray("toolStars", "star", 1.8, 24, 0.7, 0, 4, 1, 0)
local nebula = spray("toolNebula", "smoke", 4, 7, 0.9, 0, 3, 0.7, 0.55)

local BROWN, TAN = rgb(160, 110, 66), rgb(224, 190, 135)
local GREY, PALE = rgb(150, 156, 170), rgb(222, 228, 240)
local BLUE, ICE = rgb(120, 190, 255), rgb(240, 250, 255)
local BONE, GOLD = rgb(255, 242, 210), rgb(255, 196, 60)
local RED, ORANGE = rgb(255, 55, 70), rgb(255, 165, 70)
local PURPLE, CYAN = rgb(170, 90, 255), rgb(90, 235, 255)
local YELLOW = rgb(255, 225, 70)

local ToolLooks = {}

ToolLooks.DEFAULT = "WoodenShovel"

ToolLooks.TOOLS = {
	WoodenShovel = {
		color = BROWN,
		accent = TAN,
		trail = { color = TAN, accent = BROWN, life = 0.12, clear = 0.6, light = 0, reach = 0.35 },
		hit = { burst(dust, TAN, BROWN, 6) },
		chips = { count = 3, size = 0.35, speed = 11, glow = false },
		broke = { bursts = { burst(dust, TAN, BROWN, 18) }, chips = 6 },
		kick = 0.3,
		shake = 0,
	},
	StonePick = {
		color = GREY,
		accent = PALE,
		trail = { color = PALE, accent = GREY, life = 0.13, clear = 0.45, light = 0.2, reach = 0.4 },
		hit = { burst(dust, PALE, GREY, 4), burst(grit, PALE, GREY, 8), burst(sparks, WHITE, rgb(255, 210, 120), 5) },
		chips = { count = 6, size = 0.45, speed = 14, glow = false },
		broke = { bursts = { burst(grit, PALE, GREY, 30), burst(dust, PALE, GREY, 14) }, chips = 10 },
		kick = 0.45,
		shake = 0.04,
	},
	IronPick = {
		color = BLUE,
		accent = ICE,
		trail = { color = ICE, accent = BLUE, life = 0.16, clear = 0.1, light = 1, reach = 0.5 },
		hit = { burst(metal, ICE, BLUE, 16), burst(flash, ICE, BLUE, 1), burst(grit, PALE, GREY, 5) },
		chips = { count = 7, size = 0.5, speed = 17, glow = false },
		broke = { bursts = { burst(metal, ICE, BLUE, 40), burst(flash, ICE, BLUE, 4) }, chips = 14 },
		kick = 0.65,
		shake = 0.07,
		idle = { texture = "star", rate = 1.5, size = 0.7, light = 0 },
	},
	BoneDrill = {
		color = GOLD,
		accent = BONE,
		trail = { color = BONE, accent = GOLD, life = 0.14, clear = 0.3, light = 0.7, reach = 0.5 },
		hit = { burst(dust, BONE, TAN, 7), burst(sparks, BONE, GOLD, 10) },
		chips = { count = 7, size = 0.55, speed = 18, glow = true },
		broke = { bursts = { burst(dust, BONE, GOLD, 24), burst(metal, BONE, GOLD, 36) }, chips = 18 },
		kick = 0.4, -- it strikes fast, so each nudge stays small
		shake = 0.1,
		idle = { texture = "sparkle", rate = 4, size = 0.7, light = 0 },
		special = "drill",
	},
	LaserExcavator = {
		color = RED,
		accent = ORANGE,
		trail = { color = ORANGE, accent = RED, life = 0.1, clear = 0.35, light = 1, reach = 0.3 },
		hit = { burst(embers, ORANGE, RED, 9), burst(sparks, WHITE, RED, 12), burst(flash, WHITE, RED, 1) },
		chips = { count = 8, size = 0.55, speed = 20, glow = true },
		broke = { bursts = { burst(embers, ORANGE, RED, 45), burst(flash, ORANGE, RED, 5) }, chips = 22 },
		kick = 0.8,
		shake = 0.12,
		idle = { texture = "ember", rate = 6, size = 0.55, light = 1.2 },
		special = "laser",
	},
	CosmicJackhammer = {
		color = PURPLE,
		accent = CYAN,
		trail = { color = CYAN, accent = PURPLE, life = 0.24, clear = 0.1, light = 1, reach = 0.65 },
		hit = { burst(stars, WHITE, CYAN, 9), burst(nebula, PURPLE, CYAN, 5), burst(flash, CYAN, PURPLE, 1) },
		chips = { count = 10, size = 0.65, speed = 24, glow = true },
		broke = { bursts = { burst(stars, CYAN, PURPLE, 55), burst(nebula, PURPLE, CYAN, 20) }, chips = 30 },
		kick = 1.1,
		shake = 0.22,
		idle = { texture = "star", rate = 9, size = 0.9, light = 2 },
		special = "cosmic",
	},
	BoneClub = {
		color = BONE,
		accent = YELLOW,
		trail = { color = BONE, accent = YELLOW, life = 0.18, clear = 0.3, light = 0.6, reach = 0.55 },
		hit = { burst(stars, YELLOW, WHITE, 14), burst(dust, BONE, TAN, 8), burst(flash, YELLOW, WHITE, 2) },
		chips = { count = 0, size = 0.4, speed = 14, glow = false },
		broke = { bursts = {}, chips = 0 },
		kick = 0.5,
		shake = 0,
		special = "club",
	},
} :: { [string]: Look }

return ToolLooks
