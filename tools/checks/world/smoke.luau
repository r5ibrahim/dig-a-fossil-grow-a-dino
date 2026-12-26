-- Runs the real server modules against a small fake Roblox tree (real Vector3/CFrame from lune).
-- Usage: lune run smoke.luau empty|full
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local process = require("@lune/process")

local ROOT = "src/"
local mode = process.args[1] or "empty"
local V3, CF = roblox.Vector3, roblox.CFrame

local now = 0
local threads = {}
local tagged = {}

local function signal()
	local handlers = {}
	return {
		Connect = function(_, fn)
			table.insert(handlers, fn)
			return { Disconnect = function() end }
		end,
		Once = function(_, fn)
			table.insert(handlers, fn)
			return { Disconnect = function() end }
		end,
		Fire = function(_, ...)
			for _, fn in handlers do
				fn(...)
			end
		end,
	}
end

local PARTS = { Part = true, MeshPart = true, WedgePart = true, CornerWedgePart = true, SpawnLocation = true, TrussPart = true }
local ISA = {
	BasePart = PARTS,
	PVInstance = { Model = true, Part = true, MeshPart = true, WedgePart = true, SpawnLocation = true },
	GuiObject = { Frame = true, TextLabel = true, TextButton = true },
}
local SIGNALS = {
	Triggered = true, PlayerAdded = true, PlayerRemoving = true, CharacterAdded = true, CharacterRemoving = true,
	Died = true, OnServerEvent = true, Touched = true, ChildAdded = true, AncestryChanged = true, Destroying = true,
}

local new
local methods = {}

local function children(self)
	return rawget(self, "_children")
end

function methods.IsA(self, class)
	local own = self.ClassName
	return own == class or (ISA[class] ~= nil and ISA[class][own] == true)
end
function methods.GetChildren(self)
	return table.clone(children(self))
end
function methods.GetDescendants(self)
	local out = {}
	local function walk(node)
		for _, child in children(node) do
			table.insert(out, child)
			walk(child)
		end
	end
	walk(self)
	return out
end
function methods.FindFirstChild(self, name, recursive)
	for _, child in children(self) do
		if child.Name == name then
			return child
		end
	end
	if recursive then
		for _, child in children(self) do
			local found = methods.FindFirstChild(child, name, true)
			if found then
				return found
			end
		end
	end
	return nil
end
function methods.WaitForChild(self, name)
	return methods.FindFirstChild(self, name) or error(`WaitForChild: no {name} in {self.Name}`)
end
function methods.FindFirstChildOfClass(self, class)
	for _, child in children(self) do
		if child.ClassName == class then
			return child
		end
	end
	return nil
end
function methods.FindFirstChildWhichIsA(self, class, recursive)
	for _, child in (if recursive then methods.GetDescendants(self) else children(self)) do
		if child:IsA(class) then
			return child
		end
	end
	return nil
end
function methods.ClearAllChildren(self)
	for _, child in table.clone(children(self)) do
		methods.Destroy(child)
	end
end
function methods.GetFullName(self)
	return self.Name
end
function methods.IsDescendantOf(self, other)
	local node = self.Parent
	while node do
		if node == other then
			return true
		end
		node = node.Parent
	end
	return false
end
function methods.Destroy(self)
	self.Parent = nil
	tagged[self] = nil
	for _, child in table.clone(children(self)) do
		methods.Destroy(child)
	end
end
function methods.SetAttribute(self, name, value)
	rawget(self, "_attributes")[name] = value
end
function methods.GetAttribute(self, name)
	return rawget(self, "_attributes")[name]
end
function methods.GetAttributeChangedSignal()
	return signal()
end
function methods.GetPropertyChangedSignal()
	return signal()
end
function methods.AddTag(self, tag)
	tagged[self] = tagged[self] or {}
	tagged[self][tag] = true
end
function methods.RemoveTag(self, tag)
	if tagged[self] then
		tagged[self][tag] = nil
	end
end
function methods.HasTag(self, tag)
	return tagged[self] ~= nil and tagged[self][tag] == true
end
function methods.Clone(self)
	local map = {}
	local function copy(node)
		local twin = new(node.ClassName)
		map[node] = twin
		for key, value in rawget(node, "_props") do
			rawget(twin, "_props")[key] = value
		end
		for key, value in rawget(node, "_attributes") do
			rawget(twin, "_attributes")[key] = value
		end
		if tagged[node] then
			tagged[twin] = table.clone(tagged[node])
		end
		for _, child in children(node) do
			copy(child).Parent = twin
		end
		return twin
	end
	local result = copy(self)
	for _, twin in map do
		for key, value in rawget(twin, "_props") do
			if type(value) == "table" and map[value] then
				rawget(twin, "_props")[key] = map[value]
			end
		end
	end
	return result
