--!strict
-- Player plots. Local space of a plot: origin at ground centre, open front towards -Z.
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AssetLibrary = require(ReplicatedStorage.Shared.assets.AssetLibrary)
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local BuildKit = require(script.Parent.BuildKit)

local PlotBuilder = {}

local rgb = Color3.fromRGB
local WORLD = GameConfig.World
local HALF = WORLD.plotSize.X / 2
local LANE_WIDTH = 50 -- open lane between the inner plots
local PLOT_GAP = 5
local NEAR_MARGIN = 20 -- Safe Line to the near row
local BACK_MARGIN = 10 -- far row to the back wall

local PEN_FRONT, PEN_BACK, PEN_HALF_WIDTH = 2, HALF - 3.5, HALF - 4
local PANEL_LENGTH = 12 -- fences are rescaled to about this length
local TILE = rgb(255, 236, 196)
local WOOD = rgb(150, 95, 55)
local WHITE = rgb(255, 255, 255)
local COLORS = {
	rgb(255, 90, 90),
	rgb(255, 160, 50),
	rgb(255, 220, 70),
	rgb(90, 215, 100),
	rgb(60, 205, 210),
	rgb(80, 140, 255),
	rgb(170, 100, 255),
	rgb(255, 115, 200),
}

PlotBuilder.LaneWidth = LANE_WIDTH
PlotBuilder.NearRowFrontZ = NEAR_MARGIN + WORLD.plotSize.Z
PlotBuilder.FarRowFrontZ = WORLD.hubDepth - BACK_MARGIN - WORLD.plotSize.Z

-- Ground CFrame of a plot. The two rows face each other across the plaza street.
function PlotBuilder.slot(index: number): CFrame
	local perRow = math.ceil(WORLD.plotCount / 2)
	local near = index <= perRow
	local column = (index - 1) % perRow
	local side = if column % 2 == 0 then -1 else 1
	local x = side * (LANE_WIDTH / 2 + HALF + math.floor(column / 2) * (WORLD.plotSize.X + PLOT_GAP))
	if near then
		return CFrame.new(x, 0, PlotBuilder.NearRowFrontZ - HALF) * CFrame.Angles(0, math.pi, 0)
	end
	return CFrame.new(x, 0, PlotBuilder.FarRowFrontZ + HALF)
end

-- Fits whole fence panels exactly between two local points.
local function fenceRun(parent: Instance, base: CFrame, from: Vector3, to: Vector3)
	local length = (to - from).Magnitude
	if length < 1 then
		return
	end
	local count = math.max(1, math.round(length / PANEL_LENGTH))
	local panelLength = length / count
	local right = (to - from).Unit
	local rotation = CFrame.fromMatrix(Vector3.zero, right, Vector3.yAxis)
	for index = 1, count do
		local panel = AssetLibrary.get("PenFence")
		local scale = panelLength / math.max(panel:GetExtentsSize().X, 0.1)
		local offset = from + right * (index - 0.5) * panelLength
		BuildKit.place(parent, panel, base * CFrame.new(offset) * rotation, scale, true)
	end
end

local function buildPen(model: Model, base: CFrame)
	local pen = Instance.new("Model")
	pen.Name = "Pen"
	pen.Parent = model
	local depth = PEN_BACK - PEN_FRONT
	local center = base * CFrame.new(0, 0, (PEN_FRONT + PEN_BACK) / 2)
	BuildKit.decal(pen, "PenFloor", center, PEN_HALF_WIDTH * 2, depth, 0.16, rgb(125, 205, 90))

	local gate = AssetLibrary.get("PenGate")
	local gateHalf = math.clamp(gate:GetExtentsSize().X, 6, 24) / 2
	BuildKit.place(pen, gate, base * CFrame.new(0, 0, PEN_FRONT))

	local frontLeft = Vector3.new(-PEN_HALF_WIDTH, 0, PEN_FRONT)
	local frontRight = Vector3.new(PEN_HALF_WIDTH, 0, PEN_FRONT)
	local backLeft = Vector3.new(-PEN_HALF_WIDTH, 0, PEN_BACK)
	local backRight = Vector3.new(PEN_HALF_WIDTH, 0, PEN_BACK)
	fenceRun(pen, base, frontLeft, Vector3.new(-gateHalf, 0, PEN_FRONT))
	fenceRun(pen, base, Vector3.new(gateHalf, 0, PEN_FRONT), frontRight)
	fenceRun(pen, base, frontRight, backRight)
	fenceRun(pen, base, backRight, backLeft)
	fenceRun(pen, base, backLeft, frontLeft)

	-- PenArea is a flat slab whose top is exactly y = 0
	BuildKit.part(
		model,
		"PenArea",
		Vector3.new(PEN_HALF_WIDTH * 2 - 5, 0.2, depth - 5),
		center * CFrame.new(0, -0.1, 0),
		WHITE,
		{ transparency = 1, collide = false }
	)
end

local function buildRim(model: Model, base: CFrame, color: Color3)
	local edge = HALF - 0.75
	local length = WORLD.plotSize.X
	local height = Vector3.yAxis * 0.7
	BuildKit.part(
		model,
		"Rim",
		Vector3.new(1.5, 1.4, length),
		base * CFrame.new(Vector3.new(-edge, 0, 0) + height),
		color
	)
	BuildKit.part(
		model,
		"Rim",
		Vector3.new(1.5, 1.4, length),
		base * CFrame.new(Vector3.new(edge, 0, 0) + height),
		color
	)
	BuildKit.part(
		model,
		"Rim",
		Vector3.new(length - 3, 1.4, 1.5),
		base * CFrame.new(Vector3.new(0, 0, edge) + height),
		color
	)
	for _, x in { -edge, edge } do
		for _, z in { -edge, edge } do
			BuildKit.part(
				model,
				"RimPost",
				Vector3.new(3, 5, 3),
				base * CFrame.new(x, 2.5, z),
				BuildKit.shade(color, -0.2)
			)
			BuildKit.part(
				model,
				"RimCap",
				Vector3.new(2, 1.2, 2),
				base * CFrame.new(x, 5.6, z),
				BuildKit.shade(color, 0.5),
				{
					material = Enum.Material.Neon,
					collide = false,
				}
			)
		end
	end
