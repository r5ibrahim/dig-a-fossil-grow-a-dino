--!strict
-- Written by tools/blender/style/manifest.py from the Blender exports. Do not edit by hand.
-- Positions are in each area's own space: hub = world, base = plot slot, stages = zone centre. rot is degrees about Y.
export type Solid = { pos: Vector3, size: Vector3, rot: number }
export type Place = { asset: string, pos: Vector3, rot: number, scale: number }
export type Area = { places: { Place }, solids: { Solid }, trail: { Vector3 } }

local MapData = {}

MapData.Areas = {} :: { [string]: Area }

-- Collision that moves with every placed copy of an asset.
MapData.Solids = {} :: { [string]: { Solid } }

return MapData
