--!strict
-- Plays the hatch: a copy of the egg shakes, cracks and bursts, and a copy of the dino arrives. Cosmetic only,
-- since the dino is already saved and in the pen. Every way out goes through finish(), which undoes everything.
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ui = script.Parent.Parent:WaitForChild("ui")
local AudioController = require(script.Parent:WaitForChild("AudioController"))
local Banner = require(ui:WaitForChild("Banner"))
local EggAnimator = require(script.Parent:WaitForChild("EggAnimator"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local HatchCamera = require(script.Parent:WaitForChild("HatchCamera"))
local HatchCast = require(script.Parent:WaitForChild("HatchCast"))
local HatchLayers = require(script.Parent:WaitForChild("HatchLayers"))
local HatchMoves = require(script.Parent:WaitForChild("HatchMoves"))
local HatchThemes = require(script.Parent:WaitForChild("HatchThemes"))
local ModelRig = require(script.Parent:WaitForChild("ModelRig"))
local RarityLook = require(Shared:WaitForChild("RarityLook"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local SceneFx = require(script.Parent:WaitForChild("SceneFx"))
local ScreenFx = require(script.Parent:WaitForChild("ScreenFx"))
local Types = require(Shared:WaitForChild("Types"))
local UIKit = require(ui:WaitForChild("UIKit"))
local VfxController = require(script.Parent:WaitForChild("VfxController"))

-- Seconds per rank: until the shell bursts, until the dino has arrived, and how long it then poses.
local BURST = { 0.8, 1, 1.2, 1.5, 1.7, 2, 2.2, 2.5 }
local ARRIVE = { 0.5, 0.6, 0.7, 0.8, 0.8, 0.9, 0.9, 1 }
local POSE = { 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.4, 1.6 }
local CALM = { burst = 0.5, arrive = 0.5, pose = 0.8 }
local LEAVE_SECONDS = 0.35
local SKIP_GUARD = 0.5 -- so the tap that started the hatch does not also skip it
local HARD_LIMIT = 10 -- real seconds after which a scene is ended no matter what
local MAX_DISTANCE = 140
local BIND = "HatchSceneStep"
local smooth = HatchMoves.smooth

type Scene = {
	record: Types.DinoRecord,
	name: string,
	show: HatchLayers.Show,
	cues: { { at: number, run: () -> () } },
	egg: HatchCast.Egg,
	dino: HatchCast.Dino,
	home: CFrame, -- pedestal top, as the egg stood
	stand: CFrame, -- same place, facing where the camera will be
	burst: boolean,
	revealed: boolean,
	calm: boolean,
	camera: HatchCamera.Shot?,
	connections: { RBXScriptConnection },
}

local HatchScene = {}
local localPlayer = Players.LocalPlayer
local active: Scene? = nil

local function attempt(what: string, run: () -> ())
	xpcall(run, function(message: unknown)
		warn(`[HatchScene] {what}: {message}`)
	end)
end

local function reveal(scene: Scene)
	if scene.revealed then
		return
	end
	scene.revealed = true
	attempt("banner", function()
		Banner.showHatch(scene.record, true)
	end)
end

local function finish()
	local scene = active
	if not scene then
		return
	end
	active = nil
	UIKit.holdPrompts("hatch", false)
	pcall(RunService.UnbindFromRenderStep, RunService, BIND)
	for _, connection in scene.connections do
		connection:Disconnect()
	end
	local shot = scene.camera
	if shot then
		attempt("camera", function()
			HatchCamera.release(shot)
		end)
	end
	attempt("screen", ScreenFx.clear)
	EggAnimator.setSceneHides(false)
	attempt("props", function()
		SceneFx.destroy(scene.show.stage)
		scene.egg.rig.model:Destroy()
		scene.dino.rig.model:Destroy()
	end)
	reveal(scene) -- a skipped scene still tells the player what they got
end

local function poseEgg(scene: Scene, now: number)
	local show, rig = scene.show, scene.egg.rig
	local p = math.min(now / show.burstAt, 1)
	local offset, scale = CFrame.identity, Vector3.one * (1 + p * 0.08)
	if not scene.calm then
		offset, scale = HatchMoves.eggs[show.rank](p, now)
	end
	ModelRig.pose(rig, scene.home * offset, scale)
	show.middle = (scene.home * offset) * (rig.center * scale)
	local open = p * (#scene.egg.cracks + 1)
	for index, crack in scene.egg.cracks do
		crack.Transparency = if index <= open then 0 else 1
	end
end

local function poseDino(scene: Scene, now: number)
	local show, dino = scene.show, scene.dino
	local arrival = math.clamp((now - show.burstAt) / (show.arriveAt - show.burstAt), 0, 1)
	local since = now - show.arriveAt
	local offset: CFrame, scale: Vector3
	if scene.calm then
		offset, scale = CFrame.identity, Vector3.one * smooth(arrival)
	elseif arrival < 1 then
		offset, scale = HatchMoves.dinos[show.rank](arrival, now)
	else
		offset, scale = HatchMoves.rest(show.rank, since)
	end
	local leaving = 1 - smooth((now - (show.endAt - LEAVE_SECONDS)) / LEAVE_SECONDS)
	scale = (scale * dino.scale * leaving):Max(Vector3.one * 0.02)
	local roar = smooth(since / 0.25) * (1 - 0.8 * smooth((since - 0.8) / 0.5))
	local pose = if scene.calm then nil else HatchMoves.roar(show.rank, roar, now)
	ModelRig.pose(dino.rig, scene.stand * offset, scale, pose)
	-- Solid light at first; the real colours come through as it lands.
	dino.coat.FillTransparency = dino.clear * smooth((arrival - 0.35) / 0.65)
end

local function burst(scene: Scene)
	scene.burst = true
	scene.egg.rig.model:Destroy()
	poseDino(scene, scene.show.stage.now) -- in place before it is first drawn
	scene.dino.rig.model.Parent = scene.show.stage.folder
	AudioController.play("Hatch", scene.home.Position)
end

local function step(scene: Scene, dt: number)
	local show = scene.show
	SceneFx.step(show.stage, math.min(dt, 0.1) * show.speed)
	local now = show.stage.now
	if now >= show.endAt then
		finish()
		return
	end
	if scene.burst then
		poseDino(scene, now)
	else
		poseEgg(scene, now)
	end
	local index = 1
	while index <= #scene.cues do -- cues may add more cues
		if scene.cues[index].at <= now then
			local cue = table.remove(scene.cues, index)
			if cue then
				cue.run()
			end
		else
			index += 1
		end
	end
	if scene.camera then
		HatchCamera.pose(scene.camera, show, now)
	end
end

local function newScene(record: Types.DinoRecord, def: Types.DinoDef, info: EggAnimator.EggInfo): Scene?
	local look = RarityLook.dino(def.id)
	local camera = Workspace.CurrentCamera
	if not look or not camera then
		return nil
	end
	local calm = ScreenFx.isCalm()
	local egg = HatchCast.egg(info.tier, info.mutation, look.color)
	local dino = HatchCast.dino(def, record, look.rank, look.color)
	if not egg or not dino then
		return nil
	end
	local base = info.rest.Position
	local eggDef = GameConfig.Eggs[info.tier]
	local burstAt = if calm then CALM.burst else BURST[look.rank]
	local arriveAt = burstAt + (if calm then CALM.arrive else ARRIVE[look.rank])
	local cues: { { at: number, run: () -> () } } = {}
	local stage = SceneFx.new(base)

	local usesCamera = look.rank >= HatchCamera.MIN_RANK and not calm
	local toCamera = camera.CFrame.Position - base
	local angle = math.atan2(toCamera.Z, toCamera.X) + (if usesCamera then HatchCamera.SWEEP[look.rank] else 0)
	local facing = Vector3.new(math.cos(angle), 0, math.sin(angle))
	return {
		record = record,
		name = def.name,
		show = {
			stage = stage,
			rank = look.rank,
			theme = HatchThemes.forDino(def),
			color = look.color,
			accent = look.accent,
			shell = { eggDef.color, eggDef.accent },
			base = base,
			middle = base + Vector3.new(0, 2, 0),
			ground = 0, -- floors are at y = 0 everywhere
			burstAt = burstAt,
			arriveAt = arriveAt,
			endAt = arriveAt + (if calm then CALM.pose else POSE[look.rank]),
			speed = 1,
			cue = function(at: number, run: () -> ())
				table.insert(cues, { at = at, run = run })
			end,
		},
		cues = cues,
		egg = egg,
		dino = dino,
		home = info.rest,
		stand = CFrame.lookAlong(base, facing),
		burst = false,
		revealed = false,
		calm = calm,
		camera = nil,
		connections = {},
	}
end

local function direct(scene: Scene)
	local show = scene.show
	show.cue(show.burstAt, function()
		burst(scene)
	end)
	if scene.calm then
		local dust = HatchThemes.dust(show.stage, show.base + Vector3.new(0, 2, 0), show.theme, 1)
		show.cue(show.burstAt, function()
			dust[1]:Emit(6 + show.rank)
		end)
	else
		HatchLayers.build(show)
	end
	if scene.record.mutation ~= "Normal" then
		local theme = HatchThemes.forMutation(scene.record.mutation)
		local dust = HatchThemes.dust(show.stage, show.base + Vector3.new(0, 3, 0), theme, show.rank)
		show.cue(show.arriveAt, function()
			for _, emitter in dust do
				emitter:Emit(if scene.calm then 6 else 26)
			end
		end)
	end
	show.cue(show.arriveAt, function()
		AudioController.play("Evolve", show.base)
		VfxController.popup(`{scene.name}!`, show.color, show.base + Vector3.new(0, 9 + show.rank * 0.5, 0))
		reveal(scene)
	end)
end

-- Dying, respawning or losing the camera ends the scene.
local function watch(scene: Scene)
	local character = localPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local signals: { RBXScriptSignal<...any> } = {
		localPlayer.CharacterRemoving,
		localPlayer.CharacterAdded,
		Workspace:GetPropertyChangedSignal("CurrentCamera"),
		GuiService:GetPropertyChangedSignal("ReducedMotionEnabled"),
	}
	if humanoid then
		table.insert(signals, humanoid.Died)
	end
	for _, signal in signals do
		table.insert(scene.connections, signal:Connect(finish))
	end
end

local function play(record: Types.DinoRecord)
	finish()
	local info = EggAnimator.takeHatched()
	local def = GameConfig.DinoById[record.id]
	local camera = Workspace.CurrentCamera
	local inView = info and camera and (camera.CFrame.Position - info.rest.Position).Magnitude <= MAX_DISTANCE
	local scene = if def and info and inView then newScene(record, def, info) else nil
	if not scene then
		AudioController.play("Hatch")
		Banner.showHatch(record, false)
		return
	end
	active = scene
	UIKit.holdPrompts("hatch", true)
	watch(scene)
	UIKit.closeAll() -- the incubator window would cover the egg
	EggAnimator.setSceneHides(true)
	if scene.show.rank >= HatchCamera.MIN_RANK and not scene.calm then
		scene.camera = HatchCamera.take(scene.show.base)
	end
	direct(scene)
	poseEgg(scene, 0)
	scene.egg.rig.model.Parent = scene.show.stage.folder
	RunService:BindToRenderStep(BIND, Enum.RenderPriority.Camera.Value, function(dt)
		if active ~= scene then
			return
		end
		local ok = xpcall(step, function(message: unknown)
			warn(`[HatchScene] {message}`)
		end, scene, dt)
		if not ok then
			finish()
		end
	end)
	task.delay(SKIP_GUARD, function()
		if active == scene then
			ScreenFx.setSkip(finish)
		end
	end)
	task.delay(HARD_LIMIT, function()
		if active == scene then
			finish()
		end
	end)
end

-- True while a hatch is on screen, so other moments can stay quiet.
function HatchScene.isPlaying(): boolean
	return active ~= nil
end

function HatchScene.start()
	Remotes.event("Hatched").OnClientEvent:Connect(function(record: Types.DinoRecord)
		local ok = xpcall(play, function(message: unknown)
			warn(`[HatchScene] {message}`)
		end, record)
		if ok then
			return
		elseif active then
			finish()
		else
			Banner.showHatch(record, false)
		end
	end)
end

return HatchScene
