--!strict
-- Low graphics mode: turns off shadows and post effects on this client and thins out particles.
-- Every original value is remembered and put back when the mode is switched off.
local Lighting = game:GetService("Lighting")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))

local PARTICLE_SCALE = 0.35

local GraphicsController = {}
local active = false
local globalShadows = Lighting.GlobalShadows
local connections: { RBXScriptConnection } = {}
-- Strong tables on purpose: weak ones drop live instances. Entries go when an instance leaves.
local effects: { [PostEffect]: boolean } = {}
local lights: { [Light]: boolean } = {}
local rates: { [ParticleEmitter]: number } = {}

local function reduce(instance: Instance)
	if instance:IsA("ParticleEmitter") then
		if rates[instance] == nil and instance.Rate > 0 then
			rates[instance] = instance.Rate
			instance.Rate *= PARTICLE_SCALE
		end
	elseif instance:IsA("Light") then
		if lights[instance] == nil and instance.Shadows then
			lights[instance] = true
			instance.Shadows = false
		end
	elseif instance:IsA("PostEffect") then
		if effects[instance] == nil and instance.Enabled then
			effects[instance] = true
			instance.Enabled = false
		end
	end
end

local function restore(instance: Instance)
	if instance:IsA("ParticleEmitter") then
		local rate = rates[instance]
		if rate then
			rates[instance] = nil
			instance.Rate = rate
		end
	elseif instance:IsA("Light") then
		if lights[instance] then
			lights[instance] = nil
			instance.Shadows = true
		end
	elseif instance:IsA("PostEffect") then
		if effects[instance] then
			effects[instance] = nil
			instance.Enabled = true
		end
	end
end

local function enable()
	globalShadows = Lighting.GlobalShadows
	Lighting.GlobalShadows = false
	for _, root in { Workspace, Lighting } :: { Instance } do -- the camera is inside Workspace
		table.insert(connections, root.DescendantAdded:Connect(reduce))
		table.insert(connections, root.DescendantRemoving:Connect(restore))
		for _, descendant in root:GetDescendants() do
			reduce(descendant)
		end
	end
end

local function disable()
	for _, connection in connections do
		connection:Disconnect()
	end
	table.clear(connections)
	Lighting.GlobalShadows = globalShadows
	for emitter in table.clone(rates) do
		restore(emitter)
	end
	for light in table.clone(lights) do
		restore(light)
	end
	for effect in table.clone(effects) do
		restore(effect)
	end
end

function GraphicsController.isLow(): boolean
	return active
end

function GraphicsController.start()
	ClientState.observe("settings", function(settings)
		local low = settings.lowGraphics == true
		if low == active then
			return
		end
		active = low
		if low then
			enable()
		else
			disable()
		end
	end)
end

return GraphicsController
