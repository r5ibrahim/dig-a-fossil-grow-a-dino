--!strict
-- Short world effects for rare finds; RewardFx adds the ones for purchases and rebirths. Each runs on its own
-- stage for a few seconds, and one shared connection steps them all only while something is playing.
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local HatchThemes = require(script.Parent:WaitForChild("HatchThemes"))
local SceneFx = require(script.Parent:WaitForChild("SceneFx"))
local ScreenFx = require(script.Parent:WaitForChild("ScreenFx"))
local VfxController = require(script.Parent:WaitForChild("VfxController"))

export type Follow = () -> Vector3? -- where the player's feet are; nil when they are gone
export type Look = { rank: number, color: Color3, accent: Color3 }
export type Moment = { stage: SceneFx.Stage, endsAt: number, models: { Model } }

local MomentFx = {}
local MAX_MOMENTS = 4
local SHAKE_RANGE = 60
local WHITE = Color3.new(1, 1, 1)
local v = Vector3.new
local moments: { Moment } = {}
local connection: RBXScriptConnection? = nil

local function stop(index: number)
	local moment = table.remove(moments, index)
	if moment then
		SceneFx.destroy(moment.stage)
		for _, model in moment.models do
			model:Destroy()
		end
	end
	if #moments == 0 and connection then
		connection:Disconnect()
		connection = nil
	end
end

local function stepAll(dt: number)
	for index = #moments, 1, -1 do
		local moment = moments[index]
		local ok = xpcall(SceneFx.step, function(message: unknown)
			warn(`[MomentFx] {message}`)
		end, moment.stage, math.min(dt, 0.1))
		if not ok or moment.stage.now >= moment.endsAt then
			stop(index)
		end
	end
end

-- Returns nil when the player asked for calm effects or is too far away; callers then keep to a plain burst.
function MomentFx.begin(position: Vector3, seconds: number): Moment?
	local camera = Workspace.CurrentCamera
	if ScreenFx.isCalm() or not camera or (camera.CFrame.Position - position).Magnitude > 180 then
		return nil
	end
	if #moments >= MAX_MOMENTS then
		stop(1)
	end
	local moment: Moment = { stage = SceneFx.new(position), endsAt = seconds, models = {} }
	table.insert(moments, moment)
	if not connection then
		connection = RunService.PreRender:Connect(stepAll)
	end
	return moment
end

local function shakeNear(position: Vector3, strength: number)
	local camera = Workspace.CurrentCamera
	if camera then
		local distance = (camera.CFrame.Position - position).Magnitude
		VfxController.shake(strength * math.max(0, 1 - distance / SHAKE_RANGE))
	end
end

-- Emitters need a frame before their first burst.
function MomentFx.emitSoon(stage: SceneFx.Stage, emitters: { ParticleEmitter }, count: number)
	task.delay(0.05, function()
		if stage.alive then
			for _, emitter in emitters do
				emitter:Emit(count)
			end
		end
	end)
end

function MomentFx.column(stage: SceneFx.Stage, position: Vector3, look: Look, height: number, seconds: number)
	local beam = SceneFx.beam(stage, position, position + v(0, height, 0), look.color:Lerp(WHITE, 0.3), 0, 0)
	local width = 1.5 + look.rank * 0.4
	SceneFx.tween(beam, 0.25, { Width0 = width, Width1 = width })
	task.delay(seconds, function()
		SceneFx.tween(beam, 0.4, { Width0 = 0, Width1 = 0 })
	end)
end

-- Rarer things get bigger bursts, more shockwaves and a harder shake.
function MomentFx.celebrate(position: Vector3, look: Look)
	local rank = look.rank
	VfxController.burst(position, look.color, 24 + rank * 7)
	VfxController.burst(position + v(0, 2, 0), look.accent, 12 + rank * 5)
	for index = 0, math.ceil(rank / 3) - 1 do
		task.delay(index * 0.18, function()
			local color = if index % 2 == 0 then look.color else look.accent
			VfxController.shockwave(position + v(0, 0.3 + index * 0.5, 0), color, 4 + rank * 2.5)
		end)
	end
	shakeNear(position, 0.2 + rank * 0.12)
end

