-- Usage: lune run tools/extract_assets.luau <saved place>
-- Copies ReplicatedStorage.Assets out of a saved place into assets/imported/Assets.rbxm,
-- so that rojo build includes the imported models from then on.
local fs = require("@lune/fs")
local process = require("@lune/process")
local roblox = require("@lune/roblox")

local path = process.args[1] or "build/game.rbxlx"
local game = roblox.deserializePlace(fs.readFile(path))
local assets = game:GetService("ReplicatedStorage"):FindFirstChild("Assets")
assert(assets and #assets:GetChildren() > 0, "No imported models in ReplicatedStorage.Assets of " .. path)
fs.writeDir("assets/imported")
fs.writeFile("assets/imported/Assets.rbxm", roblox.serializeModel({ assets }))
print(`Saved {#assets:GetChildren()} models to assets/imported/Assets.rbxm`)