end
function methods.GetPivot(self)
	if PARTS[self.ClassName] then
		return self.CFrame * (self.PivotOffset or CF.identity)
	end
	local primary = self.PrimaryPart
	if primary then
		return primary.CFrame * (primary.PivotOffset or CF.identity)
	end
	return rawget(self, "_props").WorldPivot or CF.identity
end
local function partsOf(self)
	local out = {}
	if PARTS[self.ClassName] then
		table.insert(out, self)
	end
	for _, item in methods.GetDescendants(self) do
		if PARTS[item.ClassName] then
			table.insert(out, item)
		end
	end
	return out
end
function methods.PivotTo(self, target)
	local delta = target * methods.GetPivot(self):Inverse()
	for _, part in partsOf(self) do
		part.CFrame = delta * part.CFrame
	end
	if not PARTS[self.ClassName] then
		rawget(self, "_props").WorldPivot = target
	end
end
function methods.GetScale(self)
	return rawget(self, "_props").Scale or 1
end
function methods.ScaleTo(self, scale)
	local factor = scale / methods.GetScale(self)
	local pivot = methods.GetPivot(self)
	for _, part in partsOf(self) do
		local offset = pivot:ToObjectSpace(part.CFrame)
		part.CFrame = pivot * (offset.Rotation + offset.Position * factor)
		part.Size = part.Size * factor
	end
	rawget(self, "_props").Scale = scale
end
function methods.GetBoundingBox(self)
	local lo, hi = V3.new(math.huge, math.huge, math.huge), V3.new(-math.huge, -math.huge, -math.huge)
	for _, part in partsOf(self) do
		local half = part.Size / 2
		for _, x in { -1, 1 } do
			for _, y in { -1, 1 } do
				for _, z in { -1, 1 } do
					local p = part.CFrame:PointToWorldSpace(V3.new(half.X * x, half.Y * y, half.Z * z))
					lo, hi = lo:Min(p), hi:Max(p)
				end
			end
		end
	end
	if lo.X == math.huge then
		return methods.GetPivot(self), V3.zero
	end
	return CF.new((lo + hi) / 2), hi - lo
end
function methods.GetExtentsSize(self)
	local _, size = methods.GetBoundingBox(self)
	return size
end
function methods.GetPlayers(self)
	return table.clone(rawget(self, "_props").players or {})
end
function methods.GetPlayerByUserId(self, id)
	for _, player in methods.GetPlayers(self) do
		if player.UserId == id then
			return player
		end
	end
	return nil
end
for _, name in { "FireClient", "FireAllClients", "Emit", "Play", "Stop", "SetNetworkOwner" } do
	methods[name] = function() end
end

local game = nil
local meta = {
	__index = function(self, key)
		local own = rawget(self, "_props")[key]
		if type(own) == "function" then
			return own
		end
		if methods[key] then
			return methods[key]
		end
		local props = rawget(self, "_props")
		if key == "Parent" then
			return rawget(self, "_parent")
		elseif key == "Position" and PARTS[rawget(self, "ClassName")] then
			return props.CFrame.Position
		end
		local value = props[key]
		if value ~= nil then
			return value
		end
		if SIGNALS[key] then
			props[key] = signal()
			return props[key]
		end
		return methods.FindFirstChild(self, key)
	end,
	__newindex = function(self, key, value)
		local props = rawget(self, "_props")
		if key == "Parent" then
			local old = rawget(self, "_parent")
			if old then
				local list = children(old)
				local at = table.find(list, self)
				if at then
					table.remove(list, at)
				end
			end
			rawset(self, "_parent", value)
			if value then
				table.insert(children(value), self)
			end
		elseif key == "Position" and PARTS[rawget(self, "ClassName")] then
			props.CFrame = props.CFrame.Rotation + value
		else
			props[key] = value
		end
	end,
}

new = function(class)
	local self = { ClassName = class, _children = {}, _attributes = {}, _props = { Name = class }, _parent = nil }
	if PARTS[class] then
		local p = self._props
		p.Size, p.CFrame = V3.new(4, 1, 2), CF.identity
		p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery = false, true, true, true
		p.Transparency, p.CastShadow = 0, true
		p.Material = roblox.Enum.Material.Plastic
		p.Color = roblox.Color3.new(0.6, 0.6, 0.6)
	end
	return setmetatable(self, meta)
