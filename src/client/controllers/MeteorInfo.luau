--!strict
-- What the client knows about each meteor (DigNode model): size, colours, parts and surface. MeteorVfx,
-- MeteorCracks and ToolVfx all read it. Entries stay a moment after the model goes, for the break effects.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local RarityLook = require(Shared:WaitForChild("RarityLook"))

local TAG = "DigNode"
local BOSS = "BOSS"
local KEEP_SECONDS = 3

export type Info = {
	model: Model,
	id: string,
	mutation: string,
	zone: number,
	look: RarityLook.Meteor,
	base: Vector3, -- ground centre
	radius: number,
	height: number,
	parts: { BasePart }, -- the visible, non-colliding parts: safe to shake
	palette: { Color3 }, -- for chips and debris
	version: number, -- goes up whenever the parts are read again
	ready: boolean,
	dirty: boolean,
	removed: boolean,
	connections: { RBXScriptConnection },
}
type Listener = { added: (Info) -> (), removed: (Info) -> () }

local MeteorInfo = {}
local byModel: { [Instance]: Info } = {}
local byId: { [string]: Info } = {}
local listeners: { Listener } = {}
local started = false

local function textured(part: BasePart): boolean
	return (part:IsA("MeshPart") and part.TextureID ~= "") or part:FindFirstChildWhichIsA("SurfaceAppearance") ~= nil
end

local function palette(info: Info): { Color3 }
	local look = info.look
	if look.rank > 1 then
		return { look.body, look.bodyDark, look.body, look.glow }
	end
	local colors: { Color3 } = {}
	for _, part in info.parts do
		-- A textured mesh is plain grey underneath, so its own colour says nothing.
		if not textured(part) and part.Material ~= Enum.Material.Neon and #colors < 4 then
			if not table.find(colors, part.Color) then
				table.insert(colors, part.Color)
			end
		end
	end
	if #colors == 0 then
		colors = { look.body, look.bodyDark, look.body:Lerp(look.ground, 0.4) }
	end
	table.insert(colors, look.glow)
	return colors
end

local function number(model: Model, name: string): number?
	local value = model:GetAttribute(name)
	return if type(value) == "number" and value > 0 and value < 1000 then value else nil
end

local function read(info: Info)
	local model = info.model
	local parts: { BasePart } = {}
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	local seen = false
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") and item.Transparency < 1 then
			seen = true
			if not item.CanCollide then
				table.insert(parts, item)
			end
			local half, frame = item.Size / 2, item.CFrame
			local extent = frame.RightVector:Abs() * half.X
				+ frame.UpVector:Abs() * half.Y
				+ frame.LookVector:Abs() * half.Z
			low = low:Min(frame.Position - extent)
			high = high:Max(frame.Position + extent)
		end
	end
	if not seen then
		return -- still streaming in
	end
	info.parts = parts
	info.base = model:GetPivot().Position
	info.radius = number(model, "Radius") or math.clamp(math.min(high.X - low.X, high.Z - low.Z) / 2, 1, 20)
	info.height = number(model, "Height") or math.clamp(high.Y - info.base.Y, 1, 40)
	info.palette = palette(info)
	info.version += 1
	info.ready = true
	info.dirty = false
end

-- Reads the parts again if they have changed. False while there is nothing to draw on.
function MeteorInfo.refresh(info: Info): boolean
	if not info.removed and (info.dirty or not info.ready) and info.model:IsDescendantOf(Workspace) then
		read(info)
	end
	return info.ready
end

local function add(instance: Instance)
	if byModel[instance] or not instance:IsA("Model") then
		return
	end
	local id = instance:GetAttribute("NodeId")
	local key = if type(id) == "string" then id else instance.Name
	local mutation = instance:GetAttribute("Mutation")
	local zone = instance:GetAttribute("ZoneId")
	local mutationId = if type(mutation) == "string" then mutation else "Normal"
	local zoneId = if type(zone) == "number" then zone else 1
	local info: Info = {
		model = instance,
		id = key,
		mutation = mutationId,
		zone = zoneId,
		look = RarityLook.meteor(mutationId, zoneId),
		base = instance:GetPivot().Position,
		radius = 5,
		height = 8,
		parts = {},
		palette = {},
		version = 0,
		ready = false,
		dirty = true,
		removed = false,
		connections = {},
	}
	local function changed()
		info.dirty = true
	end
	table.insert(info.connections, instance.DescendantAdded:Connect(changed))
	table.insert(info.connections, instance.DescendantRemoving:Connect(changed))
	byModel[instance] = info
	byId[key] = info
	MeteorInfo.refresh(info)
	for _, listener in listeners do
		task.spawn(listener.added, info)
	end
end

local function remove(instance: Instance)
	local info = byModel[instance]
	if not info then
		return
	end
	byModel[instance] = nil
	info.removed = true
	for _, connection in info.connections do
		connection:Disconnect()
	end
	table.clear(info.connections)
	for _, listener in listeners do
		task.spawn(listener.removed, info)
	end
	task.delay(if info.id == BOSS then 1 else KEEP_SECONDS, function()
		if byId[info.id] == info then
			byId[info.id] = nil
		end
		table.clear(info.parts)
	end)
end

local function start()
	if started then
		return
	end
	started = true
	CollectionService:GetInstanceAddedSignal(TAG):Connect(add)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(remove)
	for _, instance in CollectionService:GetTagged(TAG) do
		add(instance)
	end
end

function MeteorInfo.observe(added: (Info) -> (), removed: (Info) -> ())
	start()
	table.insert(listeners, { added = added, removed = removed })
	for _, info in byModel do
		task.spawn(added, info)
	end
end

function MeteorInfo.get(id: string): Info?
	start()
	return byId[id]
end

function MeteorInfo.all(): { [Instance]: Info }
	start()
	return byModel
end

-- The point and outward normal of the rock in `direction` from its middle. Casts against the real mesh
-- when it can, and otherwise uses the ellipsoid that Radius and Height describe.
function MeteorInfo.surface(info: Info, direction: Vector3): (Vector3, Vector3)
	local d = if direction.Magnitude > 0.01 then direction.Unit else Vector3.yAxis
	local half = math.max(info.height / 2, 0.5)
	local radius = math.max(info.radius, 0.5)
	local center = info.base + Vector3.new(0, half, 0)
	local reach = 1 / math.sqrt((d.X / radius) ^ 2 + (d.Y / half) ^ 2 + (d.Z / radius) ^ 2)
	local offset = d * reach
	local point = center + offset
	local normal = Vector3.new(offset.X / radius ^ 2, offset.Y / half ^ 2, offset.Z / radius ^ 2).Unit
	if info.removed or #info.parts == 0 then
		return point, normal
	end
	-- The parts are not queryable; they are made so only for the length of this cast.
	local before: { [BasePart]: boolean } = {}
	for _, part in info.parts do
		before[part] = part.CanQuery
		part.CanQuery = true
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = info.parts :: { any }
	local origin = center + d * math.max(radius, half) * 2.5
	local hit = Workspace:Raycast(origin, center - origin, params)
	for part, value in before do
		part.CanQuery = value
	end
	if hit and (hit.Position - point).Magnitude < radius * 0.7 then
		return hit.Position, hit.Normal
	end
	return point, normal
end

return MeteorInfo
