--!strict
-- What plays when a player buys a tool, mount or trail, or is reborn. Built on MomentFx's stages.
local HatchThemes = require(script.Parent:WaitForChild("HatchThemes"))
local ModelRig = require(script.Parent:WaitForChild("ModelRig"))
local MomentFx = require(script.Parent:WaitForChild("MomentFx"))
local SceneFx = require(script.Parent:WaitForChild("SceneFx"))
local ScreenFx = require(script.Parent:WaitForChild("ScreenFx"))
local VfxController = require(script.Parent:WaitForChild("VfxController"))

local RewardFx = {}
local WHITE = Color3.new(1, 1, 1)
local v = Vector3.new

-- A copy of something just bought turns above the player's head. It is destroyed with the moment.
function RewardFx.showcase(
	follow: MomentFx.Follow,
	look: MomentFx.Look,
	theme: HatchThemes.Theme,
	model: Model,
	size: number
)
	local start = follow()
	local moment = if start then MomentFx.begin(start, 2.8) else nil
	local rig = if moment then ModelRig.puppet(model) else nil
	if start then
		MomentFx.celebrate(start + v(0, 1, 0), look)
	end
	if not start or not moment or not rig then
		model:Destroy()
		return
	end
	table.insert(moment.models, model)
	local stage = moment.stage
	local scale = size / math.max(rig.size.X, rig.size.Y, rig.size.Z)
	local middle = CFrame.new(-rig.center * scale)
	local ring = SceneFx.ring(stage, CFrame.new(start), 3, look.color, look.accent, 0.35 + look.rank * 0.05)
	SceneFx.every(stage, function(_, now)
		local feet = follow() or start
		local grow = math.min(now / 0.4, 1) * math.clamp((2.8 - now) / 0.4, 0.02, 1)
		local center = CFrame.new(feet + v(0, 9 + math.sin(now * 3) * 0.3, 0)) * CFrame.Angles(0, now * 3.5, 0.25)
		ModelRig.pose(
			rig,
			center * CFrame.new(middle.Position * math.max(grow, 0.02)),
			Vector3.one * scale * math.max(grow, 0.02)
		)
		ring.frame = CFrame.new(feet + v(0, 9, 0)) * CFrame.Angles(math.sin(now * 2) * 0.4, 0, 0.3)
		ring.radius = grow * (size * 0.6 + 0.8)
		return true
	end)
	model.Parent = stage.folder
	MomentFx.emitSoon(stage, HatchThemes.dust(stage, start + v(0, 9, 0), theme, look.rank), 8 + look.rank * 3)
	if look.rank >= 5 then
		HatchThemes.act(stage, start + v(0, 5, 0), start.Y, theme, look.rank - 2)
	end
	if look.rank >= 6 then
		MomentFx.column(stage, start, look, 60, 1.8)
		ScreenFx.flash(look.color, 0.3)
	end
end

-- The new mount gallops a lap around the player.
function RewardFx.gallop(follow: MomentFx.Follow, look: MomentFx.Look, theme: HatchThemes.Theme, model: Model)
	local start = follow()
	local moment = if start then MomentFx.begin(start, 3) else nil
	local rig = if moment then ModelRig.puppet(model) else nil
	if start then
		MomentFx.celebrate(start + v(0, 1, 0), look)
	end
	if not start or not moment or not rig then
		model:Destroy()
		return
	end
	table.insert(moment.models, model)
	local stage = moment.stage
	local scale = (4 + look.rank * 0.4) / math.max(rig.size.X, rig.size.Y, rig.size.Z)
	local nextDust = 0
	SceneFx.every(stage, function(_, now)
		local feet = follow() or start
		local size = scale * math.max(math.min(now / 0.3, 1) * math.clamp((3 - now) / 0.3, 0, 1), 0.02)
		local angle = now * 4.6
		local out = v(math.cos(angle), 0, math.sin(angle))
		local spot = feet + out * 8 + v(0, math.abs(math.sin(now * 12)) * 0.9, 0)
		local forward = v(-math.sin(angle), 0, math.cos(angle))
		local swing = math.sin(now * 12)
		local stride = CFrame.Angles(swing * 0.7, 0, 0)
		local back = CFrame.Angles(-swing * 0.7, 0, 0)
		ModelRig.pose(rig, CFrame.lookAlong(spot, forward) * CFrame.Angles(swing * 0.08, 0, 0), Vector3.one * size, {
			LegL = stride,
			LegR = back,
			LegFL = stride,
			LegBR = stride,
			LegFR = back,
			LegBL = back,
			WingL = CFrame.Angles(0, 0, -swing * 0.7),
			WingR = CFrame.Angles(0, 0, swing * 0.7),
			Jaw = CFrame.Angles(-0.25, 0, 0),
		})
		if now >= nextDust then
			nextDust = now + 0.18
			VfxController.burst(v(spot.X, feet.Y + 0.3, spot.Z), theme.colors[1], 5)
		end
		return true
	end)
	model.Parent = stage.folder
	if look.rank >= 5 then
		HatchThemes.act(stage, start + v(0, 3, 0), start.Y, theme, look.rank - 2)
	end
