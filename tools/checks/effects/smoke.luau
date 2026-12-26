-- Runtime smoke test of the effect controllers against a small fake of the Roblox client.
-- It proves the code runs, stays inside budgets and cleans up. It does not prove how anything looks.
-- Run from the project root: lune run <this file>
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local roblox = require("@lune/roblox")

local V, CF, C3, Enum = roblox.Vector3, roblox.CFrame, roblox.Color3, roblox.Enum
local db = roblox.getReflectionDatabase()

local errors: { string } = {}
local function fail(message: string)
	table.insert(errors, message)
end

-- Scheduler -------------------------------------------------------------------
local clock = 1000
local timers: { { at: number, thread: thread, args: { any } } } = {}
local function resume(thread: thread, ...)
	local ok, message = coroutine.resume(thread, ...)
	if not ok then
		fail(`{message}\n{debug.traceback(thread)}`)
	end
end
local task = {
	spawn = function(f: any, ...)
		local thread = if type(f) == "thread" then f else coroutine.create(f)
		resume(thread, ...)
		return thread
	end,
	delay = function(seconds: number, f: any, ...)
		table.insert(timers, { at = clock + seconds, thread = coroutine.create(f), args = { ... } })
	end,
	defer = function(f: any, ...)
		table.insert(timers, { at = clock, thread = coroutine.create(f), args = { ... } })
	end,
	wait = function(seconds: number?)
		table.insert(timers, { at = clock + (seconds or 0.016), thread = coroutine.running(), args = { seconds or 0.016 } })
		return coroutine.yield()
	end,
}

-- Signals ---------------------------------------------------------------------
local liveConnections = 0
local function signal()
	local list: { any } = {}
	local self = {}
	function self.Connect(_, f)
		local connection = { f = f, on = true }
		liveConnections += 1
		table.insert(list, connection)
		function connection.Disconnect(c)
			if c.on then
				c.on = false
				liveConnections -= 1
				table.remove(list, table.find(list, c))
			end
		end
		return connection
	end
	function self.fire(...)
		for _, connection in table.clone(list) do
			if connection.on then
				task.spawn(connection.f, ...)
			end
		end
	end
	return self
end

-- Instances -------------------------------------------------------------------
local function isA(class: string, wanted: string): boolean
	local current: string? = class
	while current do
		if current == wanted then
			return true
		end
		local info = db:GetClass(current)
		current = if info then info.Superclass else nil
	end
	return false
end
local function hasProperty(class: string, name: string): boolean
	local current: string? = class
	while current do
		local info = db:GetClass(current)
		if not info then
			return false
		end
		if info.Properties[name] then
			return true
		end
		current = info.Superclass
	end
	return false
end

local methods = {}
local meta = {}
local workspaceRoot: any
local tags: { [string]: { [any]: boolean } } = {}
local tagAdded: { [string]: any } = {}
local tagRemoved: { [string]: any } = {}
local emitted = 0
local created: { [string]: number } = {}

local function raw(self)
	return rawget(self, "_")
end
local function inGame(self): boolean
	local current = self
	while current do
		if current == workspaceRoot then
			return true
		end
		current = raw(current).parent
	end
	return false
end
local function subtree(self, list)
	table.insert(list, self)
	for _, child in raw(self).children do
		subtree(child, list)
	end
	return list
end

local function setParent(self, parent)
	local data = raw(self)
	local old = data.parent
	if old == parent then
		return
	end
	if data.destroyed and parent then
		fail(`parented a destroyed {data.class}\n{debug.traceback()}`)
	end
	local was = inGame(self)
	local all = subtree(self, {})
	if old then
		local ancestor = old
		while ancestor do
			local removing = raw(ancestor).signals.DescendantRemoving
			if removing then
				for _, item in all do
					removing.fire(item)
				end
			end
			ancestor = raw(ancestor).parent
		end
		table.remove(raw(old).children, table.find(raw(old).children, self))
	end
	data.parent = parent
	if parent then
		table.insert(raw(parent).children, self)
	end
	local is = inGame(self)
	if was ~= is then
		for tag, set in tags do
			for _, item in all do
				if set[item] then
					local event = if is then tagAdded[tag] else tagRemoved[tag]
					if event then
						event.fire(item)
					end
				end
			end
		end
	end
	local ancestor = parent
	while ancestor do
		local added = raw(ancestor).signals.DescendantAdded
		if added then
			for _, item in all do
				added.fire(item)
			end
		end
		ancestor = raw(ancestor).parent
	end
