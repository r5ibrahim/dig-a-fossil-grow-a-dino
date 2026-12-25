--!strict
-- Gives a part-built dino the features of its species. Used until that species' Blender model is imported.
local SpeciesKit = require(script.Parent.SpeciesKit)

local SpeciesFallback = {}

-- Overall size against the plain archetype. Mounts are fitted to their rider by the server instead.
local SCALES: { [string]: number } = {
	PebbleRaptor = 0.88,
	MossTrike = 0.92,
	ShieldTrike = 1.05,
	SkyPtero = 1.05,
	TyrantRex = 1.05,
	FrostRex = 1.06,
	MagmaRex = 1.08,
	CrystalSpino = 1.1,
	ObsidianTrike = 1.15,
	VoidTitan = 1.06,
	AstralPtero = 1.25,
	CelestialTitan = 1.15,
	MeteorRex = 1.18,
}

local builders: { [string]: (k: SpeciesKit.Kit, color: Color3, accent: Color3) -> () } = {}
for _, source in
	{
		require(script.Parent.SpeciesParts),
		require(script.Parent.SpeciesPartsRare),
		require(script.Parent.SpeciesPartsMythic),
	}
do
	for id, build in source do
		builders[id] = build
	end
end

function SpeciesFallback.decorate(model: Model, speciesId: string, color: Color3, accent: Color3)
	local build = builders[speciesId]
	if not build then
		return
	end
	local original: { [Instance]: boolean } = {}
	for _, item in model:GetChildren() do
		original[item] = true
	end
	build(SpeciesKit.open(model), color, accent)
	for _, item in model:GetChildren() do
		if item:IsA("BasePart") and not original[item] then
			item.CanTouch = false
			item.CastShadow = false
		end
	end
	local scale = SCALES[speciesId]
	if scale then
		model:ScaleTo(model:GetScale() * scale)
	end
end

return SpeciesFallback
