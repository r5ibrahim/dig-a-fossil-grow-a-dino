--!strict
-- Procedural poses layered over the default animations. Writes joint.Transform in PreSimulation, which works
-- for both AnimationConstraint and Motor6D rigs. Every pose blends towards an absolute target, so nothing
-- accumulates if the Animator skips a frame.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))

local PoseController = {}

export type SwingKind = "tool" | "club"
type Joint = Motor6D | AnimationConstraint
type Rig = {
	player: Player,
	character: Model?,
	root: BasePart?,
	humanoid: Humanoid?,
	animator: Animator?,
	joints: { [string]: Joint }, -- keyed by the name of the limb the joint moves
	scanAt: number,
	riding: boolean,
	rideWeight: number,
	carryWeight: number,
	swingWeight: number,
	swingKind: SwingKind,
	swingStart: number,
	swingLength: number,
	stunnedUntil: number,
}

local MAX_DISTANCE = 140
local RESCAN_SECONDS = 2 -- avatar loading can replace joints after spawn
local MOUNT_POLL_SECONDS = 0.25
local OTHERS_SWING_SECONDS = 0.4

local angles, rad = CFrame.Angles, math.rad
local rigs: { [number]: Rig } = {}
local swingListeners: { (userId: number, kind: SwingKind, length: number) -> () } = {}
local pending: { [string]: CFrame } = {} -- scratch: transforms to write for the rig being posed

local RIDE_POSE = {
	RightUpperLeg = angles(rad(75), 0, rad(28)),
	LeftUpperLeg = angles(rad(75), 0, rad(-28)),
	RightLowerLeg = angles(rad(-70), 0, 0),
	LeftLowerLeg = angles(rad(-70), 0, 0),
	RightUpperArm = angles(rad(48), 0, rad(-6)),
	LeftUpperArm = angles(rad(48), 0, rad(6)),
	RightLowerArm = angles(rad(25), 0, 0),
	LeftLowerArm = angles(rad(25), 0, 0),
} :: { [string]: CFrame }

local CARRY_POSE = {
	RightUpperArm = angles(rad(172), 0, rad(6)),
	LeftUpperArm = angles(rad(172), 0, rad(-6)),
	RightLowerArm = angles(rad(8), 0, 0),
	LeftLowerArm = angles(rad(8), 0, 0),
} :: { [string]: CFrame }

local function newRig(player: Player): Rig
	return {
		player = player,
		character = nil,
		root = nil,
		humanoid = nil,
		animator = nil,
		joints = {},
		scanAt = 0,
		riding = false,
		rideWeight = 0,
		carryWeight = 0,
		swingWeight = 0,
		swingKind = "tool",
		swingStart = -10,
		swingLength = 0.4,
		stunnedUntil = 0,
	}
end

local function scan(rig: Rig, character: Model)
	rig.character = character
	local root = character:FindFirstChild("HumanoidRootPart")
	rig.root = if root and root:IsA("BasePart") then root else nil
	rig.humanoid = character:FindFirstChildOfClass("Humanoid")
	rig.animator = if rig.humanoid then rig.humanoid:FindFirstChildOfClass("Animator") else nil
	table.clear(rig.joints)
	for _, item in character:GetDescendants() do
		if item:IsA("AnimationConstraint") then
			local attachment = item.Attachment1
			local limb = attachment and attachment.Parent
			if limb and limb.Parent == character then
				rig.joints[limb.Name] = item
			end
		elseif item:IsA("Motor6D") then
			local limb = item.Part1
			if limb and limb.Parent == character and not rig.joints[limb.Name] then
				rig.joints[limb.Name] = item
			end
		end
	end
end

local function blend(rig: Rig, limb: string, goal: CFrame, weight: number)
	local joint = rig.joints[limb]
	if joint then
		pending[limb] = (pending[limb] or joint.Transform):Lerp(goal, weight)
	end
end

local function blendPose(rig: Rig, pose: { [string]: CFrame }, weight: number)
	for limb, goal in pose do
		blend(rig, limb, goal, weight)
	end
end

-- Piecewise ease through rest -> wind-up -> strike -> rest over progress 0..1.
local function strikeCurve(progress: number, rest: number, windup: number, strike: number): number
	local from, to, alpha
	if progress < 0.3 then
		from, to, alpha = rest, windup, progress / 0.3
	elseif progress < 0.55 then
		from, to, alpha = windup, strike, (progress - 0.3) / 0.25
	else
		from, to, alpha = strike, rest, (progress - 0.55) / 0.45
	end
	alpha = alpha * alpha * (3 - 2 * alpha)
	return rad(from + (to - from) * alpha)
end

local function poseSwing(rig: Rig, progress: number, weight: number)
	if rig.swingKind == "club" then
		local yaw = strikeCurve(progress, 0, -75, 60)
		blend(rig, "RightUpperArm", angles(0, yaw, 0) * angles(rad(95), 0, 0), weight)
		blend(rig, "RightLowerArm", angles(rad(12), 0, 0), weight)
		blend(rig, "UpperTorso", angles(0, yaw * 0.45, 0), weight)
	else
		blend(rig, "RightUpperArm", angles(strikeCurve(progress, 70, 160, 35), 0, rad(-8)), weight)
		blend(rig, "RightLowerArm", angles(strikeCurve(progress, 25, 50, 5), 0, 0), weight)
		blend(rig, "UpperTorso", angles(strikeCurve(progress, 0, 8, -18), strikeCurve(progress, 0, -12, 14), 0), weight)
	end
