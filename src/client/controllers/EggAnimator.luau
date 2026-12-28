--!strict
-- Brings incubator eggs to life on this client. The server owns the eggs, so everything is an offset from the
-- place the server put them, and is undone when an egg leaves.
local CollectionService = game:GetService("CollectionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetLibrary = require(Shared:WaitForChild("assets"):WaitForChild("AssetLibrary"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local EggMotion = require(script.Parent:WaitForChild("EggMotion"))
local ModelRig = require(script.Parent:WaitForChild("ModelRig"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local TAG = "EggModel"
local RANGE, RANGE_LOW = 130, 60
local SCAN_SECONDS = 0.5
local EXCITED_AT = 0.7 -- share of the XP bar where hopping starts
local HATCH_MEMORY = 5 -- seconds a replaced egg still counts as the one being hatched
local EVOLVE_SETTLE = 0.8 -- seconds of spin and bounce after the pop

export type EggInfo = { tier: number, mutation: string, rest: CFrame }
type Entry = {
	model: Model,
	info: EggInfo,
	own: boolean,
	rank: number,
	rig: ModelRig.Rig?,
	near: boolean,
	posed: boolean,
	excite: number,
	hidden: boolean,
	label: BillboardGui?,
	stand: Part?, -- still, invisible part that carries the label
	seed: number,
}
type Evolve = { startedAt: number, old: ModelRig.Rig?, coat: Highlight?, hides: boolean }

local EggAnimator = { EVOLVE_POP = 0.75 } -- seconds from the event to the flash; FeedbackController waits for it
local localPlayer = Players.LocalPlayer
local entries: { [Instance]: Entry } = {}
local current: Entry? = nil -- this player's egg
local previous: { info: EggInfo, at: number }? = nil -- and the one it replaced
local fedAt = -math.huge
local evolve: Evolve? = nil
local sceneHides = false

local function isLow(): boolean
	local settings = ClientState.get("settings")
	return settings ~= nil and settings.lowGraphics == true
end

local function setHidden(entry: Entry, hidden: boolean)
	if entry.hidden == hidden or not entry.rig then
		return
	end
	entry.hidden = hidden
	for _, part in entry.rig.parts do
		part.LocalTransparencyModifier = if hidden then 1 else 0
	end
	if entry.label then
		entry.label.Enabled = not hidden
	end
end

local function newStand(): Part
	local stand = Instance.new("Part")
	stand.Name = "EggLabelStand"
	stand.Anchored = true
	stand.CanCollide = false
	stand.CanTouch = false
	stand.CanQuery = false
	stand.Transparency = 1
	stand.Size = Vector3.one * 0.2
	stand.Parent = Workspace
	return stand
end

-- The label would shake with the egg, so it hangs on a part that stays put.
local function holdLabel(entry: Entry, rig: ModelRig.Rig)
	local label = rig.root:FindFirstChild("EggLabel")
	if not label or not label:IsA("BillboardGui") then
		return
	end
	local stand = entry.stand or newStand()
	entry.stand = stand
	stand.Position = (rig.rest * rig.rootOffset).Position + Vector3.new(0, EggMotion.lift(entry.rank) * 1.3, 0)
	label.Adornee = stand
	entry.label = label
end

local function release(entry: Entry)
	setHidden(entry, false)
	local rig = entry.rig
	if rig then
		ModelRig.restore(rig)
		if entry.label then
			entry.label.Adornee = rig.root
		end
	end
	if entry.stand then
		entry.stand:Destroy()
	end
	entry.rig, entry.stand, entry.label, entry.posed = nil, nil, nil, false
end

-- How full the XP bar is. The label is the only place the server shows it for other players' eggs.
local function readExcite(entry: Entry): number
	local bar = entry.label and entry.label:FindFirstChild("XpBar", true)
	local fill = bar and bar:FindFirstChild("Fill")
	if not fill or not fill:IsA("GuiObject") then
		return 0
	end
	return math.clamp((fill.Size.X.Scale - EXCITED_AT) / (1 - EXCITED_AT), 0, 1)
end

local function scan()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local range = if isLow() then RANGE_LOW else RANGE
	for _, entry in entries do
		local rig = entry.rig
		if rig and ModelRig.countParts(entry.model) ~= #rig.parts then
			release(entry) -- parts streamed in or out
			rig = nil
		end
		if not rig then
			rig = ModelRig.capture(entry.model)
			entry.rig = rig
		end
		if rig then
			entry.info.rest = rig.rest
			holdLabel(entry, rig)
			entry.near = (rig.rest.Position - camera.CFrame.Position).Magnitude <= range
			entry.excite = readExcite(entry)
		end
	end
end

local function endEvolve()
	local state = evolve
	evolve = nil
	if state and state.old then
		state.old.model:Destroy() -- the coat goes with it
	end
end

-- Old egg winds up; at the pop the new egg takes over, still spinning. Returns yaw and scale for the live egg.
local function stepEvolve(state: Evolve, now: number): (number, number)
	local elapsed = now - state.startedAt
	local pop = EggAnimator.EVOLVE_POP
	if elapsed < pop then
		local alpha = elapsed / pop
		local yaw = alpha ^ 3 * 26
		local size = 1 + math.sin(alpha * math.pi) * 0.15 - alpha ^ 4 * 0.45
		if state.old then
			local lift = CFrame.new(0, alpha ^ 2 * 0.9, 0) * CFrame.Angles(0, yaw, 0)
			ModelRig.pose(state.old, state.old.rest * lift, Vector3.new(size, size * (1 + alpha * 0.2), size))
			if state.coat then
				state.coat.FillTransparency = 1 - alpha ^ 2
			end
		end
		return yaw, size
	end
	if state.old then
		state.old.model:Destroy()
		state.old, state.coat = nil, nil
	end
	state.hides = false
	local alpha = (elapsed - pop) / EVOLVE_SETTLE
	if alpha >= 1 then
		endEvolve()
		return 0, 1
	end
	local left = 1 - alpha
	return left ^ 3 * 14, 1 + math.sin(alpha * math.pi * 3) * 0.28 * left ^ 2
end

local function animate()
	local now = os.clock()
	local calm = GuiService.ReducedMotionEnabled
	local low = isLow()
	local evolveYaw, evolveScale = 0, 1
	if evolve then
		evolveYaw, evolveScale = stepEvolve(evolve, now)
	end
	for _, entry in entries do
		local rig = entry.rig
		if not rig then
			continue
		end
		if ModelRig.followServer(rig) then
			holdLabel(entry, rig)
		end
		local own = entry == current
		setHidden(entry, own and (sceneHides or (evolve ~= nil and evolve.hides)))
		if not entry.near or entry.hidden then
			if entry.posed then
				entry.posed = false
				ModelRig.restore(rig)
			end
			continue
		end
		entry.posed = true
		local moves = EggMotion.idle(entry.info.tier, entry.rank, now + entry.seed, entry.excite, calm)
		local swell, stretch = moves.swell, moves.stretch
		local offset, size = moves.offset, 1
		if low then
			swell, stretch = 0, 0 -- resizing parts is the expensive bit
		end
		if own and not calm then
			stretch += EggMotion.gulp(now - fedAt)
			offset *= CFrame.Angles(0, evolveYaw, 0)
			size = evolveScale
		end
		local wide = (1 + swell - stretch * 0.5) * size
		ModelRig.pose(rig, rig.rest * offset, Vector3.new(wide, (1 + swell + stretch) * size, wide))
	end
end

local function numberOf(instance: Instance, name: string): number
	local value = instance:GetAttribute(name)
	return if type(value) == "number" then value else 0
end

local function track(instance: Instance)
	if entries[instance] or not instance:IsA("Model") then
		return
	end
	local tier = math.max(1, numberOf(instance, "Tier"))
	local mutation = instance:GetAttribute("Mutation")
	local look = RarityLook.egg(tier)
	local entry: Entry = {
		model = instance,
		info = {
			tier = tier,
			mutation = if type(mutation) == "string" then mutation else "Normal",
			rest = instance:GetPivot(),
		},
		own = numberOf(instance, "OwnerUserId") == localPlayer.UserId,
		rank = if look then look.rank else 1,
		rig = nil,
		near = false,
		posed = false,
		excite = 0,
		hidden = false,
		label = nil,
		stand = nil,
		seed = math.random() * 100,
	}
	entries[instance] = entry
	if entry.own then
		if current then
			previous = { info = current.info, at = os.clock() }
		end
		current = entry
	end
	scan()
end

local function untrack(instance: Instance)
	local entry = entries[instance]
	if not entry then
		return
	end
	entries[instance] = nil
	release(entry)
	if entry == current then
		current = nil
		previous = { info = entry.info, at = os.clock() }
	end
end

local function clonedOldEgg(info: EggInfo): (ModelRig.Rig?, Highlight?)
	local model = AssetLibrary.egg(info.tier)
	local rig = ModelRig.puppet(model)
	if not rig then
		model:Destroy()
		return nil, nil
	end
	rig.rest = info.rest
	local coat = Instance.new("Highlight")
	coat.DepthMode = Enum.HighlightDepthMode.Occluded
	coat.FillColor = Color3.new(1, 1, 1)
	coat.FillTransparency = 1
	coat.OutlineTransparency = 1
	coat.Parent = model
	ModelRig.pose(rig, rig.rest, Vector3.one)
	model.Parent = Workspace
	return rig, coat
end

local function onEggFed(result: { xp: number, tier: number, mutation: string, evolved: boolean })
	fedAt = os.clock()
	endEvolve()
	if not result.evolved or GuiService.ReducedMotionEnabled then
		return
	end
	-- The server has normally swapped the egg by now, so the old one is rebuilt for its last spin.
	local old: ModelRig.Rig?, coat: Highlight? = nil, nil
	local last = previous
	local swapped = current ~= nil and current.info.tier == result.tier
	if swapped and last and os.clock() - last.at < HATCH_MEMORY then
		old, coat = clonedOldEgg(last.info)
	end
	evolve = { startedAt = os.clock(), old = old, coat = coat, hides = old ~= nil }
end

-- The egg a Hatched event is about. The server may or may not have replaced it with the starter egg already.
function EggAnimator.takeHatched(): EggInfo?
	endEvolve()
	local last, now = previous, current
	previous = nil
	local isStarter = now == nil or (now.info.tier == 1 and now.info.mutation == "Normal")
	if isStarter and last and os.clock() - last.at < HATCH_MEMORY then
		return last.info
	end
	return if now then now.info else nil
end

-- Hides this player's real egg while a scene plays on top of it.
function EggAnimator.setSceneHides(hides: boolean)
	sceneHides = hides
end

function EggAnimator.start()
	CollectionService:GetInstanceAddedSignal(TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(TAG):Connect(untrack)
	for _, instance in CollectionService:GetTagged(TAG) do
		track(instance)
	end
	Remotes.event("EggFed").OnClientEvent:Connect(onEggFed)
	RunService.PreRender:Connect(animate)
	while true do
		task.wait(SCAN_SECONDS)
		scan()
	end
end

return EggAnimator