end

local function attachmentWorld(self): any
	local data = raw(self)
	local parent = data.parent
	local frame = data.props.CFrame or CF.identity
	if parent and isA(raw(parent).class, "BasePart") then
		return raw(parent).props.CFrame * frame
	end
	return frame
end

meta.__index = function(self, key)
	local data = raw(self)
	if key == "Parent" then
		return data.parent
	elseif key == "ClassName" then
		return data.class
	end
	if methods[key] then
		return methods[key]
	end
	if data.class == "Attachment" then
		if key == "WorldCFrame" then
			return attachmentWorld(self)
		elseif key == "WorldPosition" then
			return attachmentWorld(self).Position
		end
	end
	if key == "Position" and isA(data.class, "BasePart") then
		return data.props.CFrame.Position
	end
	if data.props[key] ~= nil then
		return data.props[key]
	end
	if key == "DescendantAdded" or key == "DescendantRemoving" or key == "AncestryChanged" then
		data.signals[key] = data.signals[key] or signal()
		return data.signals[key]
	end
	if hasProperty(data.class, key) then
		return nil
	end
	for _, child in data.children do
		if raw(child).props.Name == key then
			return child
		end
	end
	error(`{key} is not a member of {data.class} "{data.props.Name}"`, 2)
end

meta.__newindex = function(self, key, value)
	local data = raw(self)
	if key == "Parent" then
		setParent(self, value)
		return
	end
	if data.class == "Attachment" and (key == "WorldPosition" or key == "WorldCFrame") then
		local parent = data.parent
		local base = if parent and isA(raw(parent).class, "BasePart") then raw(parent).props.CFrame else CF.identity
		local world = if key == "WorldPosition" then CF.new(value) else value
		data.props.CFrame = base:ToObjectSpace(world)
		return
	end
	if key == "Position" and isA(data.class, "BasePart") then
		data.props.CFrame = data.props.CFrame.Rotation + value
		return
	end
	if data.class == "Attachment" and key == "Position" then
		data.props.CFrame = CF.new(value)
		return
	end
	if not hasProperty(data.class, key) then
		error(`cannot set unknown property {data.class}.{key}`, 2)
	end
	if type(value) == "number" and value ~= value then
		error(`NaN written to {data.class}.{key}`, 2)
	end
	local previous = data.props[key]
	if previous ~= nil and value ~= nil and typeof(previous) ~= typeof(value) then
		error(`{data.class}.{key} given {typeof(value)}, wants {typeof(previous)}`, 2)
	end
	data.props[key] = value
end

local grey = C3.fromRGB(163, 162, 165)
local function newInstance(class: string): any
	assert(db:GetClass(class), "unknown class " .. class)
	local props: { [string]: any } = { Name = class }
	if isA(class, "BasePart") then
		props.CFrame, props.Size, props.Transparency = CF.identity, V.new(4, 1, 2), 0
		props.CanCollide, props.CanQuery, props.CanTouch, props.Anchored = true, true, true, false
		props.Color, props.Material, props.CastShadow = grey, Enum.Material.Plastic, true
		props.PivotOffset = CF.identity
		if class == "MeshPart" then
			props.TextureID = ""
		end
	elseif class == "ParticleEmitter" then
		props.Rate, props.Enabled, props.Size = 20, true, roblox.NumberSequence.new(1)
	elseif class == "Beam" or class == "Trail" or class == "PointLight" then
		props.Enabled = true
		if class == "PointLight" then
			props.Shadows = false
		end
	elseif class == "Attachment" then
		props.CFrame = CF.identity
	elseif class == "Humanoid" then
		props.Health = 100
	end
	created[class] = (created[class] or 0) + 1
	return setmetatable({ _ = { class = class, props = props, children = {}, attributes = {}, signals = {}, changed = {} } }, meta)