end

local function poseStun(rig: Rig, now: number, remaining: number)
	local strength = math.min(remaining / 0.4, 1)
	blend(rig, "UpperTorso", angles(rad(-10), 0, math.sin(now * 13) * rad(16)), 0.8 * strength)
	blend(rig, "Head", angles(math.sin(now * 9) * rad(14), 0, math.cos(now * 11) * rad(22)), 0.9 * strength)
	blend(rig, "RightUpperArm", angles(rad(20), 0, rad(35) + math.sin(now * 12) * rad(15)), 0.6 * strength)
	blend(rig, "LeftUpperArm", angles(rad(20), 0, rad(-35) + math.sin(now * 12) * rad(15)), 0.6 * strength)
end

local function approach(current: number, goal: number, dt: number, speed: number): number
	local value = current + (goal - current) * math.min(dt * speed, 1)
	return if math.abs(goal - value) < 0.01 then goal else value
end

local function updateRig(rig: Rig, now: number, dt: number, cameraPosition: Vector3)
	local character = rig.player.Character
	if not character then
		return
	end
	if rig.character ~= character or now >= rig.scanAt then
		rig.scanAt = now + RESCAN_SECONDS
		scan(rig, character)
	end
	local root, humanoid, animator = rig.root, rig.humanoid, rig.animator
	if not root or not humanoid or humanoid.Health <= 0 then
		return
	end

	local progress = (now - rig.swingStart) / rig.swingLength
	local stunLeft = rig.stunnedUntil - now
	local carrying = rig.player:GetAttribute("Carrying") == true
	rig.rideWeight = approach(rig.rideWeight, if rig.riding then 1 else 0, dt, 10)
	rig.carryWeight = approach(rig.carryWeight, if carrying then 1 else 0, dt, 12)
	rig.swingWeight = approach(rig.swingWeight, if progress < 1 then 1 else 0, dt, 22)
	if rig.rideWeight == 0 and rig.carryWeight == 0 and rig.swingWeight == 0 and stunLeft <= 0 then
		return
	end
	if animator and animator.EvaluationThrottled then
		return -- the engine is holding last frame's pose
	end
	if (root.Position - cameraPosition).Magnitude > MAX_DISTANCE then
		return
	end

	table.clear(pending)
	if rig.rideWeight > 0 then
		blendPose(rig, RIDE_POSE, rig.rideWeight)
	end
	if rig.carryWeight > 0 then
		blendPose(rig, CARRY_POSE, rig.carryWeight)
	end
	if rig.swingWeight > 0 then
		poseSwing(rig, math.clamp(progress, 0, 1), rig.swingWeight)
	end
	if stunLeft > 0 then
		poseStun(rig, now, stunLeft)
	end
	for limb, transform in pending do
		local joint = rig.joints[limb] :: any -- both joint classes have Transform
		joint.Transform = transform
	end
end

local function startSwing(userId: number, kind: SwingKind, length: number)
	for _, listener in swingListeners do
		task.spawn(listener, userId, kind, math.clamp(length, 0.2, 0.55))
	end
	local rig = rigs[userId]
	if rig then
		rig.swingKind = kind
		rig.swingStart = os.clock()
		rig.swingLength = math.clamp(length, 0.2, 0.55)
	end
end

-- Calls back for every swing this client shows: the local player's at once, others' when the server says.
function PoseController.onSwing(callback: (userId: number, kind: SwingKind, length: number) -> ())
	table.insert(swingListeners, callback)
end

-- Plays the local player's swing at once, without waiting for the server.
function PoseController.swing(kind: SwingKind, length: number)
	startSwing(Players.LocalPlayer.UserId, kind, length)
end

local function pollMounts()
	local mounted: { [number]: boolean } = {}
	for _, mount in CollectionService:GetTagged("MountModel") do
		local owner = mount:GetAttribute("OwnerUserId")
		if type(owner) == "number" and mount:IsDescendantOf(Workspace) then
			mounted[owner] = true
		end
	end
	for userId, rig in rigs do
		rig.riding = mounted[userId] == true
	end
end

function PoseController.start()
	local localUserId = Players.LocalPlayer.UserId
	local function track(player: Player)
		rigs[player.UserId] = rigs[player.UserId] or newRig(player)
	end
	Players.PlayerAdded:Connect(track)
	Players.PlayerRemoving:Connect(function(player)
		rigs[player.UserId] = nil
	end)
	for _, player in Players:GetPlayers() do
		track(player)
	end

	Remotes.event("NodeHit").OnClientEvent:Connect(function(_nodeId, _position, _damage, userId: number)
		if userId ~= localUserId then
			startSwing(userId, "tool", OTHERS_SWING_SECONDS)
		end
	end)
	Remotes.event("ClubSwung").OnClientEvent:Connect(function(userId: number)
		if userId ~= localUserId then
			startSwing(userId, "club", 0.5)
		end
	end)
	Remotes.event("Bonked").OnClientEvent:Connect(function(victimUserId: number)
		local rig = rigs[victimUserId]
		if rig then
			rig.stunnedUntil = os.clock() + GameConfig.Club.stunSeconds
		end
	end)

	RunService.PreSimulation:Connect(function(dt)
		local camera = Workspace.CurrentCamera
		if camera then
			local now, position = os.clock(), camera.CFrame.Position
			for _, rig in rigs do
				updateRig(rig, now, dt, position)
			end
		end
	end)

	while true do
		pollMounts()
		task.wait(MOUNT_POLL_SECONDS)
	end
end

return PoseController
