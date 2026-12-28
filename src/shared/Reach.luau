--!strict
-- How far a swing has to reach. Meteors and the boss are upright cylinders, so what counts is the
-- distance along the ground from the player to their surface. The client and the server both use this.
local Reach = {}

-- Studs the server forgives for the time a swing takes to arrive.
Reach.SERVER_GRACE = 3

-- `axis` is any point on the cylinder's upright axis.
function Reach.surface(from: Vector3, axis: Vector3, radius: number): number
	local dx, dz = from.X - axis.X, from.Z - axis.Z
	return math.max(0, math.sqrt(dx * dx + dz * dz) - radius)
end

-- The distance to a tagged meteor model, from its Radius attribute and ground-centre pivot.
function Reach.toModel(from: Vector3, model: Model): number
	local radius = model:GetAttribute("Radius")
	return Reach.surface(from, model:GetPivot().Position, if type(radius) == "number" then radius else 0)
end

return Reach
