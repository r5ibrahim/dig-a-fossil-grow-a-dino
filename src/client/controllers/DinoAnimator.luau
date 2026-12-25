--!strict
-- Client-side dino animation. Pen dinos (DinoModel) are anchored and moved by the server about ten times a
-- second, so limbs are posed and the motion is smoothed here. DinoMoves adds each species' special moves.
-- Mounts (MountModel) are welded into their rider's physics, so the real parts are only hidden on this client and
-- anchored local copies are posed in their place. The rider, the welds and what other players see never change.
local CollectionService = game:GetService("CollectionService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local DinoMoves = require(script.Parent:WaitForChild("DinoMoves"))

local DinoAnimator = {}

type Limb = {
	name: string,
	kind: string,
	phase: number,
	side: number,
	front: boolean, -- a front leg of four, which rises with the body
	lead: boolean, -- the leg that stomps and paws
	hinge: Vector3,
	pose: CFrame,
}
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
	hip: Vector3, -- the trunk tips about this point
	style: DinoMoves.Style,
	special: DinoMoves.Move?,
	specialStart: number,
	cued: boolean,
	nextSpecial: number,
	air: number, -- mounts: 0 on the ground .. 1 jumping or falling
	-- Mounts only: the local copies, and the hidden originals with their CastShadow
	copy: Model?,
	originals: { [BasePart]: boolean },
}

local CULL, CULL_LOW, NEAR = 120, 70, 50
local SNAP_DISTANCE = 20
local DUST_SPEED = 6
local AIR_SPEED = 10
local HALF_CYCLE: { [string]: boolean } = { LegFR = true, LegBL = true, LegR = true, ArmL = true }
local KINDS = { "Leg", "Arm", "Wing", "Head", "Jaw", "Tail" }
local angles, sin, IDENTITY = CFrame.Angles, math.sin, CFrame.identity

local rigs: { [Instance]: Rig } = {}
local mounts: { [Instance]: Rig } = {}
local offsets = DinoMoves.newOffsets() -- scratch, refilled for every rig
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
			local limb: Limb = {
				name = name,
				kind = kind,
				phase = phase,
				side = 1,
				front = string.sub(name, 1, 4) == "LegF",
				lead = name == "LegFR" or name == "LegR",
				hinge = Vector3.zero,
				pose = IDENTITY,
			}
			rig.limbs[name] = limb
			return limb
		end
	end
	return nil
end

-- Part-built limb roots pivot at their joint. Otherwise hinges come from the rest bounds of each limb: legs swing
-- from the top, tails from the front, and so on.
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
	for part, piece in rig.pieces do
		local limb = piece.limb
		if limb and part.Name == limb.name and part.PivotOffset ~= IDENTITY then
			local joint = piece.rest:PointToWorldSpace(part.PivotOffset.Position)
			local slack = (maxs[limb] - mins[limb]) * 0.3
			if joint:Max(mins[limb] - slack) == joint and joint:Min(maxs[limb] + slack) == joint then
				limb.hinge = joint
			end
		end
	end
	local hip, hindLegs = Vector3.zero, 0
	for _, limb in rig.limbs do
		if limb.kind == "Leg" then
			rig.stand = math.max(limb.hinge.Y, 0.5)
			if not limb.front then
				hip += limb.hinge
				hindLegs += 1
			end
		end
	end
	rig.hip = if hindLegs > 0 then hip / hindLegs * Vector3.new(0, 1, 1) else Vector3.new(0, rig.stand, 0)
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

local function scheduleSpecial(rig: Rig, now: number)
	rig.special = nil
	rig.nextSpecial = now + rig.style.pause * (0.5 + math.random())
end

