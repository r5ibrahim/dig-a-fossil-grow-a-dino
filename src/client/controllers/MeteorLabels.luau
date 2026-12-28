--!strict
-- Keep the stage name and entry requirement readable as the camera turns.
local CollectionService = game:GetService("CollectionService")

local MeteorLabels = {}
local hidden: { [BillboardGui]: boolean } = {}

local function project(camera: Camera, board: BasePart): Rect?
	local center = board.CFrame
	if center.LookVector:Dot(camera.CFrame.Position - center.Position) <= 0 then
		return nil
	end
	local half = board.Size / 2
	local left, top, right, bottom = math.huge, math.huge, -math.huge, -math.huge
	for _, x in { -half.X, half.X } do
		for _, y in { -half.Y, half.Y } do
			local point = camera:WorldToViewportPoint(center:PointToWorldSpace(Vector3.new(x, y, 0)))
			if point.Z <= 0 then
				return nil
			end
			left, top = math.min(left, point.X), math.min(top, point.Y)
			right, bottom = math.max(right, point.X), math.max(bottom, point.Y)
		end
	end
	return Rect.new(left, top, right, bottom)
end

local function refresh(camera: Camera, zones: Instance)
	local nextHidden: { [BillboardGui]: boolean } = {}
	local boards: { Rect } = {}
	for _, zone in zones:GetChildren() do
		local board = zone:FindFirstChild("BannerText")
		if board and board:IsA("BasePart") and (camera.CFrame.Position - board.Position).Magnitude < 150 then
			local rect = project(camera, board)
			if rect then
				table.insert(boards, rect)
			end
		end
	end
	if #boards > 0 then
		local focal = camera.ViewportSize.Y / (2 * math.tan(math.rad(camera.FieldOfView) / 2))
		for _, node in CollectionService:GetTagged("DigNode") do
			if not node:IsA("Model") then
				continue
			end
			local primary = node.PrimaryPart
			if not primary or (primary.Position - camera.CFrame.Position).Magnitude > 90 then
				continue
			end
			local gui = node:FindFirstChild("HealthBar")
			if not gui or not gui:IsA("BillboardGui") then
				continue
			end
			local point = camera:WorldToViewportPoint(primary.Position + gui.StudsOffsetWorldSpace)
			if point.Z <= 0 then
				continue
			end
			local dx = gui.Size.X.Scale * focal / point.Z / 2
			local dy = gui.Size.Y.Scale * focal / point.Z / 2
			local content = gui:FindFirstChild("Content")
			local cap = content and content:FindFirstChildOfClass("UISizeConstraint")
			if cap then
				dx = math.min(dx, cap.MaxSize.X / 2)
				dy = math.min(dy, cap.MaxSize.Y / 2)
			end
			for _, rect in boards do
				if
					point.X + dx >= rect.Min.X
					and point.X - dx <= rect.Max.X
					and point.Y + dy >= rect.Min.Y
					and point.Y - dy <= rect.Max.Y
				then
					nextHidden[gui] = true
					if not hidden[gui] then
						gui.Enabled = false
					end
					break
				end
			end
		end
	end
	for gui in hidden do
		if not nextHidden[gui] and gui.Parent then
			gui.Enabled = true
		end
	end
	hidden = nextHidden
end

function MeteorLabels.start()
	local zones = workspace:WaitForChild("World"):WaitForChild("Zones")
	while true do
		local camera = workspace.CurrentCamera
		if camera then
			refresh(camera, zones)
		end
		task.wait(0.1)
	end
end
return MeteorLabels
