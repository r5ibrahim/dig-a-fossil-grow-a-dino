--!strict
-- Client-side dino animation. Pen dinos (DinoModel) are anchored and moved by the server about ten times a
-- second, so limbs are posed and the motion is smoothed here. Mounts (MountModel) are held together by
-- WeldConstraints, which have no offset to animate, so they only get dust while running.
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))

local DinoAnimator = {}

type Limb = { kind: string, phase: number, side: number, hinge: Vector3, pose: CFrame }
-- rest is relative to the model pivot. fresh: streamed in late, so rest is re-read at the next server move.
type Piece = { limb: Limb?, rest: CFrame, fresh: boolean }
type Rig = {
	model: Model,
	connections: { RBXScriptConnection },
	pieces: { [BasePart]: Piece },
	limbs: { [string]: Limb },
	dirty: boolean, -- parts were added or removed
	shown: boolean, -- animated on the previous frame
	written: CFrame?, -- what we last wrote to the primary part; anything else came from the server
	from: CFrame,
	to: CFrame,
	visual: CFrame,
	stamp: number,
	span: number,
	last: number,
	speed: number,
	move: number, -- 0 idle .. 1 walking
	gait: number,
	stand: number, -- leg length
	seed: number,
}

local CULL, CULL_LOW, NEAR = 120, 70, 50
local SNAP_DISTANCE = 20
local DUST_SPEED = 6
local HALF_CYCLE: { [string]: boolean } = { LegFR = true, LegBL = true, LegR = true, ArmL = true }
local KINDS = { "Leg", "Arm", "Wing", "Head", "Jaw", "Tail" }
local angles, sin, IDENTITY = CFrame.Angles, math.sin, CFrame.identity

local rigs: { [Instance]: Rig } = {}
local dust: { [Instance]: ParticleEmitter } = {}
local moveParts: { BasePart } = {}
local moveCFrames: { CFrame } = {}
local posed: { Rig } = {} -- rigs written this frame
local frame = 0