end

local function buildStation(
	model: Model,
	base: CFrame,
	index: number,
	name: string,
	tag: string,
	asset: string,
	offset: Vector3,
	color: Color3
)
	local ground = base * CFrame.new(offset)
	BuildKit.disc(model, "StationRing", ground, 19, 0.2, BuildKit.shade(color, 0.45))
	BuildKit.disc(model, "StationPad", ground, 16, 0.26, color)
	local visual = BuildKit.asset(model, asset, ground, 1, true)
	local anchor = BuildKit.anchor(model, name, Vector3.new(6, 6, 6), ground)
	anchor:SetAttribute("PlotIndex", index)
	anchor:SetAttribute("TopY", visual:GetAttribute("TopY")) -- where an egg stands; nil on imported meshes
	CollectionService:AddTag(anchor, tag)
end

local function buildSign(model: Model, base: CFrame, index: number, color: Color3)
	local ground = base * CFrame.new(-HALF + 13, 0, -HALF + 2)
	for _, x in { -7, 7 } do
		BuildKit.part(model, "SignPost", Vector3.new(1.2, 6, 1.2), ground * CFrame.new(x, 3, 0), WOOD)
	end
	local sign = BuildKit.part(model, "Sign", Vector3.new(18, 8, 1), ground * CFrame.new(0, 9.5, 0), color)
	for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
		BuildKit.text(sign, face, {
			{ text = "FREE PLOT", color = WHITE, height = 0.62 },
			{ text = "Plot " .. index, color = TILE, height = 0.34 },
		})
	end
end

local function buildStash(model: Model, base: CFrame)
	local corner = base * CFrame.new(HALF - 8, 0, -HALF + 12)
	BuildKit.part(model, "Crate", Vector3.new(5, 5, 5), corner * CFrame.new(0, 2.5, 0) * CFrame.Angles(0, 0.2, 0), WOOD)
	BuildKit.part(
		model,
		"Crate",
		Vector3.new(4, 4, 4),
		corner * CFrame.new(-0.5, 2, 6) * CFrame.Angles(0, -0.3, 0),
		rgb(185, 125, 70)
	)
	BuildKit.part(
		model,
		"StashAmber",
		Vector3.new(2, 2.4, 2),
		corner * CFrame.new(0, 6, 0) * CFrame.Angles(0.4, 0.6, 0.3),
		rgb(255, 170, 40),
		{
			material = Enum.Material.Neon,
			collide = false,
		}
	)
	BuildKit.part(
		model,
		"StashBone",
		Vector3.new(3.6, 0.9, 0.9),
		corner * CFrame.new(-0.5, 4.5, 6) * CFrame.Angles(0, 0.7, 0),
		rgb(255, 248, 225),
		{
			collide = false,
		}
	)
end

-- Adds the Blender border, if imported. Its posts cover the corner blocks, which stay as invisible collision;
-- the plot-coloured rim and corner caps still show between its stones.
local function applyMapPiece(model: Model, base: CFrame)
	if not AssetLibrary.hasImported("Map_Plot") then
		return
	end
	for _, child in model:GetChildren() do
		if child.Name == "RimPost" and child:IsA("BasePart") then
			child.Transparency = 1
			child.CastShadow = false
		end
	end
	BuildKit.asset(model, "Map_Plot", base, 1, false)
end

function PlotBuilder.build(parent: Instance)
	for index = 1, WORLD.plotCount do
		local base = PlotBuilder.slot(index)
		local color = COLORS[(index - 1) % #COLORS + 1]
		local model = Instance.new("Model")
		model.Name = "Plot_" .. index
		model:SetAttribute("PlotIndex", index)
		model:SetAttribute("OwnerUserId", 0)

		local pad =
			BuildKit.decal(model, "Base", base, WORLD.plotSize.X, WORLD.plotSize.Z, 0.1, BuildKit.shade(color, 0.35))
		model.PrimaryPart = pad
		BuildKit.decal(model, "Path", base * CFrame.new(0, 0, (PEN_FRONT - HALF) / 2), 12, HALF + PEN_FRONT, 0.16, TILE)
		buildRim(model, base, color)
		buildPen(model, base)
		buildStation(
			model,
			base,
			index,
			"IncubatorAnchor",
			"Incubator",
			"IncubatorPedestal",
			Vector3.new(-23, 0, -17),
			rgb(255, 195, 70)
		)
		buildStation(
			model,
			base,
			index,
			"TrainingAnchor",
			"TrainingBoulder",
			"TrainingBoulder",
			Vector3.new(23, 0, -17),
			rgb(255, 110, 90)
		)
		buildSign(model, base, index, BuildKit.shade(color, -0.25))
		buildStash(model, base)
		applyMapPiece(model, base)
		-- Faces the pen, so players arrive looking at their dinos
		BuildKit.anchor(
			model,
			"Spawn",
			Vector3.new(6, 1, 6),
			base * CFrame.new(0, 0, -30) * CFrame.Angles(0, math.pi, 0)
		)
		model.Parent = parent
	end
end

return PlotBuilder