end

-- Comets in the trail's own colours wind up around the player.
function RewardFx.ribbons(follow: MomentFx.Follow, look: MomentFx.Look, colors: { Color3 })
	local start = follow()
	if not start then
		return
	end
	MomentFx.celebrate(start + v(0, 1, 0), look)
	local moment = MomentFx.begin(start, 2.4)
	if not moment then
		return
	end
	local stage = moment.stage
	local count = math.max(#colors, 3)
	local orbit = SceneFx.orbit(stage, start, count, Vector3.one * 0.5, colors[1], colors[#colors])
	for index, part in orbit.parts do
		local color = colors[(index - 1) % #colors + 1]
		part.Color = color
		local upper, lower = Instance.new("Attachment"), Instance.new("Attachment")
		upper.Position = v(0, 0.4, 0)
		lower.Position = v(0, -0.4, 0)
		upper.Parent = part
		lower.Parent = part
		local trail = Instance.new("Trail")
		trail.Attachment0 = upper
		trail.Attachment1 = lower
		trail.Color = ColorSequence.new(color)
		trail.Transparency = NumberSequence.new(0.1, 1)
		trail.Lifetime = 0.5
		trail.LightEmission = 0.8
		trail.LightInfluence = 0
		trail.FaceCamera = true
		trail.Parent = part
	end
	orbit.spin = 9
	orbit.wave = 0
	SceneFx.every(stage, function(_, now)
		orbit.center = follow() or start
		orbit.height = now * 4.5
		orbit.radius = 4.5 - now * 1.4
		return true
	end)
end

-- Rebirth: the player stands in a pillar of light while hoops climb it, then everything lets go at once.
function RewardFx.rebirth(follow: MomentFx.Follow, look: MomentFx.Look, theme: HatchThemes.Theme)
	local start = follow()
	if not start then
		return
	end
	local rank = look.rank
	local moment = MomentFx.begin(start, 3.6)
	if not moment then
		MomentFx.celebrate(start + v(0, 1, 0), look)
		return
	end
	local stage = moment.stage
	MomentFx.column(stage, start, look, 90, 1.7)
	for index = 1, 2 + math.ceil(rank / 2) do
		local ring = SceneFx.ring(stage, CFrame.new(start), 5, look.color, look.accent, 0.5)
		ring.spin = if index % 2 == 0 then -6 else 6
		SceneFx.every(stage, function(_, now)
			local climb = (now * 1.1 + index * 0.25) % 1
			local open = if now < 1.6 then 1 else 1 + (now - 1.6) * 5
			ring.frame = CFrame.new((follow() or start) + v(0, climb * 10, 0))
			ring.radius = (4.5 - climb * 2) * open * math.min(now / 0.3, 1)
			if now > 1.6 then
				for _, beam in ring.beams do
					beam.Transparency = NumberSequence.new(math.clamp((now - 1.6) / 0.8, 0.15, 1))
				end
			end
			return true
		end)
	end
	local dust = HatchThemes.dust(stage, start + v(0, 3, 0), theme, rank)
	task.delay(1.6, function()
		local feet = follow()
		if stage.alive and feet then
			for _, emitter in dust do
				emitter:Emit(20 + rank * 4)
			end
			MomentFx.celebrate(feet + v(0, 1, 0), look)
			HatchThemes.act(stage, feet + v(0, 3, 0), feet.Y, theme, rank)
			ScreenFx.flash(look.color:Lerp(WHITE, 0.6), 0.3 + rank * 0.05)
		end
	end)
end

return RewardFx
