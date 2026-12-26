--!strict
-- Written by tools/blender/style/manifest.py from the Blender exports. Do not edit by hand.
-- Collision size of every meteor shape at scale 1, by zone. Falls back to Default when a zone has none yet.
export type Shape = { variant: string, radius: number, height: number }

local MeteorShapes = {}

MeteorShapes.Default = { { variant = "A", radius = 9, height = 16 } } :: { Shape }

MeteorShapes.Zones = {
	[1] = {
		{ variant = "A", radius = 11, height = 18.8 },
		{ variant = "B", radius = 11, height = 16.7 },
		{ variant = "C", radius = 9.6, height = 21.2 },
		{ variant = "D", radius = 11, height = 17.5 },
	},
	[2] = {
		{ variant = "A", radius = 10.2, height = 12.5 },
		{ variant = "B", radius = 10.8, height = 20 },
		{ variant = "C", radius = 10.4, height = 21.2 },
		{ variant = "D", radius = 10.8, height = 16.2 },
	},
	[3] = {
		{ variant = "A", radius = 10.2, height = 13.8 },
		{ variant = "B", radius = 9.8, height = 15 },
		{ variant = "C", radius = 10.8, height = 14 },
	},
	[4] = {
		{ variant = "A", radius = 10, height = 21.2 },
		{ variant = "B", radius = 10.6, height = 22 },
		{ variant = "C", radius = 10.8, height = 16 },
		{ variant = "D", radius = 10.2, height = 15 },
	},
	[5] = {
		{ variant = "A", radius = 10.6, height = 22 },
		{ variant = "B", radius = 10, height = 21 },
		{ variant = "C", radius = 10, height = 16 },
	},
	[6] = {
		{ variant = "A", radius = 10.6, height = 13 },
		{ variant = "B", radius = 9, height = 21.5 },
		{ variant = "C", radius = 11, height = 15 },
		{ variant = "D", radius = 11, height = 14.6 },
	},
	[7] = {
		{ variant = "A", radius = 10.2, height = 15 },
		{ variant = "B", radius = 10.4, height = 19 },
		{ variant = "C", radius = 10.6, height = 21.2 },
		{ variant = "D", radius = 9.4, height = 16 },
	},
	[8] = {
		{ variant = "A", radius = 10, height = 18.8 },
		{ variant = "B", radius = 9.8, height = 20 },
		{ variant = "C", radius = 9.6, height = 22 },
		{ variant = "D", radius = 10.4, height = 21 },
	},
	[9] = {
		{ variant = "A", radius = 10.6, height = 17.5 },
		{ variant = "B", radius = 10.6, height = 17.5 },
		{ variant = "C", radius = 10.6, height = 22 },
		{ variant = "D", radius = 10.4, height = 18.8 },
	},
	[10] = {
		{ variant = "A", radius = 11, height = 21 },
		{ variant = "B", radius = 11, height = 19.2 },
		{ variant = "C", radius = 10.4, height = 21.9 },
	},
	[11] = {
		{ variant = "A", radius = 11, height = 19.9 },
		{ variant = "B", radius = 11, height = 20 },
		{ variant = "C", radius = 11, height = 19 },
		{ variant = "D", radius = 11, height = 21.7 },
	},
	[12] = {
		{ variant = "A", radius = 11, height = 21.2 },
		{ variant = "B", radius = 11, height = 21.4 },
		{ variant = "C", radius = 10.8, height = 21.9 },
		{ variant = "D", radius = 9.3, height = 21.9 },
	},
	[13] = {
		{ variant = "A", radius = 11, height = 21.2 },
		{ variant = "B", radius = 10.6, height = 21.9 },
		{ variant = "C", radius = 10.3, height = 21.9 },
		{ variant = "D", radius = 11, height = 20.5 },
	},
	[14] = {
		{ variant = "A", radius = 10.8, height = 21.9 },
		{ variant = "B", radius = 11, height = 20 },
		{ variant = "C", radius = 10.9, height = 21.9 },
	},
	[15] = {
		{ variant = "A", radius = 9.4, height = 21.9 },
		{ variant = "B", radius = 7.8, height = 21.9 },
		{ variant = "C", radius = 11, height = 20.2 },
		{ variant = "D", radius = 9.4, height = 21.9 },
	},
	[16] = {
		{ variant = "A", radius = 10.4, height = 21.6 },
		{ variant = "B", radius = 9.9, height = 21.2 },
		{ variant = "C", radius = 10.8, height = 21.9 },
		{ variant = "D", radius = 11, height = 20.4 },
	},
	[17] = {
		{ variant = "A", radius = 11, height = 17.7 },
		{ variant = "B", radius = 10.9, height = 21.9 },
		{ variant = "C", radius = 9.9, height = 21.9 },
		{ variant = "D", radius = 11, height = 18.8 },
	},
} :: { [number]: { Shape } }

function MeteorShapes.get(zoneId: number): { Shape }
	return MeteorShapes.Zones[zoneId] or MeteorShapes.Default
end

return MeteorShapes
