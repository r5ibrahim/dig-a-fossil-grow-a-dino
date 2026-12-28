--!strict
-- Damage on meteors: they shake when hit, crack in three steps as health falls, leak light near the end
-- and burst into blocks when they break. All local: the server's collision never moves.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local FxKit = require(script.Parent:WaitForChild("FxKit"))
local MeteorInfo = require(script.Parent:WaitForChild("MeteorInfo"))
local MeteorPlan = require(script.Parent:WaitForChild("MeteorPlan"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local Remotes = require(Shared:WaitForChild("Remotes"))

-- Tune the damage looks here.
local LOOK = {
	shakeSeconds = 0.22,
	shake = 0.45, -- studs
	depth = 0.9, -- how thick a crack block is
	leak = { brightness = 1.1, pulse = 1.2, length = 5 }, -- pulses well under three a second
	chips = { 0, 6, 10, 16 }, -- pieces thrown when each crack step appears
}
local LIMIT = { high = { cracked = 8, range = 170 }, low = { cracked = 3, range = 100 } }
local BREAK_RANGE = 260
local SCAN_SECONDS = 0.4
local v = Vector3.new
local WHITE = Color3.new(1, 1, 1)

local DUST: FxKit.Spray = {
	key = "meteorDust",
	texture = "smoke",
	size = 4,
	speed = 14,
	life = 1.3,
	rise = 2,
	drag = 4,
	light = 0.15,
	clear = 0.4,
}
local SPARKS: FxKit.Spray = {
	key = "meteorSparks",
	texture = "sparkle",
	size = 1.4,
	speed = 30,
	life = 0.8,
	rise = -20,
	drag = 2,
	light = 1,
	clear = 0,
}

type State = {
	info: MeteorInfo.Info,
	connection: RBXScriptConnection?,
	seen: number, -- highest crack step already celebrated with chips
	stage: number, -- crack step drawn now, 0 when none
	version: number,
	low: boolean,
	folder: Folder?,
	cracks: { BasePart },
	light: PointLight?,
	facing: number?, -- azimuth the first crack faces
	shakeUntil: number,
	rest: { [BasePart]: CFrame }?, -- where everything was before the current shake
}

local MeteorCracks = {}
local states: { [MeteorInfo.Info]: State } = {}
local shaking: { [State]: boolean } = {}

local function settle(state: State)
	local rest = state.rest
	if rest then
		state.rest = nil
		for part, frame in rest do
			if part.Parent then
				part.CFrame = frame
			end
		end
	end
	shaking[state] = nil
end

local function clearCracks(state: State)
	settle(state)
	if state.folder then
		state.folder:Destroy()
		state.folder = nil
	end
	state.light = nil
	state.stage = 0
	table.clear(state.cracks)
end

local function hp(info: MeteorInfo.Info): (number, number)
	local current = info.model:GetAttribute("Hp")
	local max = info.model:GetAttribute("MaxHp")
	if type(current) == "number" and type(max) == "number" then
		return current, max
	end
	return 1, 1
end

local function direction(azimuth: number, elevation: number): Vector3
	return v(math.cos(elevation) * math.cos(azimuth), math.sin(elevation), math.cos(elevation) * math.sin(azimuth))
end

local function draw(state: State, stage: number, low: boolean)
	clearCracks(state)
	local info = state.info
	local look = info.look
	local camera = Workspace.CurrentCamera
	local toward = if camera then camera.CFrame.Position - info.base else v(0, 0, 1)
	local facing: number = state.facing or math.atan2(toward.Z, toward.X)
	state.facing = facing
	local folder = Instance.new("Folder")
	folder.Name = "MeteorCracks"
	local hot = look.glow:Lerp(WHITE, 0.15 * stage)
	local tips: { { position: Vector3, normal: Vector3 } } = {}
	for _, crack in MeteorPlan.crackLayout(stage, MeteorPlan.seed(info.id), low) do
		local previous: Vector3? = nil
		for index, spot in crack.points do
			local position, normal = MeteorInfo.surface(info, direction(facing + spot.azimuth, spot.elevation))
			local from = previous
			previous = position
			if from then
				local along = position - from
				local length = along.Magnitude
				if length > 0.1 and length < info.radius then
					local width = crack.width * (1 - (index - 2) / #crack.points * 0.5)
					local frame = CFrame.lookAt((from + position) / 2, position, normal)
					local part = FxKit.part(folder, v(width, LOOK.depth, length + width * 0.6), frame, hot)
					table.insert(state.cracks, part)
					-- A dark chip beside every third piece makes the crust look broken, not painted.
					if index % 3 == 0 then
						local size = width * 2.2
						local chip = FxKit.part(
							folder,
							v(size, LOOK.depth * 1.2, size),
							frame * CFrame.new(width * 1.6, -0.1, 0) * CFrame.Angles(0.2, 0.6, 0.25),
							look.bodyDark,
							Enum.Material.Slate
						)
						table.insert(state.cracks, chip)
					end
				end
			end
		end
		local tip = previous
		if tip then
			table.insert(tips, {
				position = tip,
				normal = (tip - (info.base + v(0, info.height / 2, 0))).Unit,
			})
		end
	end
	if stage >= 3 and #tips > 0 then
		local first = state.cracks[1]
		if first then
			local light = Instance.new("PointLight")
			light.Color = look.glow
			light.Brightness = LOOK.leak.brightness
			light.Range = info.radius * 2 + 6
			light.Parent = first
			state.light = light
		end
		if not low then
			local anchor = FxKit.part(folder, Vector3.one, CFrame.new(info.base), WHITE, nil, 1)
			for index = 1, math.min(#tips, 5) do
				local tip = tips[index]
				local from, to = Instance.new("Attachment"), Instance.new("Attachment")
				from.Parent, to.Parent = anchor, anchor
				from.WorldPosition = tip.position
				to.WorldPosition = tip.position + tip.normal * LOOK.leak.length
				local beam = Instance.new("Beam")
				beam.Attachment0, beam.Attachment1 = from, to
				beam.Color = ColorSequence.new(hot, look.glow)
				beam.Width0, beam.Width1 = 0.4, 2.2
				beam.Transparency = NumberSequence.new(0.35, 1)
				beam.LightEmission = 1
				beam.LightInfluence = 0
				beam.FaceCamera = true
				beam.Parent = anchor
			end
		end
	end
	folder.Parent = FxKit.folder()
	state.folder = folder
	state.stage = stage
	state.version = info.version
	state.low = low
	if os.clock() < state.shakeUntil then
		shaking[state] = true -- the hit that opened the crack keeps shaking
	end
end

local function chips(info: MeteorInfo.Info, stage: number)
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local toward = camera.CFrame.Position - info.base
	local position, normal = MeteorInfo.surface(info, v(toward.X, 0, toward.Z))
	FxKit.debris({
		from = position + normal,
		colors = info.palette,
		count = LOOK.chips[stage + 1],
		size = math.clamp(info.radius * 0.13, 0.4, 1.4),
		speed = 14,
		up = 12,
		gravity = 60,
		life = 1.2,
		floor = info.base.Y + 0.4,
		spread = info.radius * 0.3,
	})
	FxKit.spray(DUST, position, ColorSequence.new(info.look.body:Lerp(WHITE, 0.35)), 4 + stage * 2, normal)
end

-- Draws what one meteor should show right now.
local function apply(state: State, allowed: boolean)
	local info = state.info
	local current, max = hp(info)
	local stage = MeteorPlan.crackStage(current, max)
	if stage == 0 then
		state.seen = 0
		state.facing = nil
		if state.folder then
			clearCracks(state)
		end
		return
	end
	local low = FxKit.isLow()
	if not allowed or current <= 0 or not MeteorInfo.refresh(info) then
		if state.folder then
			clearCracks(state)
		end
		state.seen = stage
		return
	end
	if stage > state.seen then
		state.seen = stage
		chips(info, stage)
	end
	if stage ~= state.stage or low ~= state.low or info.version ~= state.version then
		draw(state, stage, low)
	end
end

local function scan()
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local limit = if FxKit.isLow() then LIMIT.low else LIMIT.high
	local damaged: { { state: State, distance: number } } = {}
	for info, state in states do
		local current, max = hp(info)
		local distance = (info.base - camera.CFrame.Position).Magnitude
		if MeteorPlan.crackStage(current, max) > 0 and distance <= limit.range then
			table.insert(damaged, { state = state, distance = distance })
		else
			apply(state, false)
		end
	end
	table.sort(damaged, function(a, b)
		return a.distance < b.distance
	end)
	for index, entry in damaged do
		apply(entry.state, index <= limit.cracked)
	end
end

local function added(info: MeteorInfo.Info)
	if states[info] or info.removed then
		return
	end
	local current, max = hp(info)
	local state: State = {
		info = info,
		connection = nil,
		seen = MeteorPlan.crackStage(current, max), -- joining late draws the cracks without the chips
		stage = 0,
		version = 0,
		low = false,
		folder = nil,
		cracks = {},
		light = nil,
		facing = nil,
		shakeUntil = 0,
		rest = nil,
	}
	states[info] = state
	state.connection = info.model:GetAttributeChangedSignal("Hp"):Connect(function()
		-- Only a new step needs work now; the scan looks after the budget.
		local now, full = hp(info)
		local stage = MeteorPlan.crackStage(now, full)
		if stage ~= state.stage and (stage < state.stage or FxKit.distance(info.base) <= LIMIT.low.range) then
			apply(state, true)
		end
	end)
end

local function removed(info: MeteorInfo.Info)
	local state = states[info]
	if state then
		states[info] = nil
		if state.connection then
			state.connection:Disconnect()
		end
		clearCracks(state)
	end
end

local function onHit(nodeId: string)
	local info = MeteorInfo.get(nodeId)
	local state = info and states[info]
	if not info or not state or FxKit.distance(info.base) > LIMIT.high.range or not MeteorInfo.refresh(info) then
		return
	end
	state.shakeUntil = os.clock() + LOOK.shakeSeconds
	shaking[state] = true
end

local function step(_: number, now: number)
	local moved: { BasePart }, frames: { CFrame } = {}, {}
	for state in shaking do
		local left = state.shakeUntil - now
		if left <= 0 then
			settle(state)
			continue
		end
		local rest = state.rest
		if not rest then
			local taken: { [BasePart]: CFrame } = {}
			for _, list in { state.info.parts, state.cracks } do
				for _, part in list do
					if part.Parent then
						taken[part] = part.CFrame
					end
				end
			end
			state.rest = taken
			rest = taken
		end
		local strength = LOOK.shake * left / LOOK.shakeSeconds
		local offset = v(math.sin(now * 71) * strength, 0, math.cos(now * 57) * strength)
		for part, frame in rest :: { [BasePart]: CFrame } do
			table.insert(moved, part)
			table.insert(frames, frame + offset)
		end
	end
	if #moved > 0 then
		Workspace:BulkMoveTo(moved, frames, Enum.BulkMoveMode.FireCFrameChanged)
	end
	for _, state in states do
		local light = state.light
		if light then
			light.Brightness = LOOK.leak.brightness * (1 + 0.45 * math.sin(now * math.pi * 2 * LOOK.leak.pulse))
		end
	end
end

-- The model is already gone, so this works from what MeteorInfo remembered.
local function onBroken(nodeId: string, position: Vector3, mutation: string)
	local info = MeteorInfo.get(nodeId)
	if info then
		local state = states[info]
		if state then
			clearCracks(state)
			state.seen = 3
		end
	end
	if FxKit.distance(position) > BREAK_RANGE then
		return
	end
	local look = if info then info.look else RarityLook.meteor(mutation, 1)
	local radius = if info then info.radius else 5
	local height = if info then info.height else 8
	local palette = if info and #info.palette > 0 then info.palette else { look.body, look.bodyDark, look.glow }
	local boss = nodeId == "BOSS"
	local rank = if boss then MeteorPlan.MAX_RANK else look.rank
	local middle = position + v(0, height * 0.45, 0)

	FxKit.debris({
		from = middle,
		colors = palette,
		count = 18 + rank * 4,
		size = math.clamp(radius * 0.22, 0.6, 2.6),
		speed = 24 + rank * 2,
		up = 22 + rank,
		gravity = 70,
		life = 1.8,
		floor = position.Y + 0.6,
		spread = radius * 0.6,
	})
	-- Glowing shards, more of them the rarer it was
	FxKit.debris({
		from = middle,
		colors = { look.glow, look.accent },
		count = 4 + rank * 3,
		size = math.clamp(radius * 0.1, 0.3, 1.2),
		speed = 36 + rank * 3,
		up = 24,
		gravity = 45,
		life = 1.3,
		material = Enum.Material.Neon,
		spread = radius * 0.3,
	})
	-- Dust ring along the ground
	local dust = ColorSequence.new(look.ground:Lerp(WHITE, 0.45))
	for index = 1, 10 do
		local angle = index / 10 * math.pi * 2
		local out = v(math.cos(angle), 0, math.sin(angle))
		FxKit.spray(DUST, position + out * radius * 0.8 + v(0, 1, 0), dust, 3, out + v(0, 0.15, 0))
	end
	FxKit.hoop(
		position + v(0, 0.5, 0),
		Vector3.yAxis,
		dust.Keypoints[1].Value,
		look.glow,
		radius,
		radius * 2.6,
		0.55,
		2
	)
	FxKit.spray(SPARKS, middle, ColorSequence.new(WHITE, look.glow), 16 + rank * 6)

	-- Flash in the rarity colour: a ball of light on the spot, not over the whole screen
	local reach = radius * (0.6 + rank * 0.05) -- never past the rock, or players digging it end up inside the ball
	local ball = FxKit.part(FxKit.folder(), Vector3.one, CFrame.new(middle), look.glow:Lerp(WHITE, 0.3), nil, 0.3)
	ball.Shape = Enum.PartType.Ball
	local light = Instance.new("PointLight")
	light.Color = look.glow
	light.Range = 20 + rank * 4
	light.Parent = ball
	FxKit.animate(0.3 + rank * 0.03, function(alpha)
		ball.Size = Vector3.one * (reach * 0.4 + reach * 1.6 * (1 - (1 - alpha) ^ 2))
		ball.Transparency = 0.3 + 0.7 * alpha
		light.Brightness = (1 + rank * 0.25) * (1 - alpha)
	end, function()
		ball:Destroy()
	end)
end

function MeteorCracks.start()
	MeteorInfo.observe(added, removed)
	FxKit.onStep(step)
	Remotes.event("NodeHit").OnClientEvent:Connect(onHit)
	Remotes.event("NodeBroken").OnClientEvent:Connect(onBroken)
	while true do
		xpcall(scan, function(message: unknown)
			warn(`[MeteorCracks] {message}`)
		end)
		task.wait(SCAN_SECONDS)
	end
end

return MeteorCracks
