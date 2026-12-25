--!strict
-- Plot ownership, signs, spawning at the base, and the Teleport remote.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local GameConfig = require(Shared.GameConfig)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)

type ActionResult = Types.ActionResult

local TELEPORT_COOLDOWN = 2
local HEIGHT_ABOVE_TARGET = 4
local FREE_SIGN_TEXT = "Empty Base"

local PlotService = {}

local owners: { [number]: Player } = {}
local plotIndexes: { [Player]: number } = {}
local characterConnections: { [Player]: RBXScriptConnection } = {}
local lastTeleport: { [Player]: number } = {}

local function result(ok: boolean, message: string): ActionResult
	return { ok = ok, message = message }
end

local function worldChild(folderName: string, childName: string): Instance?
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild(folderName)
	return folder and folder:FindFirstChild(childName)
end

local function findPlot(index: number): Model?
	local plot = worldChild("Plots", `Plot_{index}`)
	return if plot and plot:IsA("Model") then plot else nil
end

local function findPart(parent: Instance?, name: string): BasePart?
	local part = parent and parent:FindFirstChild(name)
	return if part and part:IsA("BasePart") then part else nil
end

local function createSignLabel(sign: BasePart, face: Enum.NormalId)
	local gui = Instance.new("SurfaceGui")
	gui.Name = `OwnerGui{face.Name}`
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 50

	local label = Instance.new("TextLabel")
	label.Name = "OwnerLabel"
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.FredokaOne
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextScaled = true
	label.Parent = gui

	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 4
	stroke.Color = Color3.fromRGB(45, 30, 20)
	stroke.Parent = label

	gui.Parent = sign
end

local function setSignText(plot: Model, text: string)
	local sign = findPart(plot, "Sign")
	if not sign then
		return
	end
	if not sign:FindFirstChildWhichIsA("SurfaceGui") then
		-- Label both broad faces so the sign reads from either side.
		if sign.Size.X < sign.Size.Z then
			createSignLabel(sign, Enum.NormalId.Left)
			createSignLabel(sign, Enum.NormalId.Right)
		else
			createSignLabel(sign, Enum.NormalId.Front)
			createSignLabel(sign, Enum.NormalId.Back)
		end
	end
	for _, child in sign:GetChildren() do
		if child:IsA("SurfaceGui") then
			local label = child:FindFirstChildWhichIsA("TextLabel", true)
			if label then
				label.Text = text
			end
		end
	end
end

local function moveCharacter(player: Player, character: Model, target: BasePart)
	local look = target.CFrame.LookVector * Vector3.new(1, 0, 1)
	local facing = if look.Magnitude > 0.01 then look.Unit else -Vector3.zAxis
	local position = target.Position + Vector3.yAxis * (target.Size.Y / 2 + HEIGHT_ABOVE_TARGET)

	if Workspace.StreamingEnabled then
		task.spawn(function()
			pcall(player.RequestStreamAroundAsync, player, position, 5)
		end)
	end
	local root = character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		root.AssemblyLinearVelocity = Vector3.zero
		root.AssemblyAngularVelocity = Vector3.zero
	end
	character:PivotTo(CFrame.lookAlong(position, facing))
end

local function placeAtBase(player: Player, character: Model)
	local root = character:WaitForChild("HumanoidRootPart", 10)
	if not root then
		return
	end
	task.wait() -- let the engine finish its own spawn placement first
	if player.Character ~= character or not character:IsDescendantOf(Workspace) then
		return
	end
	local spawnPart = findPart(PlotService.getPlot(player), "Spawn")
	if spawnPart then
		moveCharacter(player, character, spawnPart)
	end
end

local function assign(player: Player)
	if plotIndexes[player] then
		return
	end
	for index = 1, GameConfig.World.plotCount do
		local plot = findPlot(index)
		if plot and not owners[index] then
			owners[index] = player
			plotIndexes[player] = index
			plot:SetAttribute("OwnerUserId", player.UserId)
			setSignText(plot, `{player.DisplayName}'s Base`)
			return
		end
	end
	warn(`[PlotService] No free plot for {player.Name}`)
end

function PlotService.getPlot(player: Player): Model?
	local index = plotIndexes[player]
	return if index then findPlot(index) else nil
end

function PlotService.getOwner(plotIndex: number): Player?
	return owners[plotIndex]
end

-- Safe to call more than once.
function PlotService.release(player: Player)
	local index = plotIndexes[player]
	if not index then
		return
	end
	plotIndexes[player] = nil
	owners[index] = nil
	local plot = findPlot(index)
	if plot then
		plot:SetAttribute("OwnerUserId", 0)
		setSignText(plot, FREE_SIGN_TEXT)
	end
end

local function deepestEntry(strength: number): (BasePart?, string)
	for index = #GameConfig.Zones, 1, -1 do
		local zone = GameConfig.Zones[index]
		if strength >= zone.strengthReq then
			local entry = findPart(worldChild("Zones", `Zone_{zone.id}`), "Entry")
			if entry then
				return entry, zone.name
			end
		end
	end
	return nil, ""
end

local function teleport(player: Player, destination: unknown): ActionResult
	if destination ~= "Base" and destination ~= "DigSite" then
		return result(false, "You can't teleport there.")
	end
	local data = DataService.get(player)
	if not data then
		return result(false, "Your data is still loading.")
	end
	if player:GetAttribute("Carrying") then
		return result(false, "You can't teleport while carrying loot!")
	end
	local trapped = player:GetAttribute("Trapped")
	if trapped and trapped ~= 0 then
		return result(false, "You're trapped!")
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not character or not humanoid or humanoid.Health <= 0 or not character:IsDescendantOf(Workspace) then
		return result(false, "Wait until you respawn.")
	end
	local now = os.clock()
	local last = lastTeleport[player]
	if last and now - last < TELEPORT_COOLDOWN then
		return result(false, "Teleport is recharging.")
	end

	local target: BasePart?
	local placeName = "your base"
	if destination == "Base" then
		target = findPart(PlotService.getPlot(player), "Spawn")
	else
		target, placeName = deepestEntry(data.strength)
	end
	if not target then
		return result(false, "That place isn't available right now.")
	end
	lastTeleport[player] = now
	moveCharacter(player, character, target)
	return result(true, `Welcome to {placeName}!`)
end

function PlotService.init()
	Remotes.func("Teleport").OnServerInvoke = teleport
	for index = 1, GameConfig.World.plotCount do
		local plot = findPlot(index)
		if plot then
			setSignText(plot, FREE_SIGN_TEXT)
		end
	end
end

function PlotService.onPlayerReady(player: Player)
	if player.Parent ~= Players or characterConnections[player] then
		return
	end
	assign(player)
	characterConnections[player] = player.CharacterAdded:Connect(function(character)
		placeAtBase(player, character)
	end)
	local character = player.Character
	if character then
		task.spawn(placeAtBase, player, character)
	end
end

function PlotService.onPlayerLeaving(player: Player)
	local connection = characterConnections[player]
	if connection then
		connection:Disconnect()
		characterConnections[player] = nil
	end
	lastTeleport[player] = nil
	-- Deferred so services later in the leave order can still look up the plot.
	task.defer(PlotService.release, player)
end

return PlotService