end

function methods.IsA(self, class)
	return isA(raw(self).class, class)
end
function methods.GetChildren(self)
	return table.clone(raw(self).children)
end
function methods.GetDescendants(self)
	local list = subtree(self, {})
	table.remove(list, 1)
	return list
end
function methods.FindFirstChild(self, name, recursive)
	for _, child in if recursive then methods.GetDescendants(self) else raw(self).children do
		if raw(child).props.Name == name then
			return child
		end
	end
	return nil
end
function methods.WaitForChild(self, name)
	return (assert(methods.FindFirstChild(self, name), "WaitForChild would hang: " .. name))
end
function methods.FindFirstChildWhichIsA(self, class)
	for _, child in raw(self).children do
		if isA(raw(child).class, class) then
			return child
		end
	end
	return nil
end
methods.FindFirstChildOfClass = methods.FindFirstChildWhichIsA
function methods.IsDescendantOf(self, other)
	local current = raw(self).parent
	while current do
		if current == other then
			return true
		end
		current = raw(current).parent
	end
	return other == "game" and inGame(self)
end
function methods.Destroy(self)
	setParent(self, nil)
	for _, item in subtree(self, {}) do
		raw(item).destroyed = true
		for _, set in tags do
			set[item] = nil
		end
	end
end
function methods.ClearAllChildren(self)
	for _, child in methods.GetChildren(self) do
		methods.Destroy(child)
	end
end
function methods.Clone(self)
	local data = raw(self)
	local copy = newInstance(data.class)
	raw(copy).props = table.clone(data.props)
	raw(copy).attributes = table.clone(data.attributes)
	local map = {}
	for _, child in data.children do
		local item = methods.Clone(child)
		map[child] = item
		setParent(item, copy)
	end
	if data.props.PrimaryPart then
		raw(copy).props.PrimaryPart = map[data.props.PrimaryPart]
	end
	return copy
end
function methods.GetAttribute(self, name)
	return raw(self).attributes[name]
end
function methods.SetAttribute(self, name, value)
	local data = raw(self)
	if data.attributes[name] ~= value then
		data.attributes[name] = value
		if data.changed[name] then
			data.changed[name].fire()
		end
	end
end
function methods.GetAttributeChangedSignal(self, name)
	local data = raw(self)
	data.changed[name] = data.changed[name] or signal()
	return data.changed[name]
end
function methods.GetPivot(self)
	local data = raw(self)
	if isA(data.class, "BasePart") then
		return data.props.CFrame * data.props.PivotOffset
	end
	local primary = data.props.PrimaryPart
	return if primary then methods.GetPivot(primary) else CF.identity
end
function methods.PivotTo(self, frame)
	local move = frame * methods.GetPivot(self):Inverse()
	for _, item in subtree(self, {}) do
		if isA(raw(item).class, "BasePart") then
			raw(item).props.CFrame = move * raw(item).props.CFrame
		end
	end
end
local function bounds(self)
	local low, high = V.one * 1e9, V.one * -1e9
	for _, item in subtree(self, {}) do
		if isA(raw(item).class, "BasePart") then
			local props = raw(item).props
			local half, frame = props.Size / 2, props.CFrame
			local extent = frame.RightVector:Abs() * half.X + frame.UpVector:Abs() * half.Y + frame.LookVector:Abs() * half.Z
			low = low:Min(frame.Position - extent)
			high = high:Max(frame.Position + extent)
		end
	end
	return low, high
end
function methods.GetExtentsSize(self)
	local low, high = bounds(self)
	return high - low
