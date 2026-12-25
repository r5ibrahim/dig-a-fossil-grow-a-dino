--!strict
-- Owned dinos: spawning, wandering, labels, passive income, offline earnings, selling and pen slots.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local AssetLibrary = require(Shared.assets.AssetLibrary)
local GameConfig = require(Shared.GameConfig)
local RarityLook = require(Shared.RarityLook)
local Remotes = require(Shared.Remotes)
local Types = require(Shared.Types)
local DataService = require(script.Parent.DataService)
local EconomyService = require(script.Parent.EconomyService)
local PlotService = require(script.Parent.PlotService)
local StatService = require(script.Parent.StatService)

local STEP_SECONDS = 0.1
local TURN_RATE = 3 -- radians per second
local ARRIVE_DISTANCE = 1
local REMOTE_COOLDOWN = 0.25
local OFFLINE_NOTICE_SECONDS = 60 -- shorter absences are paid silently

-- Positions are local to PenArea (x, z), so rotated plots need no special handling.
type Actor = {
	model: Model,
	record: Types.DinoRecord,
	incomeLabel: TextLabel,
	x: number,
	z: number,
	yaw: number,
	limitX: number,
	limitZ: number,
	targetX: number,
	targetZ: number,
	speed: number,
	idleUntil: number,
	moving: boolean,
}
type Pen = { area: BasePart?, actors: { [string]: Actor }, cashMult: number, lastRequest: number }

local PenService = {}
local pens: { [Player]: Pen } = {}
local random = Random.new()

local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx" }
local function compact(value: number): string
	local index = 1
	while value >= 1000 and index < #SUFFIXES do
		value /= 1000
		index += 1
	end
	return if index == 1 then tostring(math.floor(value)) else string.format("%.1f%s", value, SUFFIXES[index])
end

local function readable(color: Color3): Color3 -- lifts near-black colours so they show on the dark stroke
	local _, _, brightness = color:ToHSV()
	return if brightness < 0.5 then color:Lerp(Color3.new(1, 1, 1), 0.55) else color
end

local function addLine(parent: Instance, order: number, height: number, text: string, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, height)
	label.LayoutOrder = order
	label.FontFace = Font.fromEnum(Enum.Font.FredokaOne)
	label.TextScaled = true
	label.Text = text
	label.TextColor3 = readable(color)
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 1.5
	stroke.Color = Color3.fromRGB(25, 20, 35)
	stroke.Parent = label
	label.Parent = parent
	return label
end

local function addLabel(model: Model, root: BasePart, record: Types.DinoRecord, def: Types.DinoDef): TextLabel
	local bounds, size = model:GetBoundingBox()
	local gui = Instance.new("BillboardGui")
	gui.Name = "DinoLabel"
	gui.Size = UDim2.fromScale(7, 2.4)
	gui.StudsOffsetWorldSpace = Vector3.new(0, bounds.Position.Y + size.Y / 2 - root.Position.Y + 1.6, 0)
	gui.MaxDistance = 80
	gui.LightInfluence = 0
	gui.Adornee = root
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.VerticalAlignment = Enum.VerticalAlignment.Bottom
	layout.Parent = gui

	local traits = {}
	if record.size ~= "Normal" then
		table.insert(traits, record.size)
	end
	if record.mutation ~= "Normal" then
		table.insert(traits, record.mutation)
	end
	if #traits > 0 then
		addLine(gui, 1, 0.28, table.concat(traits, " "), GameConfig.mutation(record.mutation).color)
	end
	addLine(gui, 2, 0.4, def.name, GameConfig.RarityColors[def.rarity])
	local income = addLine(gui, 3, 0.32, "", Color3.fromRGB(110, 255, 120))
	gui.Parent = root
	return income
end

local function setIncomeText(actor: Actor, cashMult: number)
	actor.incomeLabel.Text = `${compact(GameConfig.dinoIncome(actor.record) * cashMult)}/s`
end

local function findPenArea(player: Player): BasePart?
	local plot = PlotService.getPlot(player)
	local area = plot and plot:FindFirstChild("PenArea")
	return if area and area:IsA("BasePart") then area else nil
end

local function dinoFolder(): Instance
	local world = workspace:FindFirstChild("World")
	return (world and world:FindFirstChild("Dinos")) or workspace
end

local function place(area: BasePart, actor: Actor)
	local offset = CFrame.new(actor.x, area.Size.Y / 2, actor.z) * CFrame.Angles(0, actor.yaw, 0)
	actor.model:PivotTo(area.CFrame * offset)
end