end

-- Services -------------------------------------------------------------------
game = new("DataModel")
local services = {}
local function service(name)
	if not services[name] then
		local s = new(name)
		s.Name = name
		s.Parent = game
		services[name] = s
	end
	return services[name]
end
methods.GetService = function(_, name)
	return service(name)
end
local workspace = service("Workspace")
workspace.GetServerTimeNow = function()
	return 1000000 + now
end
service("RunService").IsServer = function()
	return true
end
local collection = service("CollectionService")
collection.AddTag = function(_, item, tag)
	methods.AddTag(item, tag)
end
collection.GetTagged = function(_, tag)
	local out = {}
	for item, tags in tagged do
		if tags[tag] and methods.IsDescendantOf(item, game) then
			table.insert(out, item)
		end
	end
	return out
end

-- Scheduler --------------------------------------------------------------------
local function resume(co, ...)
	local ok, message = coroutine.resume(co, ...)
	if not ok then
		error(`thread failed: {message}\n{debug.traceback(co)}`, 0)
	end
end
local task = {
	spawn = function(fn, ...)
		local co = coroutine.create(fn)
		resume(co, ...)
		return co
	end,
	delay = function(seconds, fn, ...)
		local args = table.pack(...)
		table.insert(threads, {
			at = now + seconds,
			co = coroutine.create(function()
				fn(table.unpack(args, 1, args.n))
			end),
		})
	end,
	wait = function(seconds)
		table.insert(threads, { at = now + (seconds or 1 / 60), co = coroutine.running() })
		return coroutine.yield()
	end,
	defer = function(fn, ...)
		resume(coroutine.create(fn), ...)
	end,
}
local function advance(seconds)
	local target = now + seconds
	while true do
		local best
		for index, t in threads do
			if t.at <= target and (not best or t.at < threads[best].at) then
				best = index
			end
		end
		if not best then
			break
		end
		local t = table.remove(threads, best)
		now = math.max(now, t.at)
		resume(t.co, 0.1)
	end
	now = target
end

-- Modules -----------------------------------------------------------------------
local cache = {}
local random = math.random
local function newRandom()
	return {
		NextNumber = function(_, a, b)
			local r = random()
			return if a then a + (b - a) * r else r
		end,
		NextInteger = function(_, a, b)
			return random(a, b)
		end,
	}
end
local fakeRequire
local function environment(script)
	return {
		script = script,
		game = game,
		workspace = workspace,
		require = fakeRequire,
		Instance = { new = new },
		task = task,
		Random = { new = newRandom },
		os = { clock = function() return now end, time = function() return math.floor(1000000 + now) end },
		Vector3 = V3,
		Vector2 = roblox.Vector2,
		CFrame = CF,
		Color3 = roblox.Color3,
		BrickColor = roblox.BrickColor,
		UDim = roblox.UDim,
		UDim2 = roblox.UDim2,
		Enum = roblox.Enum,
		NumberRange = roblox.NumberRange,
		NumberSequence = roblox.NumberSequence,
		NumberSequenceKeypoint = roblox.NumberSequenceKeypoint,
		ColorSequence = roblox.ColorSequence,
		ColorSequenceKeypoint = roblox.ColorSequenceKeypoint,
		TweenInfo = { new = function() return {} end },
		Font = { new = function() return {} end, fromEnum = function() return {} end },
		warn = function(...) error("warn: " .. table.concat({ ... }, " "), 2) end,
		typeof = function(value)
			if type(value) == "table" and rawget(value, "ClassName") then
				return "Instance"
			end
			return roblox.typeof and roblox.typeof(value) or type(value)
		end,
	}
end
fakeRequire = function(module)
	if cache[module] == nil then
		local path = rawget(module, "_source")
		if not path then
			error(`require of {module.Name} which has no source`)
		end
		cache[module] = luau.load(fs.readFile(path), { debugName = module.Name, environment = environment(module), injectGlobals = true })()
	end
	return cache[module]
end

local function mount(parent, dir)
	for _, entry in fs.readDir(dir) do
		local path = dir .. "/" .. entry
		if fs.isDir(path) then
			local folder = new("Folder")
			folder.Name = entry
			folder.Parent = parent
			mount(folder, path)
		elseif entry:match("%.luau$") then
			local module = new("ModuleScript")
			module.Name = entry:gsub("%.server%.luau$", ""):gsub("%.luau$", "")
			rawset(module, "_source", path)
			module.Parent = parent
		end
	end