end
function methods.GetBoundingBox(self)
	local low, high = bounds(self)
	return CF.new((low + high) / 2), high - low
end
function methods.Emit(_, count)
	assert(type(count) == "number" and count >= 0 and count == count, "bad emit count")
	emitted += count
end

-- World -------------------------------------------------------------------------
local Instance = { new = newInstance }
local Workspace = newInstance("Workspace")
workspaceRoot = Workspace
local Terrain = newInstance("Terrain")
raw(Terrain).props.Name = "Terrain"
setParent(Terrain, Workspace)
raw(Workspace).props.Terrain = Terrain
local camera = newInstance("Camera")
raw(camera).props.CFrame = CF.new(0, 12, 20)
raw(camera).props.ViewportSize = roblox.Vector2.new(1280, 720)
raw(Workspace).props.CurrentCamera = camera
function methods.BulkMoveTo(_, parts, frames)
	assert(#parts == #frames, "BulkMoveTo lengths")
	for index, part in parts do
		part.CFrame = frames[index]
	end
end
function methods.Raycast()
	return nil
end

local CollectionService = {
	AddTag = function(_, item, tag)
		tags[tag] = tags[tag] or {}
		if not tags[tag][item] then
			tags[tag][item] = true
			if inGame(item) and tagAdded[tag] then
				tagAdded[tag].fire(item)
			end
		end
	end,
	RemoveTag = function(_, item, tag)
		if tags[tag] and tags[tag][item] then
			tags[tag][item] = nil
			if inGame(item) and tagRemoved[tag] then
				tagRemoved[tag].fire(item)
			end
		end
	end,
	HasTag = function(_, item, tag)
		return tags[tag] ~= nil and tags[tag][item] == true
	end,
	GetTagged = function(_, tag)
		local list = {}
		for item in tags[tag] or {} do
			if inGame(item) then
				table.insert(list, item)
			end
		end
		return list
	end,
	GetInstanceAddedSignal = function(_, tag)
		tagAdded[tag] = tagAdded[tag] or signal()
		return tagAdded[tag]
	end,
	GetInstanceRemovedSignal = function(_, tag)
		tagRemoved[tag] = tagRemoved[tag] or signal()
		return tagRemoved[tag]
	end,
}

local RunService = {
	PreRender = signal(),
	PreSimulation = signal(),
	Heartbeat = signal(),
	bound = {},
	BindToRenderStep = function(self, name, _, f)
		self.bound[name] = f
	end,
	UnbindFromRenderStep = function(self, name)
		self.bound[name] = nil
	end,
}

local roster: { any } = {}
local localPlayer
local Players = {
	PlayerAdded = signal(),
	PlayerRemoving = signal(),
	GetPlayers = function()
		return table.clone(roster)
	end,
	GetPlayerByUserId = function(_, id)
		for _, player in roster do
			if player.UserId == id then
				return player
			end
		end
		return nil
	end,
}

local function newPlayer(userId: number, position): any
	local character = newInstance("Model")
	local root = newInstance("Part")
	raw(root).props.Name = "HumanoidRootPart"
	root.CFrame = CF.new(position)
	root.Parent = character
	character.PrimaryPart = root
	newInstance("Humanoid").Parent = character
	character.Parent = Workspace
	local attributes = {}
	local player = {
		UserId = userId,
		Character = character,
		GetAttribute = function(_, name)
			return attributes[name]
		end,
	}
	table.insert(roster, player)
	return player
end

local settings = { lowGraphics = false }
local remotes: { [string]: any } = {}
local services = {
	CollectionService = CollectionService,
	Players = Players,
	RunService = RunService,
	Workspace = Workspace,
	GuiService = { ReducedMotionEnabled = false },
	Lighting = newInstance("Lighting"),
	TweenService = {
		Create = function()
			return { Play = function() end, Cancel = function() end, Completed = signal() }
		end,
	},
}

local function token(name: string): any
	return setmetatable({ moduleName = name }, {
		__index = function(_, key)
			if key == "WaitForChild" then
				return function(_, child)
					return token(child)
				end
			end
			return token(key)
		end,
	})
end
services.ReplicatedStorage = {
	WaitForChild = function(_, name)
		return token(name)
	end,
	FindFirstChild = function()
		return nil
	end,
}

local paths = {
	GameConfig = "src/shared/GameConfig.luau",
	RarityLook = "src/shared/RarityLook.luau",
	PartKit = "src/shared/assets/PartKit.luau",
	MutationFallback = "src/shared/assets/MutationFallback.luau",
	ItemFallback = "src/shared/assets/ItemFallback.luau",
}
local modules: { [string]: any } = {
	Types = {},
	ClientState = {
		get = function(key)
			return if key == "settings" then settings else nil
		end,
		observe = function() end,
	},
	Remotes = {
		event = function(name)
			remotes[name] = remotes[name] or { OnClientEvent = signal(), FireServer = function() end }
			return remotes[name]
		end,
	},
}

local Random = {
	new = function()
		return {
			NextNumber = function(_, a, b)
				return if a then a + math.random() * (b - a) else math.random()
			end,
			NextInteger = function(_, a, b)
				return math.random(a, b)
			end,
			NextUnitVector = function()
				return V.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5).Unit
			end,
		}
	end,
}