-- Starts, times and ends special moves, and leaves the current one in `offsets`.
local function stepSpecial(rig: Rig, now: number)
	DinoMoves.reset(offsets)
	local special = rig.special
	if not special then
		if now < rig.nextSpecial then
			return
		end
		local moves = rig.style.moves
		local pick = DinoMoves.Moves[moves[math.random(#moves)]]
		if pick.still and (rig.copy or rig.move > 0.15) then
			rig.nextSpecial = now + 1 -- busy walking, try again soon
			return
		end
		special = pick
		rig.special, rig.specialStart, rig.cued = pick, now, false
	end
	local move = special :: DinoMoves.Move
	local progress = (now - rig.specialStart) / move.seconds
	if progress >= 1 then
		scheduleSpecial(rig, now)
		return
	end
	move.pose(offsets, progress, now, rig.style.power)
	if move.still then
		DinoMoves.fade(offsets, 1 - math.clamp(rig.move, 0, 1))
	end
	if move.cue and not rig.cued and progress >= move.cueAt then
		rig.cued = true
		DinoMoves.fire(rig.model, move.cue)
	end
end

-- Sets every limb pose (relative to the pivot) and returns the pose of the body.
local function poseLimbs(rig: Rig, now: number, atRest: boolean): CFrame
	if atRest then
		for _, limb in rig.limbs do
			limb.pose = IDENTITY
		end
		return IDENTITY
	end
	stepSpecial(rig, now)
	local o, style, stand = offsets, rig.style, rig.stand
	local move, gait, still, t = rig.move, rig.gait, 1 - rig.move, now * style.tempo + rig.seed
	local lift = math.abs(sin(gait)) * (0.08 + style.rank * 0.008) * move + (sin(t * 1.8) + 1) * 0.02 -- step and breath
	local body, ground, floating = IDENTITY, IDENTITY, rig.air
	if rig.copy then -- the rider does not move with the back, so keep it nearly level
		body = CFrame.new(0, lift * 0.3 * stand, 0) * angles(0, 0, sin(gait) * 0.012 * move)
	else
		local hover = style.hover * (1 + sin(t * 1.4) * 0.25)
		floating = math.min(style.hover * 2 + o.tuck, 1)
		ground = CFrame.new(0, (hover + math.max(o.lift, 0)) * stand, -o.forward * stand)
		local roll = sin(gait) * 0.03 * move + sin(t * 0.9) * 0.012 * style.sway * still
		body = CFrame.new(0, (lift + hover + o.lift) * stand, -o.forward * stand)
			* CFrame.new(rig.hip)
			* angles(sin(t * 1.8) * 0.012 + o.pitch, o.yaw, roll + o.roll)
			* CFrame.new(-rig.hip)
	end
	local rearing = math.clamp(o.pitch * 8, 0, 1)
	for _, limb in rig.limbs do
		local kind = limb.kind
		if kind == "Leg" then
			local swing = sin(gait + limb.phase) * 0.6 * move * (1 - floating * 0.6) - floating * 0.4 - o.tuck * 0.5
			local base = if limb.front and not rig.copy then ground:Lerp(body, rearing) else ground
			poseLimb(limb, angles(swing + (if limb.lead then o.lead else 0), 0, 0), base)
		elseif kind == "Arm" then
			poseLimb(limb, angles(sin(gait + limb.phase) * 0.25 * move + sin(t * 1.7) * 0.06 + o.arm, 0, 0), body)
		elseif kind == "Wing" then
			local flap = sin(gait) * 0.6 * move
				+ (sin(t * 2.2) * 0.14 + sin(t * 3.4) * 0.16 * style.flutter) * still
				+ sin(now * 11) * 0.4 * rig.air
			poseLimb(limb, angles(0, 0, limb.side * math.clamp(flap + o.wing, -0.8, 1.2)), body)
		elseif kind == "Tail" then
			local sway = sin(t * 1.6) * 0.16 * style.sway + sin(gait) * 0.18 * move + o.tail
			poseLimb(limb, angles(sin(t * 1.3) * 0.05 - o.tailPitch, sway, 0), body)
		elseif kind == "Head" then
			local nod = sin(gait * 2) * 0.07 * move + sin(t * 1.5) * 0.04 + o.headPitch
			poseLimb(limb, angles(nod, sin(t * 0.6) * 0.14 * still + o.headYaw, o.headRoll), body)
		end
	end
	local jaw, head = rig.limbs.Jaw, rig.limbs.Head
	if jaw then
		local open = 0.04 + 0.28 * math.max(sin(t * 0.9), 0) ^ 6 + o.jaw
		poseLimb(jaw, angles(-math.min(open, 0.85), 0, 0), if head then head.pose else body)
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

local function queueMoves(rig: Rig, now: number, pivot: CFrame)
	local body = poseLimbs(rig, now, not rig.shown) -- one last rest pose when culled
	for part, piece in rig.pieces do
		local limb = piece.limb
		table.insert(moveParts, part)
		table.insert(moveCFrames, pivot * (if limb then limb.pose else body) * piece.rest)
	end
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
	if step ~= 0 and not rig.shown then
		scheduleSpecial(rig, now) -- back in view: do not start everyone's overdue moves at once
	end
	rig.shown = step ~= 0

	table.insert(posed, rig)
	queueMoves(rig, now, (if rig.shown then rig.visual else rig.to) * primary.PivotOffset)
end

-- Swaps between the real, welded parts and the local copies. Nothing here replicates or touches physics.
local function showCopy(rig: Rig, shown: boolean)
	rig.shown = shown
	for original, castsShadow in rig.originals do
		original.LocalTransparencyModifier = if shown then 1 else 0
		original.CastShadow = castsShadow and not shown
	end
	if rig.copy then
		rig.copy.Parent = if shown then Workspace else nil
	end
end

local function clearCopy(rig: Rig)
	showCopy(rig, false)
	if rig.copy then
		rig.copy:Destroy()
		rig.copy = nil
	end
	table.clear(rig.originals)
	table.clear(rig.pieces)
	table.clear(rig.limbs)
end

local function buildCopy(rig: Rig, primary: BasePart)
	clearCopy(rig)
	local copy = Instance.new("Model")
	copy.Name = "MountVisual"
	local pivot = primary.CFrame * primary.PivotOffset
	for _, original in rig.model:GetDescendants() do
		if not original:IsA("BasePart") or original.Transparency >= 1 then
			continue
		end
		local part = original:Clone()
		for _, child in part:GetChildren() do -- drop welds and effects, keep what shapes and paints the part
			if not (child:IsA("DataModelMesh") or child:IsA("SurfaceAppearance") or child:IsA("Decal")) then
				child:Destroy()
			end
		end
		part.Anchored = true
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
		part.LocalTransparencyModifier = 0
		part.Parent = copy
		rig.originals[original] = original.CastShadow
		rig.pieces[part] = { limb = limbFor(rig, part), rest = pivot:ToObjectSpace(original.CFrame), fresh = false }
	end
	rig.copy = copy
	placeHinges(rig)
	rig.dirty = false
end

local function updateMount(rig: Rig, now: number, camera: CFrame, lowGraphics: boolean)
	local primary = rig.model.PrimaryPart
	if not primary or frameStep(primary.Position, camera, lowGraphics) == 0 then
		if rig.shown then
			showCopy(rig, false)
		end
		return
	end
	if rig.dirty then
		buildCopy(rig, primary)
	end
	if rig.style.id == "" then -- the colours that identify a mount can arrive after its tag
		rig.style = DinoMoves.style(DinoMoves.speciesOf(rig.model), rig.model:GetAttribute("VfxRank") :: number?)
	end
	if not rig.shown then
		scheduleSpecial(rig, now)
		rig.visual = primary.CFrame
		rig.last = now
		showCopy(rig, true)
	end
	local dt = math.clamp(now - rig.last, 1 / 240, 0.1)
	rig.last = now
	local previous = rig.visual.Position
	rig.visual = primary.CFrame
	advanceGait(rig, previous, dt)
	local isAirborne = math.abs(primary.AssemblyLinearVelocity.Y) > AIR_SPEED
	rig.air += ((if isAirborne then 1 else 0) - rig.air) * math.min(dt * 8, 1)
	queueMoves(rig, now, rig.visual * primary.PivotOffset)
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
	for _, rig in mounts do
		updateMount(rig, now, view, lowGraphics)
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

local function track(list: { [Instance]: Rig }, instance: Instance)
	if list[instance] or not instance:IsA("Model") or not instance:IsDescendantOf(Workspace) then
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
		hip = Vector3.zero,
		style = DinoMoves.style(DinoMoves.speciesOf(instance), instance:GetAttribute("VfxRank") :: number?),
		special = nil,
		specialStart = 0,
		cued = false,
		nextSpecial = math.huge, -- scheduled when it first comes into view
		air = 0,
		copy = nil,
		originals = {},
	}
	local function onPartsChanged(item: Instance)
		if item:IsA("BasePart") then
			rig.dirty = true
		end
	end
	table.insert(rig.connections, instance.DescendantAdded:Connect(onPartsChanged))
	table.insert(rig.connections, instance.DescendantRemoving:Connect(onPartsChanged))
	list[instance] = rig
end

local function untrack(list: { [Instance]: Rig }, instance: Instance)
	local rig = list[instance]
	if rig then
		if rig.copy then
			clearCopy(rig)
		end
		for _, connection in rig.connections do
			connection:Disconnect()
		end
		list[instance] = nil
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

local function follow(tag: string, list: { [Instance]: Rig })
	CollectionService:GetInstanceAddedSignal(tag):Connect(function(instance)
		track(list, instance)
	end)
	CollectionService:GetInstanceRemovedSignal(tag):Connect(function(instance)
		untrack(list, instance)
		dust[instance] = nil
	end)
	for _, instance in CollectionService:GetTagged(tag) do
		track(list, instance)
	end
end

function DinoAnimator.start()
	follow("DinoModel", rigs)
	follow("MountModel", mounts)
	-- PreRender runs after server moves arrive and before drawing, so raw server positions are never seen.
	RunService.PreRender:Connect(updateAll)
	while true do
		updateMounts()
		task.wait(0.15)
	end
end

return DinoAnimator
