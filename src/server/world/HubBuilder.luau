--!strict
-- The safe hub: the Blender scenery from MapData, plus what the game itself needs there: floor, spawn,
-- Safe Line, signs, the stall and frame prompts, and the barriers around the whole map.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local BuildKit = require(script.Parent.BuildKit)
local HubStandIns = require(script.Parent.HubStandIns)
local MapPlacer = require(script.Parent.MapPlacer)

local HubBuilder = {}

local rgb = Color3.fromRGB
local WORLD = GameConfig.World
local HALF_WIDTH = WORLD.hubWidth / 2
local BACK_Z = WORLD.hubDepth - 2 -- foot of the back cliff
local BARRIER_HEIGHT = 160
local BARRIER_THICKNESS = 4
local BARRIER_LENGTH = 2000 -- a part cannot be longer than 2048 studs

local WHITE = rgb(255, 255, 255)
local TITLE = rgb(255, 226, 120)
local PAD_GREEN = rgb(140, 255, 158)

-- Where the Blender scenery has its sign faces, stall counters and glowing pads.
local GATE_SIGN_Y, GATE_SIGN_Z, GATE_SIGN_OUT = 23, 24, 0.72
local STALL_SIGN_X, STALL_SIGN_Y = 44.08, 13.8
local STALL_PROMPT_X = 41
local FRAME_SIGN = Vector3.new(47.896, 17, 9.538)
local FRAME_LEAN = Vector3.new(0.34, 0, 0.94) -- the frames are turned towards the middle
local PAD = Vector3.new(45.632, 0, 15.759)
local STALLS = {
	{ name = "Tools", title = "TOOLS", menu = "Tools", side = -1, z = 76 },
	{ name = "Trails", title = "TRAILS", menu = "Mounts", side = -1, z = 132 },
	{ name = "Mounts", title = "MOUNTS", menu = "Mounts", side = 1, z = 76 },
	{ name = "Traps", title = "TRAPS", menu = "Traps", side = 1, z = 132 },
}
local FRAMES = {
	{ name = "Index", title = "INDEX", menu = "Index", side = -1 },
	{ name = "Rebirth", title = "REBIRTH", menu = "Rebirth", side = 1 },
}

local function buildSpawn(hub: Instance, hidden: boolean)
	local spawnPad = Instance.new("SpawnLocation")
	spawnPad.Name = "HubSpawn"
	spawnPad.Anchored = true
	spawnPad.Neutral = true
	spawnPad.Duration = 0
	spawnPad.Size = Vector3.new(10, 1, 10)
	-- Faces -Z: the gate and the meteor fields.
	spawnPad.CFrame = CFrame.new(WORLD.spawn + Vector3.new(0, if hidden then -0.3 else -0.4, 0))
	spawnPad.Color = rgb(90, 220, 255)
	spawnPad.Material = Enum.Material.SmoothPlastic
	spawnPad.Transparency = if hidden then 1 else 0
	spawnPad.CanTouch = false
	spawnPad.CastShadow = false
	spawnPad.Parent = hub
end

local function buildSafeLine(hub: Instance)
	local line = CFrame.new(0, 0, WORLD.safeLineZ)
	local width = WORLD.stageWidth
	BuildKit.decal(hub, "SafeLineEdge", line, width, 5, 0.43, rgb(120, 225, 255))
	BuildKit.decal(hub, "SafeLine", line, width, 2.6, 0.47, WHITE, Enum.Material.Neon)
	BuildKit.part(hub, "SafeLineGlow", Vector3.new(width, 4, 0.3), line * CFrame.new(0, 2, 0), WHITE, {
		material = Enum.Material.Neon,
		transparency = 0.9,
		collide = false,
	})
end

-- An invisible part with a prompt that opens one of the client's menus (see PromptController).
local function menuPrompt(hub: Instance, menu: string, action: string, title: string, at: Vector3)
	local part = BuildKit.part(hub, menu .. "Prompt", Vector3.one, CFrame.new(at), WHITE, {
		transparency = 1,
		collide = false,
	})
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = action
	prompt.ObjectText = title
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 10
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("Menu", menu)
	prompt.Parent = part
end

local function buildGateSigns(hub: Instance, standIn: boolean)
	local board = if standIn then rgb(120, 80, 50) else nil
	for _, side in { -1, 1 } do
		local z = GATE_SIGN_Z + side * GATE_SIGN_OUT
		local at = Vector3.new(0, GATE_SIGN_Y, z)
		BuildKit.sign(hub, "GateSign", 21.6, 5.2, CFrame.lookAt(at, at + Vector3.new(0, 0, side)), {
			{ text = if side > 0 then "METEOR FIELDS" else "WELCOME BACK", color = TITLE, height = 1 },
		}, board)
	end
end

