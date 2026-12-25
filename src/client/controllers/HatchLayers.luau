--!strict
-- The spectacle around a hatch. Rank n plays layers 1 to n, so every rarity has everything below it plus its own:
-- 1 cracks and burst, 2 ground rings, 3 rising halo, 4 sky beam and flash, 5 shards and slow motion,
-- 6 darkness and implosion, 7 starfall and eclipse, 8 rainbow halos and wings of light.
local AudioController = require(script.Parent:WaitForChild("AudioController"))
local HatchThemes = require(script.Parent:WaitForChild("HatchThemes"))
local SceneFx = require(script.Parent:WaitForChild("SceneFx"))
local ScreenFx = require(script.Parent:WaitForChild("ScreenFx"))
local VfxController = require(script.Parent:WaitForChild("VfxController"))

-- Set up by HatchScene. Cues run once when the stage clock reaches them.
export type Show = {
	stage: SceneFx.Stage,
	rank: number,
	theme: HatchThemes.Theme,
	color: Color3,
	accent: Color3,
	shell: { Color3 }, -- egg colours
	base: Vector3, -- top of the pedestal
	middle: Vector3, -- where the egg is right now
	ground: number,
	burstAt: number,
	arriveAt: number,
	endAt: number,
	speed: number, -- stage time per real second
	cue: (at: number, run: () -> ()) -> (),
}

local HatchLayers = {}
local random = Random.new()
local WHITE = Color3.new(1, 1, 1)
local v = Vector3.new

local function floor(show: Show, lift: number?): Vector3
	return v(show.base.X, show.ground + (lift or 0.3), show.base.Z)
end

local layers: { (show: Show) -> () } = {}

-- Light escapes from each crack, then the shell goes everywhere.
layers[1] = function(show)
	local stage, rank = show.stage, show.rank
	local dust = HatchThemes.dust(stage, show.base + v(0, 2, 0), show.theme, rank)
	local leaks: { { beam: Beam, out: Vector3 } } = {}
	local count = 3 + math.floor(rank / 2)
	for index = 1, count do
		show.cue(show.burstAt * (0.3 + 0.62 * index / count), function()
			for _ = 1, if rank >= 4 then 2 else 1 do
				local out = random:NextUnitVector() * v(1, 0.7, 1) + v(0, 0.3, 0)
				local beam = SceneFx.beam(stage, show.middle, show.middle + out, show.color:Lerp(WHITE, 0.4), 0.25, 1.6)
				table.insert(leaks, { beam = beam, out = out * (4 + rank * 0.6) })
			end
			SceneFx.debris(stage, {
				count = 2 + math.floor(rank / 2),
				from = show.middle,
				size = 0.45,
				colors = show.shell,
				material = Enum.Material.SmoothPlastic,
				speed = 12,
				up = 8,
				gravity = 50,
				life = 0.9,
			})
			AudioController.play("Dig", show.middle)
			VfxController.shake(0.06 + rank * 0.02)
		end)
	end
	SceneFx.every(stage, function()
		for _, leak in leaks do
			local from, to = leak.beam.Attachment0, leak.beam.Attachment1
			if from and to then
				from.WorldPosition = show.middle
				to.WorldPosition = show.middle + leak.out
			end
		end
		return true
	end)
	show.cue(show.burstAt, function()
		for _, leak in leaks do
			leak.beam:Destroy()
		end
		table.clear(leaks)
		for index, emitter in dust do
			local point = emitter.Parent
			if point and point:IsA("Attachment") then
				point.WorldPosition = show.middle
			end
			emitter:Emit(if index == 1 then 14 + rank * 4 else 8 + rank * 3)
		end
		SceneFx.debris(stage, {
			count = 12 + rank * 2,
			from = show.middle,
			shape = "Wedge",
			size = 0.9,
			colors = show.shell,
			material = Enum.Material.SmoothPlastic,
			speed = 20 + rank * 2,
			up = 10,
			gravity = 55,
			life = 1.5,
		})
		VfxController.burst(show.middle, show.color, 20 + rank * 6)
		VfxController.shockwave(floor(show), show.color, 5 + rank * 2)
		VfxController.shake(0.2 + rank * 0.1)
		AudioController.play("Break", show.middle)
		HatchThemes.act(stage, show.middle, show.ground, show.theme, rank)
	end)
end

-- A ring runs out along the ground as the egg lands from each hop.
layers[2] = function(show)
	for index = 1, 3 do
		show.cue(show.burstAt * index / 3 - 0.02, function()
			local color = if index % 2 == 0 then show.accent else show.color
			VfxController.shockwave(floor(show, 0.2 + index * 0.1), color, 4 + index * 2 + show.rank * 0.6)
		end)
	end
end

