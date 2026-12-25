--!strict
-- Boots the server and runs the player lifecycle described in docs/architecture.md.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = require(ReplicatedStorage:WaitForChild("Shared").Remotes)
local DataService = require(script.Parent.services.DataService)

type Life = { joining: boolean, loaded: boolean, ready: boolean, leaving: boolean, lastSnapshot: number }

local SERVICE_ORDER = {
	"DataService",
	"StatService",
	"EconomyService",
	"PlotService",
	"CodeService",
	"RebirthService",
	"CarryService",
	"PenService",
	"IncubatorService",
	"CombatTrapService",
	"DiggingService",
	"TrainingService",
	"MountTrailService",
	"MeteorBossService",
}
local SNAPSHOT_COOLDOWN = 0.1
local JOIN_GRACE_SECONDS = 5 -- how long leaving waits for a join hook that is still running
local SHUTDOWN_SECONDS = 27 -- Roblox stops the server after 30

local services: { [string]: any } = {}
local lives: { [Player]: Life } = {}
local shuttingDown = false

local function protect(label: string, callback: (...any) -> ...any, ...: any): (boolean, any)
	local ok, result = xpcall(callback, function(err)
		return debug.traceback(tostring(err), 2)
	end, ...)
	if not ok then
		warn(`[ServerInit] {label} failed: {result}`)
	end
	return ok, result
end

-- Runs an optional function of a service. Returns false if the service does not have it.
local function runHook(serviceName: string, hookName: string, ...: any): boolean
	local service = services[serviceName]
	local hook = if type(service) == "table" then service[hookName] else nil
	if type(hook) ~= "function" then
		return false
	end
	protect(`{serviceName}.{hookName}`, hook, ...)
	return true
end

local function onPlayerJoining(player: Player)
	if shuttingDown or lives[player] then
		return
	end
	local life: Life = { joining = true, loaded = false, ready = false, leaving = false, lastSnapshot = 0 }
	lives[player] = life
	life.loaded = DataService.load(player, function()
		return life.leaving
	end)
	if life.loaded then
		-- The plot has to exist before any other service looks for it.
		local assigned = runHook("PlotService", "assign", player)
		if not assigned then
			runHook("PlotService", "onPlayerReady", player)
		end
		for _, name in SERVICE_ORDER do
			if life.leaving then
				break
			end
			if name ~= "PlotService" or assigned then
				runHook(name, "onPlayerReady", player)
			end
			if name == "PenService" then
				DataService.markOfflineSettled(player)
			end
		end
		life.ready = not life.leaving
	end
	life.joining = false
end

local function onPlayerLeaving(player: Player)
	local life = lives[player]
	if not life or life.leaving then
		return
	end
	life.leaving = true
	life.ready = false
	local deadline = os.clock() + JOIN_GRACE_SECONDS
	while life.joining and os.clock() < deadline do
		task.wait()
	end
	if life.loaded then
		-- Without a separate release function, PlotService frees the plot in its own hook, so run that last.
		local plotService = services.PlotService
		local hasRelease = type(plotService) == "table" and type(plotService.release) == "function"
		for _, name in SERVICE_ORDER do
			if name ~= "PlotService" or hasRelease then
				runHook(name, "onPlayerLeaving", player)
			end
		end
		runHook("PlotService", if hasRelease then "release" else "onPlayerLeaving", player)
	end
	protect("DataService.release", DataService.release, player)
	lives[player] = nil
end

local function getSnapshot(player: Player): any
	local life = lives[player]
	if not life or not life.ready or os.clock() - life.lastSnapshot < SNAPSHOT_COOLDOWN then
		return nil
	end
	life.lastSnapshot = os.clock()
	return DataService.snapshot(player)
end

local function requireChild(folderName: string, moduleName: string): any
	local folder = script.Parent:FindFirstChild(folderName)
	local module = if folder then folder:FindFirstChild(moduleName) else nil
	if not (module and module:IsA("ModuleScript")) then
		warn(`[ServerInit] Missing module {folderName}/{moduleName}`)
		return nil
	end
	local ok, result = protect(`require {moduleName}`, require :: any, module)
	return if ok then result else nil
end

Remotes.func("GetSnapshot").OnServerInvoke = getSnapshot

local worldBuilder = requireChild("world", "WorldBuilder")
if worldBuilder then
	protect("WorldBuilder.build", worldBuilder.build)
end
for _, name in SERVICE_ORDER do
	services[name] = requireChild("services", name)
end
for _, name in SERVICE_ORDER do
	runHook(name, "init")
end
for _, name in SERVICE_ORDER do
	task.spawn(runHook, name, "start") -- spawned so that a loop in start() cannot block the rest
end

Players.PlayerAdded:Connect(onPlayerJoining)
Players.PlayerRemoving:Connect(onPlayerLeaving)
for _, player in Players:GetPlayers() do
	task.spawn(onPlayerJoining, player)
end

game:BindToClose(function()
	shuttingDown = true
	for player in table.clone(lives) do
		task.spawn(onPlayerLeaving, player)
	end
	local deadline = os.clock() + SHUTDOWN_SECONDS
	while (next(lives) ~= nil or not DataService.isIdle()) and os.clock() < deadline do
		task.wait(0.1)
	end
end)
