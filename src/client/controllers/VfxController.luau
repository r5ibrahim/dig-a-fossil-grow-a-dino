--!strict
-- Pooled one-shot effects: particle bursts, floating text, camera shake and camera kicks.
local GuiService = game:GetService("GuiService")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))

local BURST_POOL = 20
local POPUP_POOL = 20
local WAVE_POOL = 8
local MAX_BURST = 80
local LOW_BURST_SCALE = 0.35
local EFFECT_RANGE = 260
local POPUP_SECONDS = 1.1

local SHAKE_MAX = 1.5
local SHAKE_DECAY = 5 -- higher settles faster
local KICK_MAX = 2.5 -- degrees
local KICK_DECAY = 16
local SHAKE_BIND = "FossilCameraShake"
local SHAKE_RESTORE_BIND = "FossilCameraShakeRestore"

type BurstSlot = { attachment: Attachment, chunks: ParticleEmitter, sparks: ParticleEmitter }
type PopupSlot = {
	attachment: Attachment,
	gui: BillboardGui,
	label: TextLabel,
	stroke: UIStroke,
	scale: UIScale,
	tweens: { Tween },
}

local VfxController = {}
local random = Random.new()
local bursts: { BurstSlot } = {}
local popups: { PopupSlot } = {}
local nextBurst, nextPopup = 0, 0

local function isLowGraphics(): boolean
	local settings = ClientState.get("settings")
	return settings ~= nil and settings.lowGraphics == true
end

local function inRange(position: Vector3): boolean
	local camera = Workspace.CurrentCamera
	return camera ~= nil and (camera.CFrame.Position - position).Magnitude <= EFFECT_RANGE
end

local function anchorPoint(name: string): Attachment
	local attachment = Instance.new("Attachment")
	attachment.Name = name
	attachment.Parent = Workspace.Terrain
	return attachment
end

local function newBurstSlot(): BurstSlot
	local attachment = anchorPoint("BurstVfx")

	local chunks = Instance.new("ParticleEmitter")
	chunks.Texture = "rbxasset://textures/particles/SquareParticle.png"
	chunks.Rate = 0
	chunks.Lifetime = NumberRange.new(0.45, 0.9)
	chunks.Speed = NumberRange.new(14, 26)
	chunks.SpreadAngle = Vector2.new(75, 75)
	chunks.Acceleration = Vector3.new(0, -70, 0)
	chunks.Rotation = NumberRange.new(0, 360)
	chunks.RotSpeed = NumberRange.new(-320, 320)
	chunks.LightInfluence = 0.4
	chunks.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.75, 0.3),
		NumberSequenceKeypoint.new(0.7, 0.55, 0.2),
		NumberSequenceKeypoint.new(1, 0),
	})
	chunks.Parent = attachment

	local sparks = Instance.new("ParticleEmitter")
	sparks.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	sparks.Rate = 0
	sparks.Lifetime = NumberRange.new(0.3, 0.65)
	sparks.Speed = NumberRange.new(8, 20)
	sparks.SpreadAngle = Vector2.new(180, 180)
	sparks.Drag = 4
	sparks.LightEmission = 0.9
	sparks.LightInfluence = 0
	sparks.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1.1, 0.4),
		NumberSequenceKeypoint.new(1, 0),
	})
	sparks.Parent = attachment

	return { attachment = attachment, chunks = chunks, sparks = sparks }
end