-- A mutated node breaks open: its element first, then a hoop, a column of light and falling stars as it gets rarer.
function MomentFx.eruption(position: Vector3, look: Look, theme: HatchThemes.Theme)
	MomentFx.celebrate(position, look)
	local rank = look.rank
	local moment = MomentFx.begin(position, 2.6)
	if not moment then
		return
	end
	local stage = moment.stage
	MomentFx.emitSoon(stage, HatchThemes.dust(stage, position + v(0, 1.5, 0), theme, rank), 8 + rank * 3)
	SceneFx.debris(stage, {
		count = 5 + rank * 2,
		from = position + v(0, 1.5, 0),
		shape = theme.shape,
		size = 0.6,
		colors = theme.colors,
		material = theme.material,
		speed = 14 + rank,
		up = 14,
		gravity = 50,
		life = 1.3,
	})
	if rank >= 3 then
		HatchThemes.act(stage, position + v(0, 1.5, 0), position.Y, theme, rank - 2)
	end
	if rank >= 4 then
		MomentFx.column(stage, position, look, 40 + rank * 5, 1.4)
	end
	if rank >= 5 then
		local ring = SceneFx.ring(stage, CFrame.new(position), 1, look.color, look.accent, 0.5)
		SceneFx.every(stage, function(dt, now)
			ring.frame = CFrame.new(position + v(0, 0.5 + now * 4, 0))
			ring.radius += dt * 3
			return true
		end)
	end
	if rank >= 6 then
		ScreenFx.flash(look.color, 0.1 + rank * 0.03)
	end
	if rank >= 7 then
		for index = 1, 8 do
			task.delay(0.3 + index * 0.13, function()
				if stage.alive then
					local spot = position + v(math.cos(index * 2.4), 0, math.sin(index * 2.4)) * (5 + index)
					HatchThemes.streak(stage, spot, if index % 2 == 0 then look.accent else look.color, 1)
				end
			end)
		end
	end
end

-- Hoops tighten around the player as they lift rare loot, one more for every two ranks.
function MomentFx.claim(follow: Follow, look: Look, theme: HatchThemes.Theme)
	local start = follow()
	if not start then
		return
	end
	VfxController.burst(start + v(0, 4, 0), look.color, 10 + look.rank * 5)
	local moment = MomentFx.begin(start, 1.5)
	if not moment then
		return
	end
	local stage = moment.stage
	MomentFx.emitSoon(stage, HatchThemes.dust(stage, start + v(0, 5, 0), theme, look.rank), 5 + look.rank * 2)
	for index = 1, 1 + math.floor(look.rank / 2) do
		local ring = SceneFx.ring(stage, CFrame.new(start), 7, look.color, look.accent, 0.3 + look.rank * 0.04)
		SceneFx.every(stage, function(_, now)
			local p = math.clamp((now - index * 0.1) / 0.8, 0, 1)
			ring.frame = CFrame.new((follow() or start) + v(0, p * p * 6, 0))
			ring.radius = math.max(7 * (1 - p * p), 0.05)
			ring.spin = 4 + p * 10
			return true
		end)
	end
end

-- Loot made it home: a column of light, and confetti in its colours.
function MomentFx.secured(follow: Follow, look: Look, theme: HatchThemes.Theme)
	local start = follow()
	if not start then
		return
	end
	VfxController.burst(start + v(0, 3, 0), look.color, 16 + look.rank * 6)
	VfxController.shockwave(start + v(0, 0.3, 0), look.color, 5 + look.rank * 1.5)
	local moment = MomentFx.begin(start, 3)
	if not moment then
		return
	end
	local stage = moment.stage
	MomentFx.column(stage, start, look, 30 + look.rank * 6, 0.9)
	for wave = 0, math.floor(look.rank / 3) do
		task.delay(wave * 0.3, function()
			local from = follow()
			if stage.alive and from then
				SceneFx.debris(stage, {
					count = 10 + look.rank,
					from = from + v(0, 5, 0),
					size = 0.5,
					colors = { look.color, look.accent, theme.colors[1], WHITE },
					material = Enum.Material.SmoothPlastic,
					speed = 14,
					up = 16,
					gravity = 9,
					life = 2.2,
					sway = 2.5,
				})
			end
		end)
	end
	if look.rank >= 6 then
		ScreenFx.flash(look.color, 0.25)
	end
end

return MomentFx
