--!strict
-- Builds Workspace.World (see docs/architecture.md) and the lighting, once, before any service starts.
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local HubBuilder = require(script.Parent.HubBuilder)
local BuildKit = require(script.Parent.BuildKit)
local PlotBuilder = require(script.Parent.PlotBuilder)
local ZoneBuilder = require(script.Parent.ZoneBuilder)

local WorldBuilder = {}

local rgb = Color3.fromRGB
local BOSS_OFFSET_Z = 24 -- from zone 1's centre towards the hub
local RUNTIME_FOLDERS = { "Nodes", "Drops", "Traps", "Dinos", "Mounts" }

local built = false

local function folder(parent: Instance, name: string): Folder
	local instance = Instance.new("Folder")
	instance.Name = name
	instance.Parent = parent
	return instance
end

local function setupLighting()
	Lighting.ClockTime = 13.5
	Lighting.GeographicLatitude = 25
	Lighting.Brightness = 1.7
	Lighting.Ambient = rgb(95, 95, 110)
	Lighting.OutdoorAmbient = rgb(120, 120, 135)
	Lighting.ExposureCompensation = -0.1
	Lighting.GlobalShadows = true

	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	atmosphere.Density = 0.26
	atmosphere.Offset = 0.15
	atmosphere.Color = rgb(200, 228, 255)
	atmosphere.Decay = rgb(120, 170, 235)
	atmosphere.Glare = 0
	atmosphere.Haze = 0.9
	atmosphere.Parent = Lighting

	local bloom = Lighting:FindFirstChildOfClass("BloomEffect") or Instance.new("BloomEffect")
	bloom.Intensity = 0.25
	bloom.Size = 22
	bloom.Threshold = 2
	bloom.Parent = Lighting

	local grading = Lighting:FindFirstChildOfClass("ColorCorrectionEffect") or Instance.new("ColorCorrectionEffect")
	grading.Brightness = 0
	grading.Contrast = 0.08
	grading.Saturation = 0.18
	grading.Parent = Lighting
end

-- The default Studio template's floor and spawn would overlap the hub.
local function removeTemplateParts()
	local baseplate = Workspace:FindFirstChild("Baseplate")
	if baseplate then
		baseplate:Destroy()
	end
	local spawnLocation = Workspace:FindFirstChild("SpawnLocation")
	if spawnLocation then
		spawnLocation:Destroy()
	end
end

function WorldBuilder.build()
	if built then
		return
	end
	built = true
	removeTemplateParts()
	setupLighting()

	local world = Instance.new("Folder")
	world.Name = "World"
	HubBuilder.build(world)
	ZoneBuilder.build(folder(world, "Zones"))
	PlotBuilder.build(folder(world, "Plots"))
	for _, name in RUNTIME_FOLDERS do
		folder(world, name)
	end

	local bossGround = CFrame.new(0, 0, GameConfig.zoneCenterZ(1) + BOSS_OFFSET_Z)
	BuildKit.anchor(world, "BossAnchor", Vector3.new(8, 1, 8), bossGround)
	world.Parent = Workspace
end

return WorldBuilder