local function requireModule(what: any): any
	local name = what.moduleName
	if modules[name] == nil then
		local path = paths[name] or `src/client/controllers/{name}.luau`
		local environment = {
			game = {
				GetService = function(_, service)
					return (assert(services[service], "no service " .. service))
				end,
			},
			script = token(name),
			require = requireModule,
			workspace = Workspace,
			Instance = Instance,
			task = task,
			Random = Random,
			os = { clock = function() return clock end, time = os.time },
			warn = function(...)
				fail("warn: " .. table.concat({ ... }, " "))
			end,
			RaycastParams = { new = function() return {} end },
			Vector3 = V,
			Vector2 = roblox.Vector2,
			CFrame = CF,
			Color3 = C3,
			Enum = Enum,
			UDim2 = roblox.UDim2,
			UDim = roblox.UDim,
			Font = roblox.Font,
			NumberRange = roblox.NumberRange,
			NumberSequence = roblox.NumberSequence,
			NumberSequenceKeypoint = roblox.NumberSequenceKeypoint,
			ColorSequence = roblox.ColorSequence,
			ColorSequenceKeypoint = roblox.ColorSequenceKeypoint,
			TweenInfo = { new = function() return {} end },
		}
		modules[name] = luau.load(fs.readFile(path), { debugName = path, environment = environment, injectGlobals = true })()
	end
	return modules[name]
end

