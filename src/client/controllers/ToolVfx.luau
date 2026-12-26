--!strict
-- Every tool's own effects: swing trail, hit sparks and chips, break burst and camera kick, plus the drill's
-- spiral, the laser's beam and the jackhammer's shockwaves. Looks are in ToolLooks. Other players' tools show
-- too, thinner and only nearby. RarityVfx leaves tools alone.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local FxKit = require(script.Parent:WaitForChild("FxKit"))
local MeteorInfo = require(script.Parent:WaitForChild("MeteorInfo"))
local PoseController = require(script.Parent:WaitForChild("PoseController"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local ToolLooks = require(script.Parent:WaitForChild("ToolLooks"))
local VfxController = require(script.Parent:WaitForChild("VfxController"))

local OTHERS_RANGE = 90
local OTHERS_SHARE = 0.4 -- of the particles and chips
local IDLE_RANGE = 90
local SCAN_SECONDS = 0.5
local MAX_SCORCHES = 8
local MAX_SWIRLS = 3
local v = Vector3.new
local rgb = Color3.fromRGB
local WHITE = Color3.new(1, 1, 1)

type Orbiter = { attachment: Attachment, angle: number, offset: number }
type Held = {
	model: Instance,
	id: string,
	host: BasePart,
	grip: CFrame, -- the grip and the tip, both relative to host
	tip: CFrame,
	length: number,
	trail: Trail,
	trailUntil: number,
	spiral: { Orbiter },
	spiralTrails: { Trail },
	drillUntil: number,
	dust: ParticleEmitter?,
	idle: ParticleEmitter?,
	light: PointLight?,
	extras: { Instance },
}
type LaserSlot = { from: Attachment, to: Attachment, outer: Beam, core: Beam, turn: number }
type Strike = { userId: number, id: string, position: Vector3, normal: Vector3, at: number }

local ToolVfx = {}
local localPlayer = Players.LocalPlayer
local tracked: { [Instance]: boolean } = {}
local held: { [Instance]: Held } = {}
local strikes: { [string]: Strike } = {} -- last hit on each meteor, for the break burst
local lasers: { [number]: LaserSlot } = {}
local scorches = 0
local swirls = 0

local function toolId(model: Instance): string
	local id = model:GetAttribute("VfxTool")
	return if type(id) == "string" and ToolLooks.TOOLS[id] then id else ToolLooks.DEFAULT
end

local function attach(record: Held, offset: CFrame): Attachment
	local attachment = Instance.new("Attachment")
	attachment.CFrame = offset
	attachment.Parent = record.host
	table.insert(record.extras, attachment)
	return attachment
end

local function newTrail(record: Held, from: Attachment, to: Attachment, spec: ToolLooks.Trail): Trail
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = from, to
	trail.Color = ColorSequence.new(spec.color, spec.accent)
	trail.Transparency = NumberSequence.new(spec.clear, 1)
	trail.Lifetime = spec.life
	trail.LightEmission = spec.light
	trail.LightInfluence = 0
	trail.FaceCamera = true
	trail.Enabled = false
	trail.Parent = record.host
	table.insert(record.extras, trail)
	return trail
end

local function release(model: Instance)
	local record = held[model]
	if record then
		held[model] = nil
		for _, extra in record.extras do
			extra:Destroy()
		end
	end
end

-- Finds the business end of a held tool and hangs the trail (and the drill's spiral) on it.
local function equip(model: Instance): Held?
	local existing = held[model]
	if existing and existing.host:IsDescendantOf(model) then
		return existing
	end
	release(model)
	if not model:IsA("Model") then
		return nil
	end
	local grip = model:GetPivot()
	local host: BasePart? = nil
	local reach = 0
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			if not host or part.Size.Magnitude > host.Size.Magnitude then
				host = part
			end
			local half, frame = part.Size / 2, part.CFrame
			local up = grip.UpVector
			local top = (frame.Position - grip.Position):Dot(up)
				+ math.abs(frame.RightVector:Dot(up)) * half.X
				+ math.abs(frame.UpVector:Dot(up)) * half.Y
				+ math.abs(frame.LookVector:Dot(up)) * half.Z
			reach = math.max(reach, top)
		end
	end
	if not host or reach <= 0 then
		return nil -- not here yet
	end
	local id = toolId(model)
	local look = ToolLooks.TOOLS[id]
	local tip = host.CFrame:ToObjectSpace(grip * CFrame.new(0, reach, 0))
	local gripLocal = host.CFrame:ToObjectSpace(grip)
	local record = {
		model = model,
		id = id,
		host = host,
		grip = gripLocal,
		tip = tip,
		length = reach,
		trailUntil = 0,
		spiral = {},
		spiralTrails = {},
		drillUntil = 0,
		extras = {},
	} :: any
	local outer = attach(record, tip)
	local inner = attach(record, gripLocal * CFrame.new(0, reach * (1 - look.trail.reach), 0))
	record.trail = newTrail(record, outer, inner, look.trail)

	if look.special == "drill" then
		for arm = 0, 1 do
			local a, b = attach(record, tip), attach(record, tip)
			local spec = table.clone(look.trail)
			spec.color = if arm == 0 then look.accent else look.color
			spec.accent = spec.color
			spec.life, spec.clear = 0.22, 0.05
			table.insert(record.spiralTrails, newTrail(record, a, b, spec))
			table.insert(record.spiral, { attachment = a, angle = arm * math.pi, offset = 0.18 })
			table.insert(record.spiral, { attachment = b, angle = arm * math.pi, offset = -0.18 })
		end
		local dust = Instance.new("ParticleEmitter")
		dust.Texture = FxKit.TEXTURES.smoke
		dust.Color = ColorSequence.new(look.accent, look.color)
		dust.Rate = 16
		dust.Lifetime = NumberRange.new(0.35, 0.6)
		dust.Speed = NumberRange.new(2, 5)
		dust.SpreadAngle = Vector2.new(180, 180)
		dust.Size = NumberSequence.new(0.8, 0.2)
		dust.Transparency = NumberSequence.new(0.3, 1)
		dust.Enabled = false
		dust.Parent = outer
		record.dust = dust
	end

	local idle = look.idle
	if idle then
		local glint = Instance.new("ParticleEmitter")
		glint.Texture = FxKit.TEXTURES[idle.texture]
		glint.Color = ColorSequence.new(look.color, look.accent)
		glint.Rate = idle.rate
		glint.Lifetime = NumberRange.new(0.4, 0.8)
		glint.Speed = NumberRange.new(0.2, 1)
		glint.SpreadAngle = Vector2.new(180, 180)
		glint.Size = NumberSequence.new(idle.size, 0)
		glint.LightEmission = 1
		glint.LightInfluence = 0
		glint.Enabled = false
		glint.Parent = outer
		record.idle = glint
		if idle.light > 0 then
			local light = Instance.new("PointLight")
			light.Color = look.color
			light.Brightness = idle.light
			light.Range = 8 + idle.light * 2
			light.Enabled = false
			light.Parent = outer
			record.light = light
		end
	end
	held[model] = record
	return record
end

local function heldBy(userId: number): Held?
	local player = Players:GetPlayerByUserId(userId)
	local character = if player then player.Character else nil
	local model = if character then character:FindFirstChild("HeldItem") else nil
	return if model then equip(model) else nil
end

local function tipPosition(record: Held): Vector3
	return (record.host.CFrame * record.tip).Position
end

local function onSwing(userId: number, kind: PoseController.SwingKind, length: number)
	local record = heldBy(userId)
	-- The local swing is played at once, before the hand may have changed: only use the matching item.
	if not record or (kind == "club") ~= (record.id == "BoneClub") then
		return
	end
	local mine = userId == localPlayer.UserId
	if not mine and FxKit.distance(tipPosition(record)) > OTHERS_RANGE then
		return
	end
	local now = os.clock()
	record.trailUntil = now + length * 0.75
	record.trail.Enabled = true
	if record.dust then
		record.drillUntil = now + length + 0.15 -- holding the button keeps it spinning
	end
end

-- Laser ------------------------------------------------------------------------
local function newLaser(): LaserSlot
	local from, to = Instance.new("Attachment"), Instance.new("Attachment")
	from.Name, to.Name = "LaserFx", "LaserFx"
	from.Parent, to.Parent = workspace.Terrain, workspace.Terrain
	local beams = {}
	for index = 1, 2 do
		local beam = Instance.new("Beam")
		beam.Attachment0, beam.Attachment1 = from, to
		beam.Color = ColorSequence.new(if index == 1 then rgb(255, 40, 60) else rgb(255, 235, 225))
		beam.FaceCamera = true
		beam.LightEmission = 1
		beam.LightInfluence = 0
		beam.Enabled = false
		beam.Parent = from
		beams[index] = beam
	end
	return { from = from, to = to, outer = beams[1], core = beams[2], turn = 0 }
end

local function fireLaser(userId: number, record: Held, position: Vector3, normal: Vector3)
	local slot = lasers[userId] or newLaser()
	lasers[userId] = slot
	slot.turn += 1
	local turn = slot.turn
	slot.to.WorldPosition = position
	slot.outer.Enabled, slot.core.Enabled = true, true
	FxKit.animate(0.22, function(alpha)
		if slot.turn ~= turn or not record.host.Parent then
			return
		end
		slot.from.WorldPosition = tipPosition(record) -- follows the muzzle while the arm moves
		local width = 1.1 * (1 - alpha)
		slot.outer.Width0, slot.outer.Width1 = width * 0.6, width
		slot.core.Width0, slot.core.Width1 = width * 0.2, width * 0.35
		slot.outer.Transparency = NumberSequence.new(alpha * 0.8)
	end, function()
		if slot.turn == turn then
			slot.outer.Enabled, slot.core.Enabled = false, false
		end
	end)

	if scorches >= MAX_SCORCHES or FxKit.isLow() then
		return
	end
	scorches += 1
	local frame = CFrame.lookAlong(position + normal * 0.12, normal) * CFrame.Angles(0, math.pi / 2, 0)
	local burn = FxKit.part(FxKit.folder(), v(0.15, 2.2, 2.2), frame, rgb(35, 20, 22), Enum.Material.Slate, 0.15)
	burn.Shape = Enum.PartType.Cylinder
	local glow = FxKit.part(FxKit.folder(), v(0.22, 1.2, 1.2), frame, rgb(255, 120, 40))
	glow.Shape = Enum.PartType.Cylinder
	FxKit.animate(1.6, function(alpha)
		burn.Transparency = 0.15 + 0.85 * math.max(0, alpha * 2 - 1)
		glow.Transparency = alpha
		glow.Size = v(0.22, 1.2 * (1 - alpha * 0.6), 1.2 * (1 - alpha * 0.6))
	end, function()
		scorches -= 1
		burn:Destroy()
		glow:Destroy()
	end)
end

-- Jackhammer -----------------------------------------------------------------
local function swirl(position: Vector3, normal: Vector3, look: ToolLooks.Look)
	if swirls >= MAX_SWIRLS or FxKit.isLow() then
		return
	end
	swirls += 1
	local frame = CFrame.lookAlong(position + normal * 0.8, normal)
	local parts = {}
	for index = 1, 10 do
		local color = if index % 2 == 0 then look.color else look.accent
		parts[index] = FxKit.part(FxKit.folder(), Vector3.one * 0.45, frame, color)
	end
	FxKit.animate(0.5, function(alpha)
		for index, part in parts do
			local arm = index % 2
			local along = math.ceil(index / 2) / 5
			local angle = arm * math.pi + along * 3.6 + alpha * 7
			local radius = (0.6 + along * 3.5) * (0.4 + alpha)
			part.CFrame = frame * CFrame.new(math.cos(angle) * radius, math.sin(angle) * radius, 0)
			part.Transparency = alpha * alpha
		end
	end, function()
		swirls -= 1
		for _, part in parts do
			part:Destroy()
		end
	end)
end

-- Hits -------------------------------------------------------------------------
local function playBursts(bursts: { ToolLooks.Burst }, position: Vector3, normal: Vector3, share: number)
	for _, burst in bursts do
		FxKit.spray(burst.spray, position, burst.colors, math.ceil(burst.count * share), normal)
	end
end

local function chips(info: MeteorInfo.Info?, look: ToolLooks.Look, position: Vector3, normal: Vector3, count: number)
	if count < 1 then
		return
	end
	local colors = if info and #info.palette > 0 then table.clone(info.palette) else { look.color, look.accent }
	if look.chips.glow then
		table.insert(colors, look.accent)
	end
	FxKit.debris({
		from = position + normal * 0.6,
		colors = colors,
		count = count,
		size = look.chips.size,
		speed = look.chips.speed,
		up = look.chips.speed * 0.6,
		gravity = 70,
		life = 0.9,
		floor = if info then info.base.Y + 0.25 else nil,
	})
end

local function rootPosition(userId: number): Vector3?
	local player = Players:GetPlayerByUserId(userId)
	local character = if player then player.Character else nil
	local root = if character then character:FindFirstChild("HumanoidRootPart") else nil
	return if root and root:IsA("BasePart") then root.Position else nil
end

-- Where on the meteor this player's swing lands: the side facing them, about chest high.
local function strikePoint(info: MeteorInfo.Info?, from: Vector3?, fallback: Vector3): (Vector3, Vector3)
	if not info or not from or not MeteorInfo.refresh(info) then
		return fallback + v(0, 3, 0), Vector3.yAxis
	end
	local half = info.height / 2
	local flat = v(from.X - info.base.X, 0, from.Z - info.base.Z)
	if flat.Magnitude < 0.1 then
		flat = v(0, 0, 1)
	end
	local height = math.clamp(from.Y + 0.5 - info.base.Y, 1, info.height * 0.8)
	local direction = flat.Unit * info.radius + v(0, height - half, 0)
	-- A little scatter, so repeated hits chew at a patch rather than one point.
	local side = flat.Unit:Cross(Vector3.yAxis)
	direction += side * (math.random() - 0.5) * info.radius * 0.45 + v(0, (math.random() - 0.5) * 2, 0)
	return MeteorInfo.surface(info, direction)
end

local function onHit(nodeId: string, position: Vector3, _damage: number, userId: number)
	local record = heldBy(userId)
	local id = if record and record.id ~= "BoneClub" then record.id else ToolLooks.DEFAULT
	local look = ToolLooks.TOOLS[id]
	local mine = userId == localPlayer.UserId
	if not mine and FxKit.distance(position) > OTHERS_RANGE then
		return
	end
	local info = MeteorInfo.get(nodeId)
	local from = rootPosition(userId)
	local point, normal = strikePoint(info, from, position)
	strikes[nodeId] = { userId = userId, id = id, position = point, normal = normal, at = os.clock() }
	local share = if mine then 1 else OTHERS_SHARE
	playBursts(look.hit, point, normal, share)
	chips(info, look, point, normal, math.ceil(look.chips.count * share))

	if record and look.special == "laser" then
		fireLaser(userId, record, point, normal)
	elseif look.special == "cosmic" then
		FxKit.hoop(point + normal * 0.6, normal, look.color, look.accent, 1, 6, 0.4, 0.8)
		if mine then
			swirl(point, normal, look)
			FxKit.hoop(point + normal * 0.9, normal, look.accent, WHITE, 0.5, 3.5, 0.3, 0.5)
			local ground = if info then info.base.Y else position.Y
			local under = if from then v(from.X, ground + 0.3, from.Z) else v(point.X, ground + 0.3, point.Z)
			FxKit.hoop(under, Vector3.yAxis, look.accent, look.color, 2, 11, 0.5, 1)
		end
	end
	if mine then
		VfxController.kick(look.kick)
		VfxController.shake(look.shake)
	end
end

local function onBroken(nodeId: string)
	local strike = strikes[nodeId]
	strikes[nodeId] = nil
	if not strike or os.clock() - strike.at > 1.5 or FxKit.distance(strike.position) > OTHERS_RANGE * 2 then
		return
	end
	local look = ToolLooks.TOOLS[strike.id]
	local mine = strike.userId == localPlayer.UserId
	local share = if mine then 1 else OTHERS_SHARE
	local info = MeteorInfo.get(nodeId)
	local center = if info then info.base + v(0, info.height * 0.4, 0) else strike.position
	playBursts(look.broke.bursts, center, strike.normal, share)
	chips(info, look, center, Vector3.yAxis, math.ceil(look.broke.chips * share))
	local ground = if info then info.base.Y + 0.4 else strike.position.Y
	local reach = if info then info.radius else 6
	if look.special == "cosmic" then
		for index = 0, 2 do
			task.delay(index * 0.12, function()
				local at = v(center.X, ground + index * 0.5, center.Z)
				FxKit.hoop(
					at,
					Vector3.yAxis,
					look.color,
					look.accent,
					reach * 0.5,
					reach * (2.2 + index * 0.6),
					0.6,
					1.6
				)
			end)
		end
		swirl(center + strike.normal * reach * 0.6, strike.normal, look)
	elseif look.special == "laser" then
		local at = v(center.X, ground, center.Z)
		FxKit.hoop(at, Vector3.yAxis, look.color, look.accent, reach * 0.6, reach * 2, 0.45, 1)
	end
	if mine then
		VfxController.kick(look.kick * 1.6)
		VfxController.shake(look.shake + 0.2)
	end
end

local function onBonked(victimUserId: number, attackerUserId: number, position: Vector3)
	local look = ToolLooks.TOOLS.BoneClub
	local mine = victimUserId == localPlayer.UserId or attackerUserId == localPlayer.UserId
	if not mine and FxKit.distance(position) > OTHERS_RANGE then
		return
	end
	playBursts(look.hit, position + v(0, 1.5, 0), Vector3.yAxis, if mine then 1 else OTHERS_SHARE)
	FxKit.hoop(position + v(0, 2, 0), Vector3.yAxis, look.accent, look.color, 0.8, 5, 0.35, 0.7)
	if attackerUserId == localPlayer.UserId then
		VfxController.kick(look.kick)
	end
end

local function step(_: number, now: number)
	for _, record in held do
		if record.trail.Enabled and now >= record.trailUntil then
			record.trail.Enabled = false
		end
		local dust = record.dust
		if not dust then
			continue
		end
		local drilling = now < record.drillUntil
		if dust.Enabled ~= drilling then
			dust.Enabled = drilling
			for _, trail in record.spiralTrails do
				trail.Enabled = drilling
			end
		end
		if drilling then
			-- Two ribbons winding up the bit
			local climb = (now * 2.2) % 1
			local height = record.length * (0.55 + climb * 0.6)
			local radius = 1.1 - climb * 0.7
			for _, orbiter in record.spiral do
				local angle = orbiter.angle + now * 17
				orbiter.attachment.CFrame = record.grip
					* CFrame.new(math.cos(angle) * radius, height + orbiter.offset, math.sin(angle) * radius)
			end
		end
	end
end

-- Idle glints run only nearby; also picks up tools whose parts arrived late.
local function scan()
	local low = FxKit.isLow()
	for model in tracked do
		local record = equip(model)
		if record then
			local near = model:IsDescendantOf(workspace) and FxKit.distance(tipPosition(record)) <= IDLE_RANGE
			if record.idle then
				record.idle.Enabled = near
			end
			if record.light then
				record.light.Enabled = near and not low
			end
		end
	end
	for model in held do
		if not model:IsDescendantOf(workspace) then
			release(model) -- put away or streamed out without ever being tagged
		end
	end
	local now = os.clock()
	for nodeId, strike in strikes do
		if now - strike.at > 5 then
			strikes[nodeId] = nil
		end
	end
end

local function track(instance: Instance)
	if instance:GetAttribute("VfxKind") == "Tool" then
		tracked[instance] = true
	end
end

local function untrack(instance: Instance)
	tracked[instance] = nil
	release(instance)
end

function ToolVfx.start()
	CollectionService:GetInstanceAddedSignal(RarityLook.TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(RarityLook.TAG):Connect(untrack)
	for _, instance in CollectionService:GetTagged(RarityLook.TAG) do
		track(instance)
	end
	Players.PlayerRemoving:Connect(function(player)
		local slot = lasers[player.UserId]
		if slot then
			lasers[player.UserId] = nil
			slot.turn += 1
			slot.from:Destroy()
			slot.to:Destroy()
		end
	end)
	PoseController.onSwing(onSwing)
	FxKit.onStep(step)
	Remotes.event("NodeHit").OnClientEvent:Connect(onHit)
	Remotes.event("NodeBroken").OnClientEvent:Connect(onBroken)
	Remotes.event("Bonked").OnClientEvent:Connect(onBonked)
	while true do
		xpcall(scan, function(message: unknown)
			warn(`[ToolVfx] {message}`)
		end)
		task.wait(SCAN_SECONDS)
	end
end

return ToolVfx