-- A hoop climbs around the egg while a light grows, then widens under the dino.
layers[3] = function(show)
	local stage = show.stage
	local ring = SceneFx.ring(stage, CFrame.new(floor(show)), 3.5, show.color, show.accent, 0.4 + show.rank * 0.05)
	local light = Instance.new("PointLight")
	light.Color = show.color
	light.Brightness = 0
	light.Range = 12 + show.rank * 2
	light.Parent = SceneFx.point(stage, show.base + v(0, 3, 0))
	SceneFx.every(stage, function(_, now)
		local p = math.min(now / show.burstAt, 1)
		local after = math.clamp((now - show.burstAt) * 2.5, 0, 1)
		light.Brightness = p * p * (1.2 + show.rank * 0.15) * (1 - after * 0.6) -- the dino must stay readable
		local climb = show.ground + 0.3 + (now * 4) % 7
		local height = climb + (show.base.Y + 0.2 - climb) * after
		ring.frame = CFrame.new(show.base.X, height, show.base.Z)
		ring.radius = 3.5 + after * (1 + show.rank * 0.25)
		ring.spin = 2 + p * 6
		return true
	end)
end

-- A column of light finds the egg and carries the dino down.
layers[4] = function(show)
	local stage = show.stage
	show.cue(show.burstAt * 0.45, function()
		local top = v(show.base.X, show.base.Y + 90, show.base.Z)
		local outer = SceneFx.beam(stage, floor(show), top, show.color, 0, 0)
		local core = SceneFx.beam(stage, floor(show), top, show.color:Lerp(WHITE, 0.7), 0, 0)
		outer.Transparency, core.Transparency = NumberSequence.new(0.7, 0.95), NumberSequence.new(0.45, 0.9)
		local width = 4 + show.rank * 0.5
		SceneFx.tween(outer, 0.5, { Width0 = width, Width1 = width * 1.4 })
		SceneFx.tween(core, 0.5, { Width0 = width * 0.3, Width1 = width * 0.4 })
		show.cue(show.arriveAt, function()
			SceneFx.tween(outer, 0.7, { Width0 = 0, Width1 = 0 })
			SceneFx.tween(core, 0.7, { Width0 = 0, Width1 = 0 })
		end)
	end)
	show.cue(show.burstAt, function()
		ScreenFx.flash(show.color:Lerp(WHITE, 0.6), 0.25 + show.rank * 0.06)
	end)
end

-- Shards gather and circle. Time almost stops as the shell gives way.
layers[5] = function(show)
	local stage = show.stage
	local center = show.base + v(0, 2.5, 0)
	local size = v(0.35, 1.3, 0.6)
	local material = show.theme.material
	local orbit =
		SceneFx.orbit(stage, center, 6 + show.rank, size, show.theme.colors[1], show.theme.colors[2], material)
	orbit.radius = 14
	SceneFx.every(stage, function(dt, now)
		local p = math.min(now / show.burstAt, 1)
		local goal = if show.rank >= 6 and p > 0.75 then 0.6 else 6 -- layer 6 pulls them all the way in
		orbit.radius += (goal - orbit.radius) * math.min(dt * 5, 1)
		orbit.spin = 1.2 + p * p * 7
		return now < show.burstAt
	end)
	ScreenFx.bars(true)
	show.cue(show.burstAt * 0.93, function()
		show.speed = 0.3
	end)
	show.cue(show.burstAt + 0.08, function()
		show.speed = 1
		SceneFx.scatter(stage, orbit, center, 30)
	end)
end

-- The world dims, a dark sphere closes on the egg, and three waves come back out.
layers[6] = function(show)
	local stage = show.stage
	show.cue(show.burstAt * 0.3, function()
		ScreenFx.darken(0.5 + (show.rank - 6) * 0.15, show.color, 0.8)
	end)
	show.cue(show.burstAt * 0.6, function()
		local sphere = SceneFx.part(stage, {
			shape = "Ball",
			size = Vector3.one * 15,
			cframe = CFrame.new(show.middle),
			color = show.color:Lerp(Color3.new(), 0.75),
			material = Enum.Material.ForceField,
			transparency = 0.1,
		})
		SceneFx.tween(
			sphere,
			math.max(show.burstAt * 0.42, 0.3),
			{ Size = Vector3.one * 0.5 },
			Enum.EasingStyle.Quart,
			Enum.EasingDirection.In
		)
		show.cue(show.burstAt, function()
			sphere:Destroy()
		end)
	end)
	for index = 0, 2 do
		show.cue(show.burstAt + 0.1 + index * 0.16, function()
			local color = if index == 1 then show.accent else show.color
			VfxController.shockwave(show.base + v(0, index * 1.2, 0), color, 14 + index * 5)
		end)
	end
	show.cue(show.arriveAt, function()
		VfxController.shake(0.7)
		VfxController.burst(show.base + v(0, 2, 0), show.accent, 60)
	end)
	show.cue(show.endAt - 0.6, function()
		ScreenFx.darken(0, WHITE, 0.6)
	end)
end

