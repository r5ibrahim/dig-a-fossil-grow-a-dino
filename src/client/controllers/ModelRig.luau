--!strict
-- Poses an anchored model from remembered rest offsets, so it can be moved, squashed and bent every frame
-- without drifting. Used for the live eggs and for the local copies in hatch scenes.
local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

type Piece = { part: BasePart, offset: CFrame, size: Vector3, limb: string? }
export type Rig = {
	model: Model,
	root: BasePart,
	rootOffset: CFrame, -- root part relative to the pivot
	rest: CFrame, -- pivot when nothing is animated
	pieces: { Piece },
	parts: { BasePart },
	frames: { CFrame },
	hinges: { [string]: Vector3 },
	written: CFrame, -- what we last gave the root; anything else came from the server
	scale: Vector3,
	size: Vector3, -- extents at rest
	center: Vector3, -- middle of the model at rest, relative to the pivot
}
export type Pose = { [string]: CFrame } -- limb name -> rotation about its hinge

local ModelRig = {}
local SCALE_STEP = 0.002 -- smaller changes than this are not worth resizing parts for
local IDENTITY = CFrame.identity

local function extent(piece: Piece): Vector3
	local half = piece.size / 2
	return (piece.offset.RightVector * half.X):Abs()
		+ (piece.offset.UpVector * half.Y):Abs()
		+ (piece.offset.LookVector * half.Z):Abs()
end

-- Same rules as DinoAnimator: heads bend at the neck, jaws at the back, wings and arms at the shoulder.
local function hingeFor(limb: string, low: Vector3, high: Vector3): Vector3
	local center = (low + high) / 2
	if string.find(limb, "^Head") then
		return Vector3.new(center.X, low.Y + (high.Y - low.Y) * 0.3, high.Z)
	elseif string.find(limb, "^Jaw") then
		return Vector3.new(center.X, high.Y, high.Z)
	elseif string.find(limb, "^Tail") then
		return Vector3.new(center.X, center.Y, low.Z)
	elseif string.find(limb, "^Wing") then
		return Vector3.new(if center.X > 0 then low.X else high.X, center.Y, center.Z)
	end
	return Vector3.new(center.X, high.Y, center.Z)
end

function ModelRig.countParts(model: Model): number
	local count = 0
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			count += 1
		end
	end
	return count
end

-- Returns nil while the model has no parts, for example before it has streamed in.
function ModelRig.capture(model: Model): Rig?
	local pieces: { Piece } = {}
	local parts: { BasePart } = {}
	local pivot = model:GetPivot()
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			local limb = item:GetAttribute("Limb")
			table.insert(parts, item)
			table.insert(pieces, {
				part = item,
				offset = pivot:ToObjectSpace(item.CFrame),
				size = item.Size,
				limb = if type(limb) == "string" then limb else nil,
			})
		end
	end
	local root = model.PrimaryPart or parts[1]
	if not root then
		return nil
	end
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	local lows: { [string]: Vector3 }, highs: { [string]: Vector3 } = {}, {}
	for _, piece in pieces do
		local reach = extent(piece)
		local from, to = piece.offset.Position - reach, piece.offset.Position + reach
		low, high = low:Min(from), high:Max(to)
		local limb = piece.limb
		if limb then
			lows[limb] = (lows[limb] or from):Min(from)
			highs[limb] = (highs[limb] or to):Max(to)
		end
	end
	local hinges: { [string]: Vector3 } = {}
	for limb, from in lows do
		hinges[limb] = hingeFor(limb, from, highs[limb])
	end
	return {
		model = model,
		root = root,
		rootOffset = pivot:ToObjectSpace(root.CFrame),
		rest = pivot,
		pieces = pieces,
		parts = parts,
		frames = table.create(#parts, IDENTITY),
		hinges = hinges,
		written = root.CFrame,
		scale = Vector3.one,
		size = high - low,
		center = (low + high) / 2,
	}
end

-- Clones for scenes: no collisions, no tags for other controllers to react to, no welds or prompts.
function ModelRig.puppet(model: Model): Rig?
	for _, tag in CollectionService:GetTags(model) do
		CollectionService:RemoveTag(model, tag)
	end
	for _, item in model:GetDescendants() do
		for _, tag in CollectionService:GetTags(item) do
			CollectionService:RemoveTag(item, tag)
		end
		if item:IsA("BasePart") then
			item.Anchored = true
			item.CanCollide = false
			item.CanTouch = false
			item.CanQuery = false
		elseif item:IsA("WeldConstraint") or item:IsA("ProximityPrompt") or item:IsA("LayerCollector") then
			item:Destroy()
		end
	end
	return ModelRig.capture(model)
end

local function limbFrame(rig: Rig, limb: string, pose: Pose): CFrame
	local rotation = pose[limb]
	local hinge = rig.hinges[limb]
	local own = if rotation and hinge then CFrame.new(hinge) * rotation * CFrame.new(-hinge) else IDENTITY
	return if limb == "Jaw" then limbFrame(rig, "Head", pose) * own else own -- the jaw hangs from the head
end

-- scale is along the model's own axes, so (1.1, 0.8, 1.1) is a squash.
function ModelRig.pose(rig: Rig, pivot: CFrame, scale: Vector3, pose: Pose?)
	local change = (scale - rig.scale):Abs()
	local resize = math.max(change.X, change.Y, change.Z) > SCALE_STEP
	if resize then
		rig.scale = scale
	end
	local applied = rig.scale
	local limbs: { [string]: CFrame } = {}
	if pose then
		for limb in rig.hinges do
			limbs[limb] = limbFrame(rig, limb, pose)
		end
	end
	for index, piece in rig.pieces do
		local offset = piece.offset
		local bend = if piece.limb then limbs[piece.limb] else nil
		if bend then
			offset = bend * offset
		end
		if resize then
			local base = piece.offset
			piece.part.Size = piece.size
				* Vector3.new(
					(base.RightVector * applied).Magnitude,
					(base.UpVector * applied).Magnitude,
					(base.LookVector * applied).Magnitude
				)
		end
		rig.frames[index] = pivot * (offset.Rotation + offset.Position * applied)
	end
	if rig.model:IsDescendantOf(Workspace) then
		Workspace:BulkMoveTo(rig.parts, rig.frames, Enum.BulkMoveMode.FireCFrameChanged)
	else -- not shown yet, or already taken away
		for index, part in rig.parts do
			part.CFrame = rig.frames[index]
		end
	end
	rig.written = rig.root.CFrame
end

function ModelRig.restore(rig: Rig)
	ModelRig.pose(rig, rig.rest, Vector3.one)
	for _, piece in rig.pieces do
		piece.part.Size = piece.size
	end
end

-- True after the server has moved the model. The rest pivot follows it.
function ModelRig.followServer(rig: Rig): boolean
	if rig.root.CFrame:FuzzyEq(rig.written, 1e-3) then
		return false
	end
	rig.rest = rig.root.CFrame * rig.rootOffset:Inverse()
	return true
end

return ModelRig
