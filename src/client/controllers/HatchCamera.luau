--!strict
-- The orbiting shot for Legendary and rarer hatches. The player's own camera is remembered and handed back.
local Workspace = game:GetService("Workspace")

local HatchLayers = require(script.Parent:WaitForChild("HatchLayers"))
local HatchMoves = require(script.Parent:WaitForChild("HatchMoves"))

export type Shot = { camera: Camera, kind: Enum.CameraType, frame: CFrame, fov: number, angle: number }

local HatchCamera = {
	MIN_RANK = 5,
	SWEEP = { [5] = 1.4, [6] = 2.4, [7] = 3.4, [8] = 2 * math.pi }, -- radians travelled by the reveal
}
local smooth = HatchMoves.smooth

function HatchCamera.take(base: Vector3): Shot?
	local camera = Workspace.CurrentCamera
	if not camera or camera.CameraType == Enum.CameraType.Scriptable then
		return nil -- something else is using it
	end
	local offset = camera.CFrame.Position - base
	local shot: Shot = {
		camera = camera,
		kind = camera.CameraType,
		frame = camera.CFrame,
		fov = camera.FieldOfView,
		angle = math.atan2(offset.Z, offset.X),
	}
	camera.CameraType = Enum.CameraType.Scriptable
	return shot
end

function HatchCamera.release(shot: Shot)
	shot.camera.CameraType = shot.kind
	shot.camera.CFrame = shot.frame
	shot.camera.FieldOfView = shot.fov
end

function HatchCamera.pose(shot: Shot, show: HatchLayers.Show, now: number)
	local rank = show.rank
	local leaving = smooth((now - (show.endAt - 0.5)) / 0.5)
	local weight = smooth(now / 0.6) * (1 - leaving)
	local travel = smooth(now / show.arriveAt)
	local angle = shot.angle + HatchCamera.SWEEP[rank] * travel + math.max(now - show.arriveAt, 0) * 0.08
	local p = math.min(now / show.burstAt, 1)
	local after = math.max(now - show.burstAt, 0)
	local radius = 19 + rank * 0.6 - p * p * 5 + math.min(after * 5, 3.5)
	local height = 7.5 + (rank - HatchCamera.MIN_RANK) * 0.8 + math.sin(travel * math.pi) * (rank - 3) * 1.4
	local eye = show.base + Vector3.new(math.cos(angle) * radius, height, math.sin(angle) * radius)
	-- Aims a little low, so the dino stands above the banner.
	local rest = show.base + Vector3.new(0, if rank == 8 then 3.5 else 2, 0)
	local focus = show.middle:Lerp(rest, smooth(after / 0.5))
	shot.camera.CFrame = shot.frame:Lerp(CFrame.lookAt(eye, focus), weight)
	-- Pushes in as the pressure builds, kicks out at the burst.
	local kick = if after > 0 then 12 * math.exp(-after * 3) else 0
	shot.camera.FieldOfView = shot.fov + ((62 - p * 8 + kick) - shot.fov) * weight
end

return HatchCamera