local function newPopupSlot(): PopupSlot
	local attachment = anchorPoint("PopupVfx")

	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(260, 60)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = 160
	gui.Enabled = false

	local label = Instance.new("TextLabel")
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.Size = UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.FontFace = Font.fromEnum(Enum.Font.FredokaOne)
	label.TextSize = 32
	label.Parent = gui

	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 3
	stroke.Color = Color3.fromRGB(35, 25, 45)
	stroke.LineJoinMode = Enum.LineJoinMode.Round
	stroke.Parent = label

	local scale = Instance.new("UIScale")
	scale.Parent = label
	gui.Parent = attachment

	-- Built once and replayed, so a popup allocates nothing.
	local fade = TweenInfo.new(
		POPUP_SECONDS * 0.4,
		Enum.EasingStyle.Quad,
		Enum.EasingDirection.In,
		0,
		false,
		POPUP_SECONDS * 0.6
	)
	local rise = TweenInfo.new(POPUP_SECONDS, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	local pop = TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
	local riseTween = TweenService:Create(gui, rise, { StudsOffsetWorldSpace = Vector3.new(0, 5, 0) })
	riseTween.Completed:Connect(function(state)
		if state == Enum.PlaybackState.Completed then
			gui.Enabled = false
		end
	end)
	return {
		attachment = attachment,
		gui = gui,
		label = label,
		stroke = stroke,
		scale = scale,
		tweens = {
			riseTween,
			TweenService:Create(label, fade, { TextTransparency = 1 }),
			TweenService:Create(stroke, fade, { Transparency = 1 }),
			TweenService:Create(scale, pop, { Scale = 1 }),
		},
	}
end

-- Built up front: an emitter created and emitted in the same frame shows nothing.
for _ = 1, BURST_POOL do
	table.insert(bursts, newBurstSlot())
end
for _ = 1, POPUP_POOL do
	table.insert(popups, newPopupSlot())
end

function VfxController.burst(position: Vector3, color: Color3, count: number?)
	if not inRange(position) then
		return
	end
	local amount = math.clamp(count or 16, 1, MAX_BURST)
	if isLowGraphics() then
		amount *= LOW_BURST_SCALE
	end
	nextBurst = nextBurst % BURST_POOL + 1
	local slot = bursts[nextBurst]
	slot.attachment.WorldPosition = position
	slot.chunks.Color = ColorSequence.new(color)
	slot.sparks.Color = ColorSequence.new(color:Lerp(Color3.new(1, 1, 1), 0.45))
	slot.chunks:Emit(math.max(1, math.round(amount * 0.65)))
	slot.sparks:Emit(math.max(1, math.round(amount * 0.35)))
end

function VfxController.popup(text: string, color: Color3, position: Vector3)
	if not inRange(position) then
		return
	end
	nextPopup = nextPopup % POPUP_POOL + 1
	local slot = popups[nextPopup]
	for _, tween in slot.tweens do
		tween:Cancel()
	end
	local jitter = Vector3.new(random:NextNumber(-1.5, 1.5), random:NextNumber(0, 1), random:NextNumber(-1.5, 1.5))
	slot.attachment.WorldPosition = position + jitter
	slot.gui.StudsOffsetWorldSpace = Vector3.zero
	slot.label.Text = text
	slot.label.TextColor3 = color
	slot.label.TextTransparency = 0
	slot.stroke.Transparency = 0
	slot.scale.Scale = 0.3
	slot.gui.Enabled = true
	for _, tween in slot.tweens do
		tween:Play()
	end
end

-- Shockwave ----------------------------------------------------------------
local waves: { Part } = {}
local nextWave = 0

local function newWave(): Part
	local part = Instance.new("Part")
	part.Name = "ShockwaveVfx"
	part.Shape = Enum.PartType.Cylinder
	part.Material = Enum.Material.Neon
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.Parent = Workspace
	return part
end

-- A flat glowing disc that spreads out and fades.
function VfxController.shockwave(position: Vector3, color: Color3, radius: number)
	if not inRange(position) or isLowGraphics() then
		return
	end
	nextWave = nextWave % WAVE_POOL + 1
	local part = waves[nextWave] or newWave()
	waves[nextWave] = part
	part.CFrame = CFrame.new(position) * CFrame.Angles(0, 0, math.pi / 2)
	part.Color = color
	part.Size = Vector3.new(0.15, 1, 1)
	part.Transparency = 0.35
	local info = TweenInfo.new(0.35 + radius * 0.015, Enum.EasingStyle.Quart, Enum.EasingDirection.Out)
	TweenService:Create(part, info, { Size = Vector3.new(0.05, radius * 2, radius * 2), Transparency = 1 }):Play()
end

-- Camera shake -------------------------------------------------------------
local shakeAmount = 0
local kickAmount = 0 -- degrees the view is nudged down, springing back
local shaking = false
local cleanFrame: CFrame? = nil
local shakenFrame: CFrame? = nil

-- The default camera derives its next frame from the current one, so the offset is
-- taken off again before it runs. Otherwise shaking would slowly turn the view.
local function restoreCamera()
	local camera = Workspace.CurrentCamera
	if camera and cleanFrame and camera.CFrame == shakenFrame then
		camera.CFrame = cleanFrame
	end
	cleanFrame, shakenFrame = nil, nil
end

local function stopShake()
	restoreCamera()
	shakeAmount = 0
	kickAmount = 0
	shaking = false
	RunService:UnbindFromRenderStep(SHAKE_BIND)
	RunService:UnbindFromRenderStep(SHAKE_RESTORE_BIND)
end

local function stepShake(deltaTime: number)
	shakeAmount *= math.exp(-SHAKE_DECAY * deltaTime)
	kickAmount *= math.exp(-KICK_DECAY * deltaTime)
	local camera = Workspace.CurrentCamera
	if not camera or (shakeAmount < 0.01 and kickAmount < 0.02) or isLowGraphics() then
		stopShake()
		return
	end
	local clock = os.clock() * 22
	local x = math.noise(clock, 0.5) * shakeAmount
	local y = math.noise(clock, 40.5) * shakeAmount
	local roll = math.noise(clock, 80.5) * shakeAmount
	cleanFrame = camera.CFrame
	camera.CFrame *= CFrame.new(x, y, 0) * CFrame.Angles(y * 0.025 - math.rad(kickAmount), x * 0.025, roll * 0.035)
	shakenFrame = camera.CFrame
end

local function bindShake()
	if not shaking then
		shaking = true
		RunService:BindToRenderStep(SHAKE_RESTORE_BIND, Enum.RenderPriority.Camera.Value - 1, restoreCamera)
		RunService:BindToRenderStep(SHAKE_BIND, Enum.RenderPriority.Camera.Value + 1, stepShake)
	end
end

function VfxController.shake(strength: number)
	if strength <= 0 or isLowGraphics() or GuiService.ReducedMotionEnabled then
		return
	end
	shakeAmount = math.min(shakeAmount + strength, SHAKE_MAX)
	bindShake()
end

-- One short, sharp nudge of the view, for a strike landing.
function VfxController.kick(degrees: number)
	if degrees <= 0 or isLowGraphics() or GuiService.ReducedMotionEnabled then
		return
	end
	kickAmount = math.min(kickAmount + degrees, KICK_MAX)
	bindShake()
end

return VfxController