end

local shared = new("Folder")
shared.Name = "Shared"
shared.Parent = service("ReplicatedStorage")
mount(shared, ROOT .. "shared")
local server = new("Folder")
server.Name = "Server"
server.Parent = service("ServerScriptService")
mount(server, ROOT .. "server")

local function module(path)
	local node = game
	for _, name in string.split(path, ".") do
		node = if services[name] and node == game then services[name] else assert(methods.FindFirstChild(node, name), path)
	end
	return node
end

-- Fake imported assets ------------------------------------------------------------
local MapData = fakeRequire(module("ServerScriptService.Server.world.MapData"))
local MeteorShapes = fakeRequire(module("ReplicatedStorage.Shared.MeteorShapes"))
local GameConfig = fakeRequire(module("ReplicatedStorage.Shared.GameConfig"))
if mode == "full" then
	local assets = new("Folder")
	assets.Name = "Assets"
	assets.Parent = service("ReplicatedStorage")
	local function fake(name, size)
		if methods.FindFirstChild(assets, name) then
			return
		end
		local model = new("Model")
		model.Name = name
		local part = new("MeshPart")
		part.Name = "Body"
		part.Size = size
		part.CFrame = CF.new(0, size.Y / 2, 0)
		part.PivotOffset = CF.new(0, -size.Y / 2, 0)
		part.Parent = model
		model.PrimaryPart = part
		model.Parent = assets
	end
	for _, area in MapData.Areas do
		for _, place in area.places do
			fake(place.asset, V3.new(8, 8, 8))
		end
	end
	for zoneId in GameConfig.Zones do
		for _, shape in MeteorShapes.get(zoneId) do
			fake(string.format("Meteor_%02d_%s", zoneId, shape.variant), V3.new(shape.radius * 2, shape.height, shape.radius * 2))
		end
	end
	fake("Boss_MeteorFossil", V3.new(29, 29.9, 29))
	fake("IncubatorPedestal", V3.new(6, 3, 6))
	fake("TrainingBoulder", V3.new(8, 8, 8))
end

-- Service stubs ---------------------------------------------------------------------
local serverServices = module("ServerScriptService.Server.services")
local function stub(name, value)
	cache[assert(methods.FindFirstChild(serverServices, name), name)] = value