local function buildStalls(hub: Instance, area: MapPlacer.Area)
	for _, stall in STALLS do
		local built = area.has("Stall" .. stall.name)
		if not built then
			HubStandIns.stall(hub, stall.side, stall.z)
		end
		local at = Vector3.new(stall.side * STALL_SIGN_X, STALL_SIGN_Y, stall.z)
		local facing = CFrame.lookAt(at, at - Vector3.new(stall.side, 0, 0))
		BuildKit.sign(hub, "StallSign", 10, 2.8, facing, {
			{ text = stall.title, color = TITLE, height = 1 },
		}, if built then nil else rgb(120, 80, 50))
		menuPrompt(hub, stall.menu, "Open", stall.title, Vector3.new(stall.side * STALL_PROMPT_X, 3, stall.z))
	end
end

local function buildFrames(hub: Instance, area: MapPlacer.Area)
	for _, frame in FRAMES do
		local built = area.has("Frame" .. frame.name)
		local pad = Vector3.new(frame.side * PAD.X, 0, PAD.Z)
		if not built then
			HubStandIns.frame(hub, frame.side, pad)
		end
		local at = Vector3.new(frame.side * FRAME_SIGN.X, FRAME_SIGN.Y, FRAME_SIGN.Z)
		local lean = Vector3.new(-frame.side * FRAME_LEAN.X, 0, FRAME_LEAN.Z)
		BuildKit.sign(hub, "FrameSign", 9, 2.2, CFrame.lookAt(at, at + lean), {
			{ text = frame.title, color = PAD_GREEN, height = 1 },
		}, if built then nil else rgb(110, 115, 130))
		menuPrompt(hub, frame.menu, "Open", frame.title, pad + Vector3.new(0, 3, 0))

		local label = BuildKit.anchor(hub, frame.name .. "Label", Vector3.one, CFrame.new(pad + Vector3.new(0, 6, 0)))
		local gui = Instance.new("BillboardGui")
		gui.Size = UDim2.fromScale(9, 3)
		gui.MaxDistance = 140
		gui.LightInfluence = 0
		local text = Instance.new("TextLabel")
		text.BackgroundTransparency = 1
		text.Size = UDim2.fromScale(1, 1)
		text.FontFace = Font.fromEnum(Enum.Font.FredokaOne)
		text.Text = frame.title
		text.TextColor3 = PAD_GREEN
		text.TextScaled = true
		local stroke = Instance.new("UIStroke")
		stroke.Color = rgb(35, 25, 45)
		stroke.Thickness = 3
		stroke.Parent = text
		text.Parent = gui
		gui.Parent = label
	end
end

-- Tall invisible walls: nobody gets onto the cliffs, past the stage walls or out of the world.
local function buildBarriers(hub: Instance)
	local folder = Instance.new("Folder")
	folder.Name = "Barriers"
	folder.Parent = hub
	local farZ = GameConfig.zoneCenterZ(#GameConfig.Zones) - WORLD.zoneDepth / 2
	local laneHalf = WORLD.stageWidth / 2
	local t = BARRIER_THICKNESS

	-- A wall covering the ground rectangle x0..x1 by z0..z1.
	local function wall(x0: number, x1: number, z0: number, z1: number)
		local size = Vector3.new(x1 - x0, BARRIER_HEIGHT, z1 - z0)
		local at = CFrame.new((x0 + x1) / 2, BARRIER_HEIGHT / 2 - 5, (z0 + z1) / 2)
		local part = BuildKit.part(folder, "Barrier", size, at, WHITE, { transparency = 1 })
		part.CanQuery = false
	end

	for _, side in { -1, 1 } do
		local function across(inner: number, outer: number, z0: number, z1: number)
			wall(math.min(side * inner, side * outer), math.max(side * inner, side * outer), z0, z1)
		end
		across(HALF_WIDTH, HALF_WIDTH + t, -t, BACK_Z + t)
		across(laneHalf, HALF_WIDTH, -t, 0) -- the hub's front, either side of the lane
		local z = -t
		while z > farZ do
			local length = math.min(BARRIER_LENGTH, z - farZ)
			across(laneHalf, laneHalf + t, z - length, z)
			z -= length
		end
	end
	wall(-HALF_WIDTH, HALF_WIDTH, BACK_Z, BACK_Z + t)
	wall(-laneHalf - t, laneHalf + t, farZ - t, farZ)
end

function HubBuilder.build(parent: Instance)
	local hub = Instance.new("Folder")
	hub.Name = "Hub"
	local area = MapPlacer.build(hub, "Hub", CFrame.identity)

	local grounded = area.has("Hub_Ground")
	local width = WORLD.hubWidth + WORLD.wallDepth * 2
	local center = CFrame.new(0, 0, WORLD.hubDepth / 2)
	BuildKit.floor(hub, "Floor", width, WORLD.hubDepth, center, rgb(110, 205, 85), grounded)
	if not grounded then
		HubStandIns.paths(hub)
	end
	if not area.has("Cliff") then
		HubStandIns.cliffs(hub)
	end
	if not area.has("Hub_Gate") then
		HubStandIns.gate(hub)
	end
	if not area.has("GiantDino") then
		HubStandIns.centrepiece(hub)
	end

	buildSpawn(hub, grounded)
	buildSafeLine(hub)
	buildGateSigns(hub, not area.has("Hub_Gate"))
	buildStalls(hub, area)
	buildFrames(hub, area)
	buildBarriers(hub)
	hub.Parent = parent
end

return HubBuilder
