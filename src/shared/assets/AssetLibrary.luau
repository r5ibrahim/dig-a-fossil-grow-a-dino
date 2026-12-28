--!strict
-- The one place models come from. An imported asset in ReplicatedStorage.Assets wins over the part-built version.
-- Every model is unparented, sits at the origin facing -Z, and pivots at ground centre.
-- Tools pivot at the grip: shaft along +Y, striking edge towards -Z.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local DinoFallback = require(script.Parent.DinoFallback)
local EggFallback = require(script.Parent.EggFallback)
local GameConfig = require(script.Parent.Parent.GameConfig)
local ItemFallback = require(script.Parent.ItemFallback)
local MeteorModel = require(script.Parent.MeteorModel)
local MutationFallback = require(script.Parent.MutationFallback)
local PartKit = require(script.Parent.PartKit)
local PlotFallback = require(script.Parent.PlotFallback)
local PropFallback = require(script.Parent.PropFallback)
local SpeciesFallback = require(script.Parent.SpeciesFallback)
local ToolFallback = require(script.Parent.ToolFallback)

local AssetLibrary = {}

local LIMBS = {
	"Body",
	"Head",
	"Jaw",
	"Tail",
	"LegFL",
	"LegFR",
	"LegBL",
	"LegBR",
	"LegL",
	"LegR",
	"ArmL",
	"ArmR",
	"WingL",
	"WingR",
}
local UNTINTED = { "detail", "eye", "pupil", "teeth", "tooth", "claw", "horn", "bone" }

-- The Blender dinos split each limb by colour role; this gives every role its shade of the species colours.
local ROLE_SHADES: { [string]: (color: Color3, accent: Color3) -> Color3 } = {
	dark = function(color)
		return color:Lerp(Color3.new(), 0.3)
	end,
	light = function(color)
		return color:Lerp(Color3.new(1, 1, 1), 0.4)
	end,
	accent = function(_, accent)
		return accent
	end,
	accentlight = function(_, accent)
		return accent:Lerp(Color3.new(1, 1, 1), 0.35)
	end,
}

local fallbacks: { [string]: () -> Model } = {}
for _, source in
	{
		EggFallback.builders,
		ItemFallback.builders,
		ToolFallback.builders,
		PropFallback.builders,
		PlotFallback.builders,
	}
do
	for name, build in source do
		fallbacks[name] = build
	end
end

local templates: { [string]: Model } = {}
local warned: { [string]: boolean } = {}

local function warnOnce(name: string)
	if not warned[name] then
		warned[name] = true
		warn(`[AssetLibrary] No model named "{name}", using a placeholder`)
	end
end

local function placeholder(name: string): Model
	local kit = PartKit.new(name, true)
	kit:block(Vector3.new(3, 3, 3), Vector3.new(0, 1.5, 0), Color3.fromRGB(255, 80, 200))
	kit:block(Vector3.new(3.1, 0.6, 3.1), Vector3.new(0, 1.5, 0), PartKit.White)
	return kit:finish()
end

local function partsOf(model: Model): { BasePart }
	local parts = {}
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			table.insert(parts, item)
		end
	end
	return parts
end

-- World-aligned bounds of the parts as they were imported.
local function bounds(parts: { BasePart }): (Vector3, Vector3)
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for _, part in parts do
		local half, frame = part.Size / 2, part.CFrame
		local right, up, look = frame.RightVector:Abs(), frame.UpVector:Abs(), frame.LookVector:Abs()
		local extent = right * half.X + up * half.Y + look * half.Z
		low = low:Min(frame.Position - extent)
		high = high:Max(frame.Position + extent)
	end
	return low, high
end

-- Copies an imported asset and gives it the same guarantees as the part-built models.
-- An attachment named "Grip" (tools) or "Pivot" overrides the computed pivot.
local function imported(name: string): Model?
	local folder = ReplicatedStorage:FindFirstChild("Assets")
	local source = folder and folder:FindFirstChild(name)
	if not source then
		return nil
	end
	local model: Model
	if source:IsA("Model") then
		model = source:Clone()
	elseif source:IsA("BasePart") then
		model = Instance.new("Model")
		model.Name = name
		local part = source:Clone()
		part.Parent = model
		model.PrimaryPart = part
	else
		return nil
	end

	local parts = partsOf(model)
	if #parts == 0 then
		model:Destroy()
		return nil
	end
	local primary = model.PrimaryPart or model:FindFirstChild("Body", true)
	if not (primary and primary:IsA("BasePart")) then
		primary = parts[1]
		for _, part in parts do
			if part.Size.Magnitude > (primary :: BasePart).Size.Magnitude then
				primary = part
			end
		end
	end
	local root = primary :: BasePart
	model.PrimaryPart = root

	local marker = model:FindFirstChild("Grip", true) or model:FindFirstChild("Pivot", true)
	local pivot: CFrame
	if marker and marker:IsA("Attachment") then
		pivot = marker.WorldCFrame
	else
		local low, high = bounds(parts)
		local center = (low + high) / 2
		local isTool = string.sub(name, 1, 5) == "Tool_" or name == "BoneClub"
		-- Hands hold a tool about a quarter of the way up its shaft
		local y = if isTool then low.Y + (high.Y - low.Y) * 0.25 else low.Y
		pivot = CFrame.new(center.X, y, center.Z)
	end
	root.PivotOffset = root.CFrame:ToObjectSpace(pivot)
	for _, part in parts do
		PartKit.freeze(part)
	end
	model:PivotTo(CFrame.identity)
	return model