local function advance(seconds: number)
	local dt = 1 / 30
	for _ = 1, math.ceil(seconds / dt) do
		clock += dt
		local due = {}
		for index = #timers, 1, -1 do
			if timers[index].at <= clock then
				table.insert(due, 1, table.remove(timers, index))
			end
		end
		for _, timer in due do
			resume(timer.thread, table.unpack(timer.args))
		end
		RunService.PreSimulation.fire(dt)
		for _, f in table.clone(RunService.bound) do
			f(dt)
		end
		RunService.PreRender.fire(dt)
		if #errors > 0 then
			for i = 1, math.min(#errors, 5) do
				print(errors[i])
			end
			process.exit(1)
		end
	end
end

-- Scene -------------------------------------------------------------------------
local GameConfig = requireModule(token("GameConfig"))
local RarityLook = requireModule(token("RarityLook"))
local MutationFallback = requireModule(token("MutationFallback"))
local Plan = requireModule(token("MeteorPlan"))

local nodes = newInstance("Folder")
nodes.Parent = Workspace
localPlayer = newPlayer(1, V.new(0, 3, 0))
Players.LocalPlayer = localPlayer
local other = newPlayer(2, V.new(10, 3, -10))

local function part(model, class, name, size, position, material, texture)
	local item = newInstance(class)
	raw(item).props.Name = name
	item.Size = size
	item.CFrame = CF.new(position)
	item.Anchored, item.CanCollide, item.CanQuery = true, false, false
	if material then
		item.Material = material
	end
	if texture then
		item.TextureID = texture
	end
	item.Parent = model
	return item
end

local counter = 0
local decorStats: { [string]: number } = {}
-- style: "new" textured meteor with attributes, "bare" the same without them, "old" small part-built node
local function meteor(zone: number, mutation: string, position, style: string)
	counter += 1
	local id = `node_{counter}`
	local model = newInstance("Model")
	raw(model).props.Name = if style == "new" then `Meteor_{string.format("%02d", zone)}_A` else "Node_Fossil_A"
	local body
	if style == "old" then
		body = part(model, "Part", "Root", V.new(4.2, 1.7, 3.8), V.new(0, 0.85, 0))
		body.Color = C3.fromRGB(158, 124, 96)
		part(model, "Part", "RootDetail", V.new(2, 3, 2), V.new(0, 2.6, 0)).Color = C3.fromRGB(248, 238, 212)
	else
		body = part(model, "MeshPart", "Mesh", V.new(19, 18, 19), V.new(0, 9, 0), nil, "rbxassetid://1")
		part(model, "MeshPart", "Mesh_Glow_amber", V.new(6, 6, 6), V.new(0, 9, 8), Enum.Material.Neon)
	end
	model.PrimaryPart = body
	body.PivotOffset = body.CFrame:Inverse()
	if mutation ~= "Normal" then
		local before = #model:GetDescendants()
		MutationFallback.decorate(model, "Fossil", mutation)
		local key = `{style} {mutation}`
		decorStats[key] = #model:GetDescendants() - before
		for _, item in model:GetDescendants() do
			if item.Name == "MutationDetail" then
				assert(item.CanCollide == false and item.Anchored, "decor must be still and passable")
			end
		end
	end
	model:PivotTo(CF.new(position))
	model:SetAttribute("NodeId", id)
	model:SetAttribute("ZoneId", zone)
	model:SetAttribute("Mutation", mutation)
	model:SetAttribute("MaxHp", 100)
	model:SetAttribute("Hp", 100)
	if style == "new" then
		model:SetAttribute("Radius", 9.5)
		model:SetAttribute("Height", 18)
	end
	CollectionService:AddTag(model, "DigNode")
	RarityLook.mark(model, "Loot", RarityLook.loot("Fossil", mutation, "Giant"))
	if mutation ~= "Normal" then
		CollectionService:AddTag(model, "MutationVfx")
	end
	model.Parent = nodes
	return model, id
end

local function tool(player, id: string)
	local old = player.Character:FindFirstChild("HeldItem")
	if old then
		old:Destroy()
	end
	local model = newInstance("Model")
	raw(model).props.Name = "HeldItem"
	local root = player.Character:FindFirstChild("HumanoidRootPart").Position
	local shaft = part(model, "Part", "Handle", V.new(0.3, 4, 0.3), V.new(0, 1, 0))
	part(model, "Part", "HandleDetail", V.new(1.2, 1, 0.3), V.new(0, 3.4, 0))
	model.PrimaryPart = shaft
	shaft.PivotOffset = shaft.CFrame:Inverse()
	model:PivotTo(CF.new(root + V.new(1.5, 0, 0)))
	RarityLook.mark(model, "Tool", RarityLook.tool(id))
	model.Parent = player.Character
	return model
end

for _, name in { "PoseController", "MeteorVfx", "MeteorCracks", "ToolVfx", "RarityVfx", "MutationVfx" } do
	local module = requireModule(token(name))
	task.spawn(module.start)
end
local PoseController = modules.PoseController

local function count(root, class: string, filter: ((any) -> boolean)?): number
	local n = 0
	for _, item in root:GetDescendants() do
		if item:IsA(class) and (not filter or filter(item)) then
			n += 1
		end
	end
	return n
end

local function fxFolder()
	return Workspace:FindFirstChild("ClientFx")
end

local function budgets(label: string, low: boolean)
	local caps = Plan.caps(low)
	local folder = fxFolder()
	local meteorFolders, emitters, lights, beams = 0, 0, 0, 0
	for _, child in folder:GetChildren() do
		if child.Name ~= "MeteorFx" then
			continue
		end
		meteorFolders += 1
		emitters += count(child, "ParticleEmitter")
		lights += count(child, "PointLight", function(l)
			return l.Enabled
		end)
		for _, beam in child:GetDescendants() do
			-- sky beams reach far above their meteor; count meteors, since a Galaxy column has a white core
			if beam:IsA("Beam") and beam.Enabled then
				if beam.Attachment1.WorldPosition.Y - beam.Attachment0.WorldPosition.Y > 100 then
					beams += 1
					break
				end
			end
		end
	end
	print(`  {label}: {meteorFolders} meteors lit, {emitters}/{caps.emitters} emitters, {lights}/{caps.lights} lights, {beams} meteors with a sky beam`)
	assert(emitters <= caps.emitters, "emitter budget")
	assert(lights <= caps.lights, "light budget")
	assert(beams <= caps.beams, "beam budget")
	assert(meteorFolders <= caps.full + caps.mid + caps.far + caps.plain, "meteor budget")
end

local function nothingElseOnMeteors()
	for _, model in nodes:GetChildren() do
		assert(count(model, "ParticleEmitter") == 0, "another system drew particles on a meteor")
		assert(count(model, "PointLight") == 0 and count(model, "Beam") == 0, "another system lit a meteor")
		assert(count(model, "Highlight") == 0, "highlight on a meteor")
	end
end

-- 272 meteors, 16 per stage, stages running towards -z
local all = {}
local function fill()
	all = {}
	for zone = 1, 17 do
		for index = 1, 16 do
			local mutation = GameConfig.Mutations[(index + zone) % 9 + 1].id
			local x, z = ((index - 1) % 4 - 1.5) * 30, -(zone - 1) * 128 - (index - 1) // 4 * 28 - 20
			local model, id = meteor(zone, mutation, V.new(x, 0, z), "new")
			table.insert(all, { model = model, id = id, position = V.new(x, 0, z) })
		end
	end
end

local function empty()
	for _, entry in all do
		entry.model:Destroy()
	end
	for _, player in roster do
		local held = player.Character:FindFirstChild("HeldItem")
		if held then
			held:Destroy()
		end
	end
	advance(12)
end

local function census()
	local folder = fxFolder()
	return {
		effects = #folder:GetDescendants(),
		terrain = #Terrain:GetDescendants(),
		connections = liveConnections,
	}
end

local function play()
	fill()
	advance(2)
	budgets("272 meteors, high", false)
	nothingElseOnMeteors()
	settings.lowGraphics = true
	advance(2)
	budgets("272 meteors, low", true)
	settings.lowGraphics = false
	advance(2)

	-- walk down the map so meteors come and go
	for zone = 1, 17, 4 do
		camera.CFrame = CF.new(0, 14, -(zone - 1) * 128 + 20)
		advance(1)
		budgets(`at stage {zone}`, false)
	end
	camera.CFrame = CF.new(0, 12, 20)
	advance(1)

	-- every tool breaks a meteor, for the local player and another
	local ids = { "WoodenShovel", "StonePick", "IronPick", "BoneDrill", "LaserExcavator", "CosmicJackhammer" }
	for index, id in ids do
		for _, player in { localPlayer, other } do
			local entry = table.remove(all, 1)
			tool(player, id)
			local root = player.Character:FindFirstChild("HumanoidRootPart")
			root.CFrame = CF.new(entry.position + V.new(0, 3, 14))
			advance(0.6)
			local before = emitted
			for _, hp in { 90, 70, 45, 20 } do
				if player == localPlayer then
					PoseController.swing("tool", 0.4)
				end
				remotes.NodeHit.OnClientEvent.fire(entry.id, entry.position, 5, player.UserId)
				entry.model:SetAttribute("Hp", hp)
				advance(0.12)
				if id == "BoneDrill" and hp == 20 and player == localPlayer then
					local held = player.Character:FindFirstChild("HeldItem")
					assert(count(held, "Trail", function(t)
						return t.Enabled
					end) >= 3, "drill spiral not spinning")
				end
				advance(0.2)
			end
			local cracks = 0
			for _, child in fxFolder():GetChildren() do
				if child.Name == "MeteorCracks" then
					cracks += 1
				end
			end
			assert(cracks >= 1, "no cracks drawn")
			assert(emitted > before, "no particles from hits")
			entry.model:Destroy()
			remotes.NodeBroken.OnClientEvent.fire(entry.id, entry.position, entry.model:GetAttribute("Mutation"))
			advance(0.3)
			for _, child in fxFolder():GetChildren() do
				assert(child.Name ~= "MeteorCracks" or index < 0, "cracks left after break")
			end
			advance(1)
		end
	end

	-- a club bonk, the boss, a reset meteor, an old node and one without attributes
	tool(localPlayer, "BoneClub")
	advance(0.6)
	PoseController.swing("club", 0.5)
	remotes.Bonked.OnClientEvent.fire(2, 1, V.new(5, 3, 0))
	local old, oldId = meteor(1, "Gold", V.new(8, 0, -12), "old")
	local bare = meteor(17, "Galaxy", V.new(-20, 0, -30), "bare")
	local boss = meteor(1, "Normal", V.new(0, 0, -40), "bare")
	boss:SetAttribute("NodeId", "BOSS")
	advance(1)
	for _, model in { old, bare, boss } do
		model:SetAttribute("Hp", 10)
	end
	remotes.NodeHit.OnClientEvent.fire(oldId, V.new(8, 0, -12), 1, 1)
	remotes.NodeHit.OnClientEvent.fire("nothing", V.new(8, 0, -12), 1, 99)
	remotes.NodeBroken.OnClientEvent.fire("nothing", V.new(8, 0, -12), "Void")
	advance(1)
	local mesh = bare:FindFirstChild("Mesh")
	local rest = mesh.CFrame
	remotes.NodeHit.OnClientEvent.fire(bare:GetAttribute("NodeId"), V.new(-20, 0, -30), 1, 1)
	advance(0.1)
	assert(mesh.CFrame ~= rest, "meteor did not shake")
	advance(0.5)
	assert((mesh.CFrame.Position - rest.Position).Magnitude < 1e-4, "shake did not settle")
	bare:SetAttribute("Hp", 100) -- regenerated
	advance(1)
	-- streams out and back in
	local parent = old.Parent
	old.Parent = nil
	advance(1)
	old.Parent = parent
	advance(1)
	remotes.NodeBroken.OnClientEvent.fire("BOSS", V.new(0, 0, -40), "Normal")
	for _, model in { old, bare, boss } do
		model:Destroy()
	end
	empty()
end

play()
local first = census()
print(`after first run: {first.effects} instances under ClientFx, {first.terrain} under Terrain, {first.connections} connections`)
play()
local second = census()
print(`after second run: {second.effects} instances under ClientFx, {second.terrain} under Terrain, {second.connections} connections`)
play()
local third = census()
print(`after third run: {third.effects} instances under ClientFx, {third.terrain} under Terrain, {third.connections} connections`)

assert(third.effects == 0, "effects left behind")
assert(third.terrain == second.terrain, "Terrain pools keep growing")
assert(third.connections == second.connections, "connections leak")

local lines = {}
for key, value in decorStats do
	table.insert(lines, `{key}={value}`)
end
table.sort(lines)
print("parts added by decorate: " .. table.concat(lines, ", "))
print(`particles emitted: {math.round(emitted)}; meteors made: {counter}`)
if #errors > 0 then
	print(errors[1])
	process.exit(1)
end
print("SMOKE OK")