local function spawnActor(player: Player, area: BasePart, record: Types.DinoRecord): Actor
	local def = GameConfig.DinoById[record.id]
	local model: Model = AssetLibrary.dino(def.archetype, def.color, def.accent, record.id)
	model:ScaleTo(model:GetScale() * GameConfig.size(record.size).scale)
	local root = assert(model.PrimaryPart, `Dino model {def.archetype} has no PrimaryPart`)
	model.Name = `Dino_{record.uid}`
	model:SetAttribute("OwnerUserId", player.UserId)
	model:SetAttribute("DinoId", record.id)
	model:SetAttribute("Mutation", record.mutation)
	model:SetAttribute("Size", record.size)
	model:SetAttribute("Moving", false)

	local extents = model:GetExtentsSize()
	local margin = math.max(extents.X, extents.Z) / 2
	local limitX = math.max(area.Size.X / 2 - margin, 0)
	local limitZ = math.max(area.Size.Z / 2 - margin, 0)
	local x, z = random:NextNumber(-limitX, limitX), random:NextNumber(-limitZ, limitZ)
	local actor: Actor = {
		model = model,
		record = record,
		incomeLabel = addLabel(model, root, record, def),
		x = x,
		z = z,
		yaw = random:NextNumber(-math.pi, math.pi),
		limitX = limitX,
		limitZ = limitZ,
		targetX = x,
		targetZ = z,
		speed = random:NextNumber(3.5, 6),
		idleUntil = os.clock() + random:NextNumber(0.5, 3),
		moving = false,
	}
	place(area, actor)
	model:AddTag("DinoModel")
	RarityLook.mark(model, "Dino", RarityLook.dino(record.id))
	if record.mutation ~= "Normal" then
		model:AddTag("MutationVfx")
	end
	model.Parent = dinoFolder()
	return actor
end

local function setMoving(actor: Actor, moving: boolean)
	if actor.moving ~= moving then
		actor.moving = moving
		actor.model:SetAttribute("Moving", moving)
	end
end

local function stepActor(area: BasePart, actor: Actor, now: number, dt: number)
	if now < actor.idleUntil then
		return
	end
	if not actor.moving then
		actor.targetX = random:NextNumber(-actor.limitX, actor.limitX)
		actor.targetZ = random:NextNumber(-actor.limitZ, actor.limitZ)
	end
	local dx, dz = actor.targetX - actor.x, actor.targetZ - actor.z
	local distance = math.sqrt(dx * dx + dz * dz)
	if distance < ARRIVE_DISTANCE then
		setMoving(actor, false)
		actor.idleUntil = now + random:NextNumber(2, 6)
		return
	end
	setMoving(actor, true)
	local turn = (math.atan2(-dx, -dz) - actor.yaw + math.pi) % (2 * math.pi) - math.pi
	actor.yaw += math.clamp(turn, -TURN_RATE * dt, TURN_RATE * dt)
	-- Slow down while facing away from the target, so dinos turn on the spot instead of orbiting it.
	local travel = math.min(actor.speed * dt * math.max(math.cos(turn), 0), distance)
	actor.x = math.clamp(actor.x - math.sin(actor.yaw) * travel, -actor.limitX, actor.limitX)
	actor.z = math.clamp(actor.z - math.cos(actor.yaw) * travel, -actor.limitZ, actor.limitZ)
	place(area, actor)
end

local function stepAll(dt: number)
	local now = os.clock()
	for _, pen in pens do
		local area = pen.area
		if area then
			for _, actor in pen.actors do
				stepActor(area, actor, now, dt)
			end
		end
	end
end

local function totalIncome(data: Types.PlayerData): number
	local total = 0
	for _, record in data.dinos do
		total += GameConfig.dinoIncome(record)
	end
	return total
end

local function payIncome(player: Player, pen: Pen)
	local data: Types.PlayerData? = DataService.get(player)
	if not data then
		return
	end
	local cashMult = StatService.cashMultiplier(player)
	if cashMult ~= pen.cashMult or not pen.area then
		PenService.refresh(player)
	end
	local income = totalIncome(data)
	if income > 0 then
		EconomyService.addCash(player, income, true)
	end
end

local function payOffline(player: Player, data: Types.PlayerData)
	local now = os.time()
	local away = if data.lastSeen > 0 then now - data.lastSeen else 0
	local seconds = math.clamp(away, 0, GameConfig.Pen.offlineCapSeconds)
	data.lastSeen = now
	local base = math.floor(totalIncome(data) * seconds * GameConfig.Pen.offlineRate)
	if base <= 0 then
		return
	end
	local amount = EconomyService.addCash(player, base, true)
	if seconds >= OFFLINE_NOTICE_SECONDS then
		Remotes.event("OfflineEarnings"):FireClient(player, amount, seconds)
	end
