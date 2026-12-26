--!strict
-- Builds Workspace.World (see docs/architecture.md) and the lighting, once, before any service starts.
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local HubBuilder = require(script.Parent.HubBuilder)
local BuildKit = require(script.Parent.BuildKit)
local MapPlacer = require(script.Parent.MapPlacer)
local OpenGround = require(script.Parent.OpenGround)
local PlotBuilder = require(script.Parent.PlotBuilder)
local ZoneBuilder = require(script.Parent.ZoneBuilder)

local WorldBuilder = {}

local rgb = Color3.fromRGB
local RUNTIME_FOLDERS = { "Nodes", "Drops", "Traps", "Dinos", "Mounts" }

local built = false

local function folder(parent: Instance, name: string): Folder
	local instance = Instance.new("Folder")
	instance.Name = name
	instance.Parent = parent
	return instance
end

-- Bright and saturated: a high sun, a strong blue sky, soft light shadows and a thin blue haze far off.
-- Lighting.LightingStyle and PrioritizeLightingQuality are left as the place has them in Studio.
local function setupLighting()
	Lighting.ClockTime = 13.2
	Lighting.GeographicLatitude = 25
	Lighting.Brightness = 2.2
	Lighting.Ambient = rgb(128, 132, 156)
	Lighting.OutdoorAmbient = rgb(150, 160, 188)
	Lighting.ExposureCompensation = 0
	Lighting.GlobalShadows = true
	Lighting.ShadowSoftness = 0.35
	Lighting.EnvironmentDiffuseScale = 0.45
	Lighting.EnvironmentSpecularScale = 0.2
	Lighting.ColorShift_Top = rgb(16, 10, 0)

	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
	atmosphere.Density = 0.24
	atmosphere.Offset = 0.1
	atmosphere.Color = rgb(170, 214, 255)
	atmosphere.Decay = rgb(92, 150, 240)
	atmosphere.Glare = 0
	atmosphere.Haze = 0.6
	atmosphere.Parent = Lighting

	local bloom = Lighting:FindFirstChildOfClass("BloomEffect") or Instance.new("BloomEffect")
	bloom.Intensity = 0.2
	bloom.Size = 20
	bloom.Threshold = 2
	bloom.Parent = Lighting

	local grading = Lighting:FindFirstChildOfClass("ColorCorrectionEffect") or Instance.new("ColorCorrectionEffect")
	grading.Brightness = 0.01
	grading.Contrast = 0.06
	grading.Saturation = 0.25
	grading.TintColor = rgb(255, 255, 255)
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

	-- A first boss spot in zone 1; MeteorBossService picks one for each visit.
	local spot = OpenGround.clearing(MapPlacer.stage(1), GameConfig.Boss.radius, {}, {}, math.random)
	local bossGround = CFrame.new(spot.x, 0, GameConfig.zoneCenterZ(1) + spot.z)
	BuildKit.anchor(world, "BossAnchor", Vector3.new(8, 1, 8), bossGround)
	world.Parent = Workspace
end

return WorldBuilder
