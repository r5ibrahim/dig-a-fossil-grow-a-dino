--!strict
-- Client cache of this player's PlayerData. Read-only for UI and controllers.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))

local ClientState = {}
local state: { [string]: any } = {}
local listeners: { [string]: { (any) -> () } } = {}
local ready = false

local function apply(patch: { [string]: any })
	for key, value in patch do
		state[key] = value
	end
	for key, value in patch do
		local callbacks = listeners[key]
		if callbacks then
			for _, callback in callbacks do
				task.spawn(callback, value)
			end
		end
	end
end

function ClientState.start() -- yields until the first snapshot arrives
	Remotes.event("StateUpdate").OnClientEvent:Connect(apply)
	while not ready do
		local ok, snapshot = pcall(function()
			return Remotes.func("GetSnapshot"):InvokeServer()
		end)
		if ok and snapshot then
			ready = true
			apply(snapshot)
		else
			task.wait(1)
		end
	end
end

function ClientState.get(key: string): any
	return state[key]
end

-- Calls back now if the value exists, then on every change.
function ClientState.observe(key: string, callback: (any) -> ())
	listeners[key] = listeners[key] or {}
	table.insert(listeners[key], callback)
	if state[key] ~= nil then
		task.spawn(callback, state[key])
	end
end

return ClientState