-- Stars rain down the whole time and a black sun with a burning rim opens behind the dino.
layers[7] = function(show)
	local stage = show.stage
	local nextStar = show.burstAt * 0.25
	SceneFx.every(stage, function(_, now)
		if now >= nextStar and now < show.endAt - 0.8 then
			nextStar = now + random:NextNumber(0.1, 0.22)
			local angle, reach = random:NextNumber(0, math.pi * 2), random:NextNumber(6, 20)
			local spot = floor(show) + v(math.cos(angle) * reach, 0, math.sin(angle) * reach)
			HatchThemes.streak(stage, spot, if random:NextNumber() < 0.5 then show.accent else WHITE, 1.2)
		end
		return true
	end)
	show.cue(show.burstAt + 0.15, function()
		-- Stays straight behind the dino while the camera circles.
		local function facing(): CFrame
			local camera = workspace.CurrentCamera
			local away = if camera then (show.base - camera.CFrame.Position) * v(1, 0, 1) else Vector3.zAxis
			local out = if away.Magnitude > 0.1 then away.Unit else Vector3.zAxis
			return CFrame.lookAlong(show.base + v(0, 6, 0) + out * 8, out)
		end
		local upright, flat = CFrame.Angles(0, math.pi / 2, 0), CFrame.Angles(math.pi / 2, 0, 0)
		local sun = SceneFx.part(stage, {
			shape = "Cylinder",
			size = v(0.2, 0.5, 0.5),
			cframe = facing() * upright,
			color = Color3.fromRGB(8, 5, 15),
			material = Enum.Material.SmoothPlastic,
		})
		SceneFx.tween(sun, 0.7, { Size = v(0.2, 15, 15) }, Enum.EasingStyle.Back)
		local rim = SceneFx.ring(stage, facing() * flat, 0.5, show.color, show.accent, 1.1)
		SceneFx.every(stage, function(dt)
			local frame = facing()
			sun.CFrame = frame * upright
			rim.frame = frame * flat
			rim.radius += (7.8 - rim.radius) * math.min(dt * 6, 1)
			return true
		end)
	end)
end

-- Rainbow halos stack up like a tower, and wings of light unfold behind the dino.
layers[8] = function(show)
	local stage = show.stage
	local halos: { SceneFx.Ring } = {}
	for index = 1, 4 do
		halos[index] = SceneFx.ring(stage, CFrame.new(show.base), 0.1, show.color, show.accent, 0.5)
		halos[index].spin = if index % 2 == 0 then -3 else 3
	end
	local wings: { { beam: Beam, side: number, order: number } } = {}
	show.cue(show.burstAt + 0.3, function()
		for _, side in { -1, 1 } do
			for order = 1, 4 do
				local tint = if order % 2 == 0 then WHITE else show.accent
				local beam = SceneFx.beam(stage, show.base, show.base, tint, 1.4, 0.2)
				beam.Transparency = NumberSequence.new(0.45, 0.95)
				table.insert(wings, { beam = beam, side = side, order = order })
			end
		end
	end)
	SceneFx.every(stage, function(_, now)
		local grow = math.clamp(now / show.burstAt, 0, 1)
		for index, halo in halos do
			local tilt = CFrame.Angles(math.sin(now + index) * 0.25, 0, math.cos(now * 0.8 + index) * 0.25)
			halo.frame = CFrame.new(show.base + v(0, index * 2.6 - 1, 0)) * tilt
			halo.radius = grow * (4 + index * 0.8)
			local hue = (now * 0.25 + index * 0.17) % 1
			for part, beam in halo.beams do
				beam.Color = ColorSequence.new(
					Color3.fromHSV((hue + part * 0.2) % 1, 0.6, 1),
					Color3.fromHSV((hue + part * 0.2 + 0.2) % 1, 0.6, 1)
				)
			end
		end
		local unfold = math.clamp((now - show.burstAt - 0.3) / 0.8, 0, 1)
		local camera = workspace.CurrentCamera
		local right = if camera then camera.CFrame.RightVector else Vector3.xAxis
		local root = show.base + v(0, 5, 0)
		for _, wing in wings do
			local angle = (1.15 - wing.order * 0.36) * unfold + math.sin(now * 2.5) * 0.1
			local reach = (11 - wing.order * 1.3) * unfold
			local from, to = wing.beam.Attachment0, wing.beam.Attachment1
			if from and to then
				from.WorldPosition = root
				to.WorldPosition = root + right * wing.side * math.cos(angle) * reach + v(0, math.sin(angle) * reach, 0)
			end
		end
		return true
	end)
	show.cue(show.arriveAt, function()
		ScreenFx.flash(show.accent, 0.2)
		VfxController.shockwave(show.base, show.accent, 26)
		SceneFx.debris(stage, {
			count = 30,
			from = show.base + v(0, 9, 0),
			size = 0.5,
			colors = { show.accent, WHITE },
			material = Enum.Material.Neon,
			speed = 14,
			up = 6,
			gravity = 4,
			life = 2.4,
			sway = 2,
		})
	end)
end

function HatchLayers.build(show: Show)
	for rank = 1, show.rank do
		layers[rank](show)
	end
end

return HatchLayers