local function limbFor(rig: Rig, part: BasePart): Limb?
	local attribute = part:GetAttribute("Limb")
	local source = if type(attribute) == "string" then attribute else part.Name
	local name = string.match(source, "^%a+") or "" -- imported meshes may be called "LegFL.001"
	if rig.limbs[name] then
		return rig.limbs[name]
	end
	for _, kind in KINDS do
		if string.sub(name, 1, #kind) == kind then
			local phase = if HALF_CYCLE[name] then math.pi else 0
			local limb: Limb = { kind = kind, phase = phase, side = 1, hinge = Vector3.zero, pose = IDENTITY }
			rig.limbs[name] = limb
			return limb
		end
	end
	return nil
end

-- Hinges come from the rest bounds of each limb: legs swing from the top, tails from the front, and so on.
local function placeHinges(rig: Rig)
	local mins: { [Limb]: Vector3 } = {}
	local maxs: { [Limb]: Vector3 } = {}
	for part, piece in rig.pieces do
		local limb, rest = piece.limb, piece.rest
		if limb then
			local half = part.Size / 2
			local extent = (rest.RightVector * half.X):Abs()
				+ (rest.UpVector * half.Y):Abs()
				+ (rest.LookVector * half.Z):Abs()
			mins[limb] = (mins[limb] or rest.Position):Min(rest.Position - extent)
			maxs[limb] = (maxs[limb] or rest.Position):Max(rest.Position + extent)
		end
	end
	for limb, low in mins do
		local high = maxs[limb]
		local center, height = (low + high) / 2, high.Y - low.Y
		limb.side = if center.X < 0 then -1 else 1
		if limb.kind == "Leg" or limb.kind == "Arm" then
			limb.hinge = Vector3.new(center.X, high.Y - height * 0.1, center.Z)
			if limb.kind == "Leg" then
				rig.stand = math.max(limb.hinge.Y, 0.5)
			end
		elseif limb.kind == "Head" then
			limb.hinge = Vector3.new(center.X, low.Y + height * 0.3, high.Z)
		elseif limb.kind == "Jaw" then
			limb.hinge = Vector3.new(center.X, high.Y, high.Z)
		elseif limb.kind == "Tail" then
			limb.hinge = Vector3.new(center.X, center.Y, low.Z)
		else
			limb.hinge = Vector3.new(if limb.side > 0 then low.X else high.X, center.Y, center.Z)
		end
	end
end

local function build(rig: Rig, primary: BasePart)
	local isFirst = next(rig.pieces) == nil
	local pivot = rig.to * primary.PivotOffset
	for part in rig.pieces do
		if not part:IsDescendantOf(rig.model) then
			rig.pieces[part] = nil
		end
	end
	for _, item in rig.model:GetDescendants() do
		if item:IsA("BasePart") and item.Anchored and not rig.pieces[item] then
			local rest = pivot:ToObjectSpace(item.CFrame)
			rig.pieces[item] = { limb = limbFor(rig, item), rest = rest, fresh = not isFirst }
		end
	end
	placeHinges(rig)
	rig.dirty = false
end

local function poseLimb(limb: Limb, rotation: CFrame, base: CFrame)
	limb.pose = base * CFrame.new(limb.hinge) * rotation * CFrame.new(-limb.hinge)
end

-- Sets every limb pose (relative to the pivot) and returns the pose of the body.
local function poseLimbs(rig: Rig, now: number, atRest: boolean): CFrame
	if atRest then
		for _, limb in rig.limbs do
			limb.pose = IDENTITY
		end
		return IDENTITY
	end
	local move, gait, t = rig.move, rig.gait, now + rig.seed
	local lift = math.abs(sin(gait)) * 0.1 * move + (sin(t * 1.8) + 1) * 0.02 -- step bounce and breathing
	local body = CFrame.new(0, lift * rig.stand, 0) * angles(sin(t * 1.8) * 0.012, 0, sin(gait) * 0.03 * move)
	for _, limb in rig.limbs do
		local kind = limb.kind
		if kind == "Leg" then
			poseLimb(limb, angles(sin(gait + limb.phase) * 0.6 * move, 0, 0), IDENTITY)
		elseif kind == "Arm" then
			poseLimb(limb, angles(sin(gait + limb.phase) * 0.25 * move + sin(t * 1.7) * 0.06, 0, 0), body)
		elseif kind == "Wing" then
			local flap = sin(gait) * 0.6 * move + sin(t * 2.2) * 0.14 * (1 - move)
			poseLimb(limb, angles(0, 0, limb.side * flap), body)
		elseif kind == "Tail" then
			local sway = sin(t * 1.6) * 0.16 + sin(gait) * 0.18 * move
			poseLimb(limb, angles(sin(t * 1.3) * 0.05, sway, 0), body)
		elseif kind == "Head" then
			local nod = sin(gait * 2) * 0.07 * move + sin(t * 1.5) * 0.04
			poseLimb(limb, angles(nod, sin(t * 0.6) * 0.14 * (1 - move), 0), body)
		end
	end
	local jaw, head = rig.limbs.Jaw, rig.limbs.Head
	if jaw then
		local open = 0.04 + 0.28 * math.max(sin(t * 0.9), 0) ^ 6
		poseLimb(jaw, angles(-open, 0, 0), if head then head.pose else body)
	end
	return body
end

-- Reads server moves out of the primary part and advances the smoothed position between them.
local function smooth(rig: Rig, primary: BasePart, now: number)
	local raw = primary.CFrame
	if raw ~= rig.written then
		local isJump = not rig.shown or (raw.Position - rig.visual.Position).Magnitude > SNAP_DISTANCE
		rig.from = if isJump then raw else rig.visual
		rig.to = raw
		rig.span = math.clamp(now - rig.stamp, 0.08, 0.15)
		rig.stamp = now
		local refit = false
		for part, piece in rig.pieces do
			if piece.fresh then
				piece.rest = (raw * primary.PivotOffset):ToObjectSpace(part.CFrame)
				piece.fresh = false
				refit = true
			end
		end
		if refit then
			placeHinges(rig)
		end
	elseif not rig.shown then
		rig.from = rig.to
	end
	rig.visual = rig.from:Lerp(rig.to, math.min((now - rig.stamp) / rig.span, 1))
end

local function advanceGait(rig: Rig, previous: Vector3, dt: number)
	local travelled = (rig.visual.Position - previous) * Vector3.new(1, 0, 1)
	local speed = if rig.shown then travelled.Magnitude / dt else 0
	rig.speed += (speed - rig.speed) * math.min(dt * 10, 1)
	local isMoving = rig.speed > 0.5 or rig.model:GetAttribute("Moving") == true
	rig.move += ((if isMoving then 1 else 0) - rig.move) * math.min(dt * 8, 1)
	rig.gait += dt * math.clamp(rig.speed / rig.stand * 1.8, 5, 14)
end

-- Animate every n-th frame, or 0 when culled.
local function frameStep(position: Vector3, camera: CFrame, lowGraphics: boolean): number
	local offset = position - camera.Position
	local distance = offset.Magnitude
	if distance > (if lowGraphics then CULL_LOW else CULL) or offset:Dot(camera.LookVector) < -15 then
		return 0
	end
	return (if distance > NEAR then 2 else 1) * (if lowGraphics then 2 else 1)
end

local function updateRig(rig: Rig, now: number, camera: CFrame, lowGraphics: boolean)
	local primary = rig.model.PrimaryPart
	if not primary then
		return
	end
	local step = frameStep(primary.Position, camera, lowGraphics)
	if step == 0 and not rig.shown then
		return
	end
	-- A server move shows the raw rest pose, so re-pose on that frame even when throttled.
	if step > 1 and frame % step ~= 0 and primary.CFrame == rig.written then
		return
	end
	local dt = math.clamp(now - rig.last, 1 / 240, 0.1)
	rig.last = now

	local previous = rig.visual.Position
	smooth(rig, primary, now)
	if rig.dirty then
		build(rig, primary)
	end
	advanceGait(rig, previous, dt)
	rig.shown = step ~= 0

	table.insert(posed, rig)
	local body = poseLimbs(rig, now, not rig.shown) -- one last rest pose when culled
	local pivot = (if rig.shown then rig.visual else rig.to) * primary.PivotOffset
	for part, piece in rig.pieces do
		local limb = piece.limb
		table.insert(moveParts, part)
		table.insert(moveCFrames, pivot * (if limb then limb.pose else body) * piece.rest)
	end
end

local function isLowGraphics(): boolean
	local settings = ClientState.get("settings")
	return settings ~= nil and settings.lowGraphics == true
end

local function updateAll()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	frame += 1
	local now, view, lowGraphics = os.clock(), camera.CFrame, isLowGraphics()
	for _, rig in rigs do
		updateRig(rig, now, view, lowGraphics)
	end
	Workspace:BulkMoveTo(moveParts, moveCFrames, Enum.BulkMoveMode.FireCFrameChanged)
	for _, rig in posed do
		local primary = rig.model.PrimaryPart
		rig.written = if primary then primary.CFrame else nil
	end
	table.clear(posed)
	table.clear(moveParts)
	table.clear(moveCFrames)
end

local function trackPenDino(instance: Instance)
	if rigs[instance] or not instance:IsA("Model") or not instance:IsDescendantOf(Workspace) then
		return
	end
	local origin = if instance.PrimaryPart then instance.PrimaryPart.CFrame else instance:GetPivot()
	local rig: Rig = {
		model = instance,
		connections = {},
		pieces = {},
		limbs = {},
		dirty = true,
		shown = false,
		written = nil,
		from = origin,
		to = origin,
		visual = origin,
		stamp = 0,
		span = 0.1,
		last = os.clock(),
		speed = 0,
		move = 0,
		gait = 0,
		stand = 2,
		seed = math.random() * 60,
	}
	local function onPartsChanged(item: Instance)
		if item:IsA("BasePart") then
			rig.dirty = true
		end
	end
	table.insert(rig.connections, instance.DescendantAdded:Connect(onPartsChanged))
	table.insert(rig.connections, instance.DescendantRemoving:Connect(onPartsChanged))
	rigs[instance] = rig
end

local function untrackPenDino(instance: Instance)
	local rig = rigs[instance]
	if rig then
		for _, connection in rig.connections do
			connection:Disconnect()
		end
		rigs[instance] = nil
	end
end

local function createDust(mount: Model, primary: BasePart): ParticleEmitter
	local attachment = Instance.new("Attachment")
	attachment.Name = "MountDust"
	local emitter = Instance.new("ParticleEmitter")
	emitter.Color = ColorSequence.new(Color3.fromRGB(225, 205, 170))
	emitter.Size = NumberSequence.new(0.6, 1.8)
	emitter.Transparency = NumberSequence.new(0.5, 1)
	emitter.Lifetime = NumberRange.new(0.35, 0.6)
	emitter.Speed = NumberRange.new(1, 3)
	emitter.SpreadAngle = Vector2.new(50, 50)
	emitter.Rate = 14
	emitter.Enabled = false
	emitter.Parent = attachment
	attachment.Parent = primary
	attachment.WorldPosition = mount:GetPivot().Position + Vector3.new(0, 0.3, 0)
	return emitter
end

local function updateMounts()
	local lowGraphics = isLowGraphics()
	for _, mount in CollectionService:GetTagged("MountModel") do
		local primary = if mount:IsA("Model") then mount.PrimaryPart else nil
		if mount:IsA("Model") and primary and mount:IsDescendantOf(Workspace) then
			local emitter = dust[mount]
			if not emitter then
				emitter = createDust(mount, primary)
				dust[mount] = emitter
			end
			local velocity = primary.AssemblyLinearVelocity
			local isRunning = math.abs(velocity.Y) < 4 and Vector2.new(velocity.X, velocity.Z).Magnitude > DUST_SPEED
			emitter.Enabled = isRunning and not lowGraphics
		end
	end
end

function DinoAnimator.start()
	CollectionService:GetInstanceAddedSignal("DinoModel"):Connect(trackPenDino)
	CollectionService:GetInstanceRemovedSignal("DinoModel"):Connect(untrackPenDino)
	for _, instance in CollectionService:GetTagged("DinoModel") do
		trackPenDino(instance)
	end
	CollectionService:GetInstanceRemovedSignal("MountModel"):Connect(function(mount)
		dust[mount] = nil
	end)
	-- PreRender runs after server moves arrive and before drawing, so raw server positions are never seen.
	RunService.PreRender:Connect(updateAll)
	while true do
		updateMounts()
		task.wait(0.15)
	end
end

return DinoAnimator