end

local function takeRequest(player: Player): Types.PlayerData? -- nil when not ready or calling too fast
	local pen = pens[player]
	local now = os.clock()
	if not pen or now - pen.lastRequest < REMOTE_COOLDOWN then
		return nil
	end
	pen.lastRequest = now
	return DataService.get(player)
end

local function sellDino(player: Player, dinoUid: unknown): Types.ActionResult
	if typeof(dinoUid) ~= "string" or #dinoUid > 64 then
		return { ok = false, message = "Invalid dino." }
	end
	local data = takeRequest(player)
	if not data then
		return { ok = false, message = "Slow down!" }
	end
	for index, record in data.dinos do
		if record.uid == dinoUid then
			table.remove(data.dinos, index)
			DataService.changed(player, "dinos")
			local amount = EconomyService.addCash(player, GameConfig.dinoSellValue(record), true)
			PenService.refresh(player)
			local def = GameConfig.DinoById[record.id]
			return { ok = true, message = `Sold {if def then def.name else "dino"} for ${compact(amount)}` }
		end
	end
	return { ok = false, message = "You don't own that dino." }
end

local function buyPenSlot(player: Player): Types.ActionResult
	local data = takeRequest(player)
	if not data then
		return { ok = false, message = "Slow down!" }
	end
	if data.penSlots >= GameConfig.Pen.maxSlots then
		return { ok = false, message = "Your pen is already at its maximum size." }
	end
	local cost = GameConfig.penSlotCost(data.penSlots)
	if not EconomyService.trySpend(player, cost) then
		return { ok = false, message = `You need ${compact(cost)} for another slot.` }
	end
	data.penSlots += 1
	DataService.changed(player, "penSlots")
	return { ok = true, message = `Pen expanded to {data.penSlots} slots!` }
end

function PenService.isFull(player: Player): boolean
	local data: Types.PlayerData? = DataService.get(player)
	return not data or #data.dinos >= data.penSlots
end

function PenService.addDino(player: Player, record: Types.DinoRecord): boolean
	local data: Types.PlayerData? = DataService.get(player)
	if not data or not GameConfig.DinoById[record.id] or PenService.isFull(player) then
		return false
	end
	table.insert(data.dinos, record)
	local seen = data.index[record.id] or {}
	seen[record.mutation] = true
	data.index[record.id] = seen
	DataService.changed(player, "dinos", "index")
	PenService.refresh(player)
	return true
end

-- Makes the spawned dinos and their labels match the player's data.
function PenService.refresh(player: Player)
	local pen = pens[player]
	local data: Types.PlayerData? = DataService.get(player)
	if not pen or not data then
		return
	end
	pen.cashMult = StatService.cashMultiplier(player)
	local area = pen.area or findPenArea(player)
	pen.area = area
	local owned: { [string]: boolean } = {}
	for _, record in data.dinos do
		owned[record.uid] = true
		if area and not pen.actors[record.uid] and GameConfig.DinoById[record.id] then
			-- A broken model must not abort the caller: the dino is already saved at this point.
			local ok, result = pcall(spawnActor, player, area, record)
			if ok then
				pen.actors[record.uid] = result
			else
				warn(`[PenService] could not spawn {record.id}: {result}`)
			end
		end
	end
	for uid, actor in pen.actors do
		if owned[uid] then
			setIncomeText(actor, pen.cashMult)
		else
			actor.model:Destroy()
			pen.actors[uid] = nil
		end
	end
end

function PenService.init()
	Remotes.func("SellDino").OnServerInvoke = sellDino
	Remotes.func("BuyPenSlot").OnServerInvoke = buyPenSlot
end

local function reportError(err: unknown) -- one bad dino or player must not stop the shared loops
	warn(`[PenService] {err}`)
end

function PenService.start()
	task.spawn(function()
		while true do
			xpcall(stepAll, reportError, math.min(task.wait(STEP_SECONDS), 0.5))
		end
	end)
	task.spawn(function()
		while true do
			task.wait(1)
			for player, pen in table.clone(pens) do
				xpcall(payIncome, reportError, player, pen)
			end
		end
	end)
end

function PenService.onPlayerReady(player: Player)
	local data: Types.PlayerData? = DataService.get(player)
	if not data then
		return
	end
	pens[player] = { area = nil, actors = {}, cashMult = 1, lastRequest = 0 }
	PenService.refresh(player)
	payOffline(player, data)
end

function PenService.onPlayerLeaving(player: Player)
	local pen = pens[player]
	pens[player] = nil
	if pen then
		for _, actor in pen.actors do
			actor.model:Destroy()
		end
	end
end

return PenService
