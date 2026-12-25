--!strict
-- Terrain accents for the dig zones (pools, ice sheets, craters, mounds, floating rocks) and spot finding.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local Types = require(ReplicatedStorage.Shared.Types)
local BuildKit = require(script.Parent.BuildKit)

local ZoneAccents = {}

type AccentKind = "Pool" | "Sheet" | "Crater" | "Mound" | "Floating"
type Accent = { kind: AccentKind, count: number, color: Color3, glow: boolean? }
export type Site = { x: number, z: number, radius: number }
export type Context = {
	folder: Folder,
	def: Types.ZoneDef,
	center: CFrame,
	random: Random,
	sites: { Site }, -- raised things already placed
	layer: number, -- next free height for flat paint, so discs never z-fight
}

local rgb = Color3.fromRGB
local WORLD = GameConfig.World
local HALF_WIDTH, HALF_DEPTH = WORLD.width / 2, WORLD.zoneDepth / 2
local LANE_HALF = 26
local SPAWN_HALF_WIDTH = 140 -- nodes appear within this; solid scenery stays outside it
local SPAWN_FRONT, SPAWN_BACK = 38, -42 -- local z range of SpawnArea
local WHITE = rgb(255, 255, 255)
local LAVA = rgb(255, 95, 20)
local MAGMA = rgb(255, 170, 30)

ZoneAccents.SpawnHalfWidth = SPAWN_HALF_WIDTH
ZoneAccents.SpawnFront = SPAWN_FRONT
ZoneAccents.SpawnBack = SPAWN_BACK

local ACCENTS: { { Accent } } = {
	{
		{ kind = "Pool", count = 4, color = rgb(255, 180, 50) },
		{ kind = "Mound", count = 2, color = rgb(140, 215, 90) },
	},
	{ { kind = "Pool", count = 8, color = rgb(25, 20, 28) } },
	{
		{ kind = "Pool", count = 4, color = rgb(70, 200, 230) },
		{ kind = "Mound", count = 3, color = rgb(80, 185, 90) },
	},
	{
		{ kind = "Pool", count = 6, color = LAVA, glow = true },
		{ kind = "Crater", count = 1, color = LAVA, glow = true },
	},
	{ { kind = "Sheet", count = 9, color = rgb(150, 220, 255) }, { kind = "Mound", count = 3, color = WHITE } },
	{ { kind = "Crater", count = 5, color = rgb(255, 120, 200), glow = true } },
	{
		{ kind = "Pool", count = 4, color = rgb(90, 255, 230), glow = true },
		{ kind = "Floating", count = 3, color = rgb(150, 120, 230) },
	},
	{
		{ kind = "Sheet", count = 6, color = rgb(25, 20, 38) },
		{ kind = "Pool", count = 4, color = rgb(170, 70, 255), glow = true },
	},
	{
		{ kind = "Mound", count = 6, color = rgb(250, 220, 150) },
		{ kind = "Pool", count = 2, color = rgb(80, 205, 215) },
	},
	{
		{ kind = "Pool", count = 8, color = rgb(110, 210, 90) },
		{ kind = "Mound", count = 2, color = rgb(95, 150, 120) },
	},
	{
		{ kind = "Pool", count = 6, color = rgb(30, 120, 200) },
		{ kind = "Mound", count = 4, color = rgb(255, 225, 160) },
	},
	{
		{ kind = "Sheet", count = 5, color = rgb(255, 240, 80), glow = true },
		{ kind = "Floating", count = 6, color = rgb(130, 140, 175) },
	},
	{
		{ kind = "Pool", count = 9, color = MAGMA, glow = true },
		{ kind = "Crater", count = 2, color = LAVA, glow = true },
	},
	{ { kind = "Floating", count = 8, color = rgb(255, 250, 235) }, { kind = "Mound", count = 5, color = WHITE } },
	{
		{ kind = "Crater", count = 2, color = rgb(200, 60, 255), glow = true },
		{ kind = "Floating", count = 6, color = rgb(80, 45, 130) },
	},
	{
		{ kind = "Crater", count = 3, color = rgb(140, 220, 255), glow = true },
		{ kind = "Floating", count = 4, color = rgb(70, 90, 190) },
	},
	{
		{ kind = "Pool", count = 5, color = rgb(255, 110, 240), glow = true },
		{ kind = "Floating", count = 7, color = rgb(130, 60, 200) },
	},
}

local function randomSide(random: Random): number
	return if random:NextNumber() < 0.5 then -1 else 1
end

function ZoneAccents.nextLayer(ctx: Context): number
	ctx.layer += 0.012
	return ctx.layer
end

-- Finds a spot for something solid: the side strips, or the strip behind SpawnArea.
function ZoneAccents.findSite(ctx: Context, radius: number, sidesOnly: boolean): Site?
	local random = ctx.random
	for _ = 1, 14 do
		local x, z
		if sidesOnly or random:NextNumber() < 0.7 then
			x = randomSide(random) * random:NextNumber(SPAWN_HALF_WIDTH + radius, HALF_WIDTH - 9 - radius)
			z = random:NextNumber(-HALF_DEPTH + radius, HALF_DEPTH - radius)
		else
			x = randomSide(random) * random:NextNumber(LANE_HALF + 12 + radius, SPAWN_HALF_WIDTH)
			z = random:NextNumber(-HALF_DEPTH + 4, SPAWN_BACK - 7)
		end
		local free = true
		for _, site in ctx.sites do
			if (Vector2.new(x, z) - Vector2.new(site.x, site.z)).Magnitude < radius + site.radius then
				free = false
				break
			end
		end
		if free then
			local site = { x = x, z = z, radius = radius }
			table.insert(ctx.sites, site)
			return site
		end
	end
	return nil
end

