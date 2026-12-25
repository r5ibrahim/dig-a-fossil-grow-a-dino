--!strict
-- Gives a part-built dino the features of its species. Used until that species' Blender model is imported.
local SpeciesFallback = {}

function SpeciesFallback.decorate(_model: Model, _speciesId: string, _color: Color3, _accent: Color3) end

return SpeciesFallback