end

-- "Head_accent" belongs to Head; anything unrecognised moves with the body.
local function limbOf(part: BasePart, model: Model): string
	local item: Instance? = part
	while item and item ~= model do
		for _, limb in LIMBS do
			local rest = string.sub(item.Name, #limb + 1)
			if string.sub(item.Name, 1, #limb) == limb and not string.match(rest, "^%a") then
				return limb
			end
		end
		item = item.Parent
	end
	return "Body"
end

local function isTextured(part: BasePart): boolean
	if part:FindFirstChildWhichIsA("SurfaceAppearance") then
		return true
	end
	return part:IsA("MeshPart") and part.TextureID ~= ""
end

local function dressImportedDino(model: Model, color: Color3, accent: Color3)
	for _, part in partsOf(model) do
		if part:GetAttribute("Limb") == nil then
			part:SetAttribute("Limb", limbOf(part, model))
		end
		local lowered = string.lower(part.Name)
		local keep = isTextured(part)
		for _, word in UNTINTED do
			keep = keep or string.find(lowered, word, 1, true) ~= nil
		end
		if not keep then
			local shade = ROLE_SHADES[string.match(lowered, "_(%a+)") or ""]
			part.Color = if shade then shade(color, accent) else color
		end
	end
end

local function cached(key: string, build: () -> Model): Model
	local template = templates[key]
	if not template then
		template = build()
		templates[key] = template
	end
	return template:Clone()
end

-- True when a Blender model with this name has been imported.
function AssetLibrary.hasImported(name: string): boolean
	local folder = ReplicatedStorage:FindFirstChild("Assets")
	return folder ~= nil and folder:FindFirstChild(name) ~= nil
end

-- speciesId is a dino or mount id. Its own imported model wins, then the shared archetype dressed up for it.
function AssetLibrary.dino(archetype: string, color: Color3, accent: Color3, speciesId: string?): Model
	local name = "Dino_" .. archetype
	return cached(`{name}_{color:ToHex()}_{accent:ToHex()}_{speciesId or ""}`, function()
		local own = if speciesId then imported("Dino_" .. speciesId) else nil
		if own then
			dressImportedDino(own, color, accent)
			return own
		end
		local model = imported(name)
		if model then
			dressImportedDino(model, color, accent)
			return model
		end
		if DinoFallback.has(archetype) then
			local built = DinoFallback.build(archetype, color, accent)
			if speciesId then
				SpeciesFallback.decorate(built, speciesId, color, accent)
			end
			return built
		end
		warnOnce(name)
		return placeholder(name)
	end)
end

function AssetLibrary.get(name: string): Model
	local archetype = string.match(name, "^Dino_(.+)$")
	if archetype then
		for _, def in GameConfig.Dinos do
			if def.archetype == archetype then
				return AssetLibrary.dino(archetype, def.color, def.accent)
			end
		end
		return AssetLibrary.dino(archetype, Color3.fromRGB(110, 190, 110), Color3.fromRGB(255, 200, 80))
	end
	return cached(name, function()
		local model = imported(name)
		if model then
			return model
		end
		local build = fallbacks[name]
		if build then
			return build()
		end
		warnOnce(name)
		return placeholder(name)
	end)
end

function AssetLibrary.egg(tier: number): Model
	return AssetLibrary.get("Egg_" .. tier)
end

-- A mutated version has its own model: "Node_Fossil_Magma" if imported, otherwise the plain one dressed up.
local function mutated(prefix: string, kind: string, mutation: string?, plain: () -> Model): Model
	if not mutation or mutation == "Normal" then
		return plain()
	end
	local name = `{prefix}_{kind}_{mutation}`
	if AssetLibrary.hasImported(name) then
		return AssetLibrary.get(name)
	end
	local model = plain()
	MutationFallback.decorate(model, kind, mutation)
	return model
end

-- A meteor of a zone: kind "Fossil" or "Amber", shape variant "A" to "D". See MeteorModel.
function AssetLibrary.node(kind: string, mutation: string?, zoneId: number?, variant: string?): Model
	local source = { has = AssetLibrary.hasImported, get = AssetLibrary.get }
	return MeteorModel.build(source, kind, mutation, zoneId or 1, variant or "A")
end

function AssetLibrary.loot(kind: string, mutation: string?): Model
	return mutated("Loot", kind, mutation, function()
		return AssetLibrary.get("Loot_" .. kind)
	end)
end

function AssetLibrary.tool(toolId: string): Model
	return AssetLibrary.get("Tool_" .. toolId)
end

return AssetLibrary