-- Flat paint may go anywhere except the central lane.
function ZoneAccents.flatSpot(ctx: Context, radius: number): CFrame
	local random = ctx.random
	local x = randomSide(random) * random:NextNumber(LANE_HALF + radius, HALF_WIDTH - 8 - radius)
	local z = random:NextNumber(-HALF_DEPTH + radius, HALF_DEPTH - radius)
	return ctx.center * CFrame.new(x, 0, z) * CFrame.Angles(0, random:NextNumber(0, math.pi), 0)
end

local BUILD_ACCENT: { [AccentKind]: (ctx: Context, accent: Accent, material: Enum.Material) -> () } = {
	Pool = function(ctx, accent, material)
		local diameter = ctx.random:NextNumber(18, 34)
		local spot = ZoneAccents.flatSpot(ctx, diameter / 2 + 2)
		BuildKit.disc(
			ctx.folder,
			"PoolRim",
			spot,
			diameter + 4,
			ZoneAccents.nextLayer(ctx),
			BuildKit.shade(ctx.def.ground, -0.35)
		)
		BuildKit.disc(ctx.folder, "Pool", spot, diameter, ZoneAccents.nextLayer(ctx), accent.color, material)
		local offset = spot * CFrame.new(diameter * 0.15, 0, diameter * 0.12)
		BuildKit.disc(
			ctx.folder,
			"PoolShine",
			offset,
			diameter * 0.45,
			ZoneAccents.nextLayer(ctx),
			BuildKit.shade(accent.color, 0.3),
			material
		)
	end,
	Sheet = function(ctx, accent, material)
		local width, depth = ctx.random:NextNumber(18, 34), ctx.random:NextNumber(12, 24)
		local spot = ZoneAccents.flatSpot(ctx, 21)
		BuildKit.decal(ctx.folder, "Sheet", spot, width, depth, ZoneAccents.nextLayer(ctx), accent.color, material)
		local inner = spot * CFrame.new(2, 0, -1) * CFrame.Angles(0, 0.5, 0)
		BuildKit.decal(
			ctx.folder,
			"SheetShine",
			inner,
			width * 0.5,
			depth * 0.45,
			ZoneAccents.nextLayer(ctx),
			BuildKit.shade(accent.color, 0.45),
			material
		)
	end,
	Crater = function(ctx, accent, material)
		local random = ctx.random
		local radius = random:NextNumber(12, 16)
		local site = ZoneAccents.findSite(ctx, radius + 2, true)
		if not site then
			return
		end
		local spot = ctx.center * CFrame.new(site.x, 0, site.z)
		BuildKit.disc(
			ctx.folder,
			"CraterFloor",
			spot,
			radius * 2,
			ZoneAccents.nextLayer(ctx),
			BuildKit.shade(ctx.def.ground, -0.5)
		)
		BuildKit.disc(ctx.folder, "CraterCore", spot, radius, ZoneAccents.nextLayer(ctx), accent.color, material)
		for index = 1, 8 do
			local size = Vector3.new(random:NextNumber(6, 9), random:NextNumber(4, 8), random:NextNumber(5, 7))
			local rock = spot
				* CFrame.Angles(0, index * math.pi / 4, 0)
				* CFrame.new(0, size.Y * 0.25, radius)
				* CFrame.Angles(-0.35, random:NextNumber(-0.3, 0.3), random:NextNumber(-0.2, 0.2))
			BuildKit.part(ctx.folder, "CraterRock", size, rock, BuildKit.shade(ctx.def.ground, -0.2))
		end
	end,
	Mound = function(ctx, accent, material)
		-- A mostly buried ball: its visible cap is 0.4 x diameter wide per side and 0.2 x diameter tall
		local diameter = ctx.random:NextNumber(24, 44)
		local site = ZoneAccents.findSite(ctx, diameter * 0.4, true)
		if site then
			local position = ctx.center * CFrame.new(site.x, -diameter * 0.3, site.z)
			BuildKit.part(ctx.folder, "Mound", Vector3.one * diameter, position, accent.color, {
				material = material,
				shape = Enum.PartType.Ball,
			})
		end
	end,
	Floating = function(ctx, accent)
		local random = ctx.random
		local width = random:NextNumber(12, 24)
		local spot = ZoneAccents.flatSpot(ctx, width / 2) * CFrame.new(0, random:NextNumber(32, 60), 0)
		local options: BuildKit.PartOptions = { collide = false }
		local dark = BuildKit.shade(accent.color, -0.3)
		BuildKit.part(ctx.folder, "FloatTop", Vector3.new(width, 3, width * 0.8), spot, accent.color, options)
		BuildKit.part(
			ctx.folder,
			"FloatMid",
			Vector3.new(width * 0.7, 4, width * 0.55),
			spot * CFrame.new(0, -3.5, 0),
			dark,
			options
		)
		BuildKit.part(
			ctx.folder,
			"FloatTip",
			Vector3.new(width * 0.35, 5, width * 0.3),
			spot * CFrame.new(0, -8, 0),
			dark,
			options
		)
		BuildKit.part(
			ctx.folder,
			"FloatGem",
			Vector3.new(3, 5, 3),
			spot * CFrame.new(1, 3.5, 0) * CFrame.Angles(0.2, 0.4, 0.2),
			ctx.def.accent,
			{
				collide = false,
				material = Enum.Material.Neon,
			}
		)
	end,
}

function ZoneAccents.build(ctx: Context)
	local accents = ACCENTS[ctx.def.id]
	if not accents then
		return
	end
	for _, accent in accents do
		local material = if accent.glow then Enum.Material.Neon else Enum.Material.SmoothPlastic
		for _ = 1, accent.count do
			BUILD_ACCENT[accent.kind](ctx, accent, material)
		end
	end
end

return ZoneAccents
