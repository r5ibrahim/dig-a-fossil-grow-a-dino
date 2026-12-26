--!strict
-- Written by tools/blender/style/manifest.py from the Blender exports. Do not edit by hand.
-- Collision size of every meteor shape at scale 1, by zone. Falls back to Default when a zone has none yet.
export type Shape = { variant: string, radius: number, height: number }

local MeteorShapes = {}

MeteorShapes.Default = { { variant = "A", radius = 9, height = 16 } } :: { Shape }

MeteorShapes.Zones = {} :: { [number]: { Shape } }

function MeteorShapes.get(zoneId: number): { Shape }
	return MeteorShapes.Zones[zoneId] or MeteorShapes.Default
end

return MeteorShapes