end
local data = { strength = 1e15, equippedTool = GameConfig.Tools[#GameConfig.Tools].id, stash = {}, dinos = {}, index = {}, penSlots = 8 }
local uid = 0
stub("DataService", {
	get = function() return data end,
	changed = function() end,
	newUid = function()
		uid += 1
		return `uid{uid}`
	end,
})
stub("EconomyService", {
	addStrength = function(_, amount) return amount end,
	addCash = function(_, amount) return amount end,
	trySpend = function() return true end,
})
stub("StatService", {
	setSpeedModifier = function() end,
	setStrengthModifier = function() end,
	cashMultiplier = function() return 1 end,
	strengthMultiplier = function() return 1 end,
	refresh = function() end,
})
stub("PenService", { addDino = function() return true end, isFull = function() return false end, refresh = function() end })

-- Build the world ----------------------------------------------------------------------
local function fail(message)
	error("CHECK FAILED: " .. message, 0)
end
local function check(condition, message)
	if not condition then
		fail(message)
	end
end

local WorldBuilder = fakeRequire(module("ServerScriptService.Server.world.WorldBuilder"))
WorldBuilder.build()
local world = assert(workspace:FindFirstChild("World"), "no World")
local function count(node)
	local parts, all, colliding = 0, 0, 0
	for _, item in node:GetDescendants() do
		all += 1
		if PARTS[item.ClassName] then
			parts += 1
			if item.CanCollide then
				colliding += 1
			end
		end
	end
	return parts, all, colliding
end
local parts, all, colliding = count(world)
print(`[{mode}] world built: {all} instances, {parts} parts, {colliding} colliding`)

for _, name in { "Hub", "Zones", "Plots", "Nodes", "Drops", "Traps", "Dinos", "Mounts", "BossAnchor" } do
	check(world:FindFirstChild(name), "World." .. name)
end
for i = 1, 8 do
	local plot = world.Plots:FindFirstChild(`Plot_{i}`)
	check(plot, `Plot_{i}`)
	for _, name in { "Base", "Spawn", "IncubatorAnchor", "TrainingAnchor", "PenArea", "Sign" } do
		check(plot:FindFirstChild(name), `Plot_{i}.{name}`)
	end
	check(plot.PrimaryPart == plot.Base, "plot primary part")
end
for i = 1, 17 do
	local zone = world.Zones:FindFirstChild(`Zone_{i}`)
	check(zone, `Zone_{i}`)
	for _, name in { "Floor", "SpawnArea", "Entry", "BannerText" } do
		check(zone:FindFirstChild(name), `Zone_{i}.{name}`)
	end
end

-- A floor under every spot a player walks: hub, base middles, lane middle and edges.
local function collidingParts()
	local list = {}
	for _, item in workspace:GetDescendants() do
		if PARTS[item.ClassName] and item.CanCollide then
			table.insert(list, item)
		end
	end
	return list
end
local solid = collidingParts()
local function topAt(x, z, below)
	local best = -math.huge
	for _, part in solid do
		local offset = part.CFrame:PointToObjectSpace(V3.new(x, 0, z))
		local size = part.Size
		-- yaw-only parts: the object-space footprint test ignores height
		if part.Shape ~= roblox.Enum.PartType.Cylinder and math.abs(offset.X) <= size.X / 2 + 1e-4 and math.abs(offset.Z) <= size.Z / 2 + 1e-4 then
			local top = part.Position.Y + size.Y / 2
			if top <= below and top > best then
				best = top
			end
		end
	end
	return best
end
local holes, lowest, highest = 0, math.huge, -math.huge
local function floorCheck(x, z)
	local top = topAt(x, z, 1.5)
	if top == -math.huge then
		holes += 1
		return
	end
	lowest, highest = math.min(lowest, top), math.max(highest, top)
end
for x = -126, 126, 6 do
	for z = 2, 246, 6 do
		floorCheck(x, z)
	end
end
for x = -56, 56, 4 do
	for z = -2174, -2, 4 do
		floorCheck(x, z)
	end
end
print(`[{mode}] floor samples: {holes} holes, walk height {lowest} to {highest}`)
check(holes == 0, "floor holes")

-- Barriers: every step along the edges meets an invisible wall.
local barriers = assert(world.Hub:FindFirstChild("Barriers"), "no barriers")
local function walled(x, z)
	for _, part in barriers:GetChildren() do
		local offset = part.CFrame:PointToObjectSpace(V3.new(x, 5, z))
		local size = part.Size
		if math.abs(offset.X) <= size.X / 2 and math.abs(offset.Z) <= size.Z / 2 and part.Position.Y + size.Y / 2 > 50 then
			return true
		end
	end
	return false
end
local farEnd = GameConfig.zoneCenterZ(17) - 60
local gaps = {}
local function need(x, z, label)
	if not walled(x, z) then
		gaps[label] = (gaps[label] or 0) + 1
	end
end
for z = 1, 249, 2 do
	need(-129, z, "hub left")
	need(129, z, "hub right")
end
for x = -127, 127, 2 do
	need(x, 251, "hub back")
	if math.abs(x) > 61 then
		need(x, -1, "hub front")
	end
end
for z = math.floor(farEnd) + 1, -1, 2 do
	need(-61, z, "lane left")
	need(61, z, "lane right")
end
for x = -59, 59, 2 do
	need(x, farEnd - 1, "far end")
end
local gapText = {}
for label, n in gaps do
	table.insert(gapText, `{label} x{n}`)
end
print(`[{mode}] barrier gaps: {if #gapText == 0 then "none" else table.concat(gapText, ", ")}`)
check(#gapText == 0, "barrier gaps")

-- Walking: a flood fill from the spawn over hub, bases and the start of the lane, 1 stud grid.
do
	local MINX, MAXX, MINZ, MAXZ, R = -132, 132, -2180, 252, 1.5
	local cols, rows = MAXX - MINX + 1, MAXZ - MINZ + 1
	local blockedCells = {}
	local function footprint(part)
		local axes = { part.CFrame.XVector, part.CFrame.YVector, part.CFrame.ZVector }
		local sizes = { part.Size.X, part.Size.Y, part.Size.Z }
		local up = 1
		for i = 2, 3 do
			if math.abs(axes[i].Y) > math.abs(axes[up].Y) then
				up = i
			end
		end
		local flat = {}
		for i = 1, 3 do
			if i ~= up then
				table.insert(flat, { axis = axes[i], half = sizes[i] / 2 })
			end
		end
		return flat, part.Position.Y + sizes[up] / 2, part.Position.Y - sizes[up] / 2
	end
	for _, part in collidingParts() do
		local flat, top, bottom = footprint(part)
		if top <= 1.5 or bottom > 4.5 then
			continue
		end
		local c = part.Position
		local reach = flat[1].half + flat[2].half + R
		for x = math.max(MINX, math.floor(c.X - reach)), math.min(MAXX, math.ceil(c.X + reach)) do
			for z = math.max(MINZ, math.floor(c.Z - reach)), math.min(MAXZ, math.ceil(c.Z + reach)) do
				local d = V3.new(x - c.X, 0, z - c.Z)
				local a, b = flat[1], flat[2]
				local u = math.max(math.abs(d:Dot(a.axis.Unit)) - a.half, 0)
				local v = math.max(math.abs(d:Dot(b.axis.Unit)) - b.half, 0)
				if u * u + v * v < R * R then
					blockedCells[(z - MINZ) * cols + (x - MINX)] = true
				end
			end
		end
	end
	local start = GameConfig.World.spawn
	local seen, queue = {}, {}
	local function push(x, z)
		if x < MINX or x > MAXX or z < MINZ or z > MAXZ then
			return
		end
		local key = (z - MINZ) * cols + (x - MINX)
		if not seen[key] and not blockedCells[key] then
			seen[key] = true
			table.insert(queue, { x, z })
		end
	end
	push(math.round(start.X), math.round(start.Z))
	local at = 1
	while queue[at] do
		local x, z = queue[at][1], queue[at][2]
		at += 1
		push(x + 1, z)
		push(x - 1, z)
		push(x, z + 1)
		push(x, z - 1)
	end
	local missed, total = {}, 0
	local function reach(label, position, within)
		total += 1
		for dx = -within, within do
			for dz = -within, within do
				if dx * dx + dz * dz <= within * within then
					local x, z = math.round(position.X) + dx, math.round(position.Z) + dz
					if seen[(z - MINZ) * cols + (x - MINX)] then
						return
					end
				end
			end
		end
		table.insert(missed, label)
	end
	local prompts = 0
	for _, item in world.Hub:GetDescendants() do
		if item.ClassName == "ProximityPrompt" then
			prompts += 1
			reach(`hub prompt {item:GetAttribute("Menu")}`, item.Parent.Position, 8)
		end
	end
	for i = 1, 8 do
		local plot = world.Plots[`Plot_{i}`]
		reach(`plot {i} spawn`, plot.Spawn.Position, 1)
		reach(`plot {i} incubator`, plot.IncubatorAnchor.Position, 9)
		reach(`plot {i} training`, plot.TrainingAnchor.Position, 9)
		reach(`plot {i} pen`, plot.PenArea.Position, 3)
	end
	reach("zone 1 entry", world.Zones.Zone_1.Entry.Position, 1)
	for i = 2, 17 do
		reach(`zone {i} entry`, world.Zones[`Zone_{i}`].Entry.Position, 1)
	end
	print(`[{mode}] walking from spawn: {total - #missed}/{total} places reachable, {prompts} hub prompts{if #missed > 0 then " - MISSED " .. table.concat(missed, ", ") else ""}`)
	check(#missed == 0, "unreachable places")
end

-- Services ----------------------------------------------------------------------------
local players = service("Players")
local function makePlayer(userId, position)
	local player = new("Player")
	player.Name, player.DisplayName, player.UserId = `P{userId}`, `P{userId}`, userId
	player:SetAttribute("EquippedSlot", 1)
	local character = new("Model")
	character.Name = player.Name
	local root = new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = V3.new(2, 2, 1)
	root.CFrame = CF.new(position)
	root.Parent = character
	character.PrimaryPart = root
	local head = new("Part")
	head.Name = "Head"
	head.CFrame = CF.new(position + V3.new(0, 2, 0))
	head.Parent = character
	local humanoid = new("Humanoid")
	humanoid.Health, humanoid.WalkSpeed = 100, 16
	humanoid.Parent = character
	character.Parent = workspace
	player.Character = character
	player.Parent = players
	players.players = players.players or {}
	table.insert(players.players, player)
	return player, root, character
end

local Carry = fakeRequire(module("ServerScriptService.Server.services.CarryService"))
local Traps = fakeRequire(module("ServerScriptService.Server.services.CombatTrapService"))
local Digging = fakeRequire(module("ServerScriptService.Server.services.DiggingService"))
local Boss = fakeRequire(module("ServerScriptService.Server.services.MeteorBossService"))
Carry.init()
Traps.init()
Digging.init()
if Boss.init then
	Boss.init()
end
local player, root, character = makePlayer(1, V3.new(0, 3, 44))
if Traps.onPlayerReady then
	Traps.onPlayerReady(player)
end
if Carry.onPlayerReady then
	Carry.onPlayerReady(player)
end
Carry.start()
Traps.start()
Digging.start()
advance(1)

local Remotes = fakeRequire(module("ReplicatedStorage.Shared.Remotes"))
local function fire(name, ...)
	Remotes.event(name).OnServerEvent:Fire(player, ...)
end
local function meteors(zone)
	local list = {}
	for _, node in collection:GetTagged("DigNode") do
		if node:GetAttribute("ZoneId") == zone and node:GetAttribute("NodeId") ~= "BOSS" then
			table.insert(list, node)
		end
	end
	return list
end
local perZone = {}
for zone = 1, 17 do
	local list = meteors(zone)
	table.insert(perZone, #list)
	for _, node in list do
		local collision = assert(node:FindFirstChild("Collision"), "no Collision cylinder")
		check(collision.CanCollide and collision.Transparency == 1, "collision cylinder")
		for _, part in node:GetDescendants() do
			check(not PARTS[part.ClassName] or part == collision or not part.CanCollide, "a mesh collides")
		end
		local radius, height = node:GetAttribute("Radius"), node:GetAttribute("Height")
		check(radius and height and node:GetAttribute("Variant"), "Variant/Radius/Height")
		check(math.abs(node:GetPivot().Position.Y) < 1e-3, `pivot off the ground: {node:GetPivot().Position.Y}`)
		check(math.abs(node:GetPivot().Position.X) + radius <= 52.001, "beyond x 52")
		local look = node:GetPivot().LookVector
		if mode == "full" then
			-- models face -Z; a front towards +Z is within 40 degrees of it
			check(look.Z >= math.cos(math.rad(40.01)), `meteor faces away: {look}`)
		end
	end
end
print(`[{mode}] meteors per stage: {table.concat(perZone, " ")}`)
local wp, wa, wc = count(world)
print(`[{mode}] world with meteors: {wa} instances, {wp} parts, {wc} colliding`)

-- Dig one meteor in zone 1, standing just within reach on the trail side.
local function place(position)
	root.CFrame = CF.new(position)
end
local function digOut(zone)
	local node = meteors(zone)[1]
	local at, radius = node:GetPivot().Position, node:GetAttribute("Radius")
	local towards = V3.new(if at.X > 0 then -1 else 1, 0, 0)
	place(at + towards * (radius + 2) + V3.new(0, 3, 0))
	local id = node:GetAttribute("NodeId")
	local swings = 0
	while node.Parent and swings < 2000 do
		fire("SwingTool", id)
		advance(1)
		swings += 1
	end
	check(not node.Parent, `meteor in zone {zone} did not break`)
	return at, radius, swings
end

local at, radius, swings = digOut(1)
check(Carry.getItem(player), "digger got no loot")
print(`[{mode}] dig zone 1: broke after {swings} swings, loot carried`)
-- Carry it home: walk back at walk speed until over the Safe Line.
local stashBefore = #data.stash
while root.Position.Z <= 0 and Carry.getItem(player) do
	local p = root.Position
	place(V3.new(p.X * 0.9, 3, math.min(p.Z + 1.5, 2)))
	advance(0.1)
end
check(#data.stash == stashBefore + 1, "loot was not secured at the Safe Line")
print(`[{mode}] carried home: secured`)

-- A second dig while already carrying drops the loot beside the meteor, where it can be grabbed.
digOut(1)
local held = Carry.getItem(player)
check(held, "no loot the second time")
Carry.drop(player) -- dropped where the player stands, just outside where the meteor was
local function dropsNow()
	return world.Drops:GetChildren()
end
local function insideSomething(position, except)
	for _, node in collection:GetTagged("DigNode") do
		local p = node:GetPivot().Position
		local d = V3.new(position.X - p.X, 0, position.Z - p.Z).Magnitude
		if d < node:GetAttribute("Radius") + 1.4 then
			return true
		end
	end
	return false
end
local function checkDrop(model, label)
	local p = model:GetPivot().Position
	check(math.abs(p.Y) < 1e-3 and math.abs(p.X) <= 52.001 and p.Z <= -4 + 1e-3 and p.Z >= farEnd + 4 - 1e-3, `{label}: drop outside the lane {p}`)
	check(not insideSomething(p), `{label}: drop inside a meteor {p}`)
end
check(#dropsNow() == 1, "no drop in the world")
checkDrop(dropsNow()[1], "drop key")
-- Drops pushed out of meteors: try dropping in the middle of every zone 1 meteor, and outside the walls.
local tried = 0
local worst = 0
local targets = {}
for _, node in meteors(1) do
	table.insert(targets, node:GetPivot().Position)
end
table.insert(targets, V3.new(300, 0, -60))
table.insert(targets, V3.new(-300, 0, -5000))
table.insert(targets, V3.new(0, 0, 80))
table.insert(targets, V3.new(34, 0, -56))
for _, target in targets do
	local before = {}
	for _, d in dropsNow() do
		before[d] = true
	end
	Carry.spawnDrop(GameConfig.makeLoot(`t{tried}`, "Fossil", 1, "Normal", "Normal"), target)
	for _, d in dropsNow() do
		if not before[d] then
			tried += 1
			checkDrop(d, "spawnDrop")
			if math.abs(target.X) < 52 and target.Z < -4 and target.Z > farEnd + 4 then
				local p = d:GetPivot().Position
				worst = math.max(worst, V3.new(p.X - target.X, 0, p.Z - target.Z).Magnitude)
			end
		end
	end
end
print(`[{mode}] {tried} loot drops all on free ground in the lane; furthest pushed {string.format("%.1f", worst)}`)

-- Traps: at the very edge of the lane, past the wall, and too far.
data.stash = {}
local function trapAt(x, z)
	for _, t in world.Traps:GetChildren() do
		t:Destroy()
	end
	place(V3.new(x, 3, z))
	advance(10)
	fire("EquipSlot", 3)
	fire("PlaceTrap", "Bear")
	local t = world.Traps:GetChildren()[1]
	local p = t and t:GetPivot().Position
	advance(200)
	return p
end
local edge = trapAt(59, -10)
check(edge and edge.X <= 60 - GameConfig.Traps.radius + 1e-3, `trap at the wall not clamped: {edge}`)
check(trapAt(0, 10) == nil, "trap placed inside the hub")
print(`[{mode}] trap at x 59 placed at x {edge.X}; none inside the hub`)
fire("EquipSlot", 1)

-- Deep stage dig, the last one.
data.stash = {}
if Carry.getItem(player) then
	Carry.drop(player)
end
local _, _, deep = digOut(17)
print(`[{mode}] dig zone 17: broke after {deep} swings`)
if Carry.getItem(player) then
	Carry.drop(player)
end

-- Boss: let it arrive, measure its room, hit it from the surface.
place(V3.new(0, 3, 44))
Boss.start()
local bossNode
for _ = 1, 4000 do
	advance(1)
	for _, node in collection:GetTagged("DigNode") do
		if node:GetAttribute("NodeId") == "BOSS" then
			bossNode = node
		end
	end
	if bossNode then
		break
	end
end
check(bossNode, "boss never arrived")
local b, br = bossNode:GetPivot().Position, bossNode:GetAttribute("Radius")
local free = math.max((b.X - br) + 60, 60 - (b.X + br))
print(`[{mode}] boss at x {string.format("%.1f", b.X)} z {string.format("%.1f", b.Z)}, radius {br}, height {bossNode:GetAttribute("Height")}, {string.format("%.1f", free)} free to the wider wall, look z {string.format("%.2f", bossNode:GetPivot().LookVector.Z)}`)
check(free >= 12, "boss blocks the lane")
for _, node in meteors(1) do
	local p = node:GetPivot().Position
	check(V3.new(p.X - b.X, 0, p.Z - b.Z).Magnitude >= br + node:GetAttribute("Radius") + 4.99, "meteor inside the boss's ground")
end
local hp = bossNode:GetAttribute("Hp")
local side = V3.new(if b.X > 0 then -1 else 1, 0, 0)
place(b + side * (br + 11 + 3) + V3.new(0, 3, 0))
advance(1)
fire("SwingTool", "BOSS")
advance(1)
check(bossNode:GetAttribute("Hp") == hp, "boss hit from out of range")
place(b + side * (br + 8) + V3.new(0, 3, 0))
advance(1)
fire("SwingTool", "BOSS")
advance(1)
check(bossNode:GetAttribute("Hp") < hp, "boss not hit at 8 studs from its surface")
print(`[{mode}] boss: hit at 8 from the surface, not at 14`)
advance(400)
local after = #meteors(1)
print(`[{mode}] after the boss left, zone 1 has {after} meteors`)
check(after == 16, "zone 1 did not refill after the boss")
print(`[{mode}] ALL CHECKS PASSED`)
