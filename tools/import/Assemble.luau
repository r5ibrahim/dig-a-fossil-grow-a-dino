--!strict
-- Studio only. Turns one uploaded pack (assets/rebuild/packs/<Group>.glb) back into separate models.
-- The importer turns packs by some angle about Y, so the turn is measured from the parts themselves and then checked on every part.
export type Row = { string | { number } | boolean }
export type Pack = { [string]: { { any } } }

local Assemble = {}

local MAX_ERROR = 0.05

local function vector(list: { number }): Vector3
	return Vector3.new(list[1], list[2], list[3])
end

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

function Assemble.run(imported: Instance, pack: Pack, sheet: string, target: Instance): { [string]: any }
	local byName: { [string]: MeshPart } = {}
	local extra: { string } = {}
	for _, item in imported:GetDescendants() do
		if item:IsA("MeshPart") then
			local parent = item.Parent
			local name = if string.find(item.Name, "--", 1, true) or not parent then item.Name else parent.Name
			if byName[name] then
				table.insert(extra, name)
			end
			byName[name] = item
		end
	end

	local found: { { model: string, part: string, mesh: MeshPart, size: Vector3, centre: Vector3, glow: any } } = {}
	local missing: { string } = {}
	for model, rows in pack do
		for _, row in rows do
			local mesh = byName[`{model}--{row[1]}`]
			if mesh then
				table.insert(
					found,
					{
						model = model,
						part = row[1],
						mesh = mesh,
						size = vector(row[2]),
						centre = vector(row[3]),
						glow = row[4],
					}
				)
			else
				table.insert(missing, `{model}--{row[1]}`)
			end
		end
	end
	assert(#missing == 0, "Missing meshes: " .. table.concat(missing, ", "))
	assert(#extra == 0, "Repeated meshes: " .. table.concat(extra, ", "))

	-- The two parts furthest apart give the angle most exactly
	local first, second, best = found[1], found[2], 0
	for i, a in found do
		for j = i + 1, #found do
			local distance = flat(a.centre - found[j].centre).Magnitude
			if distance > best then
				first, second, best = a, found[j], distance
			end
		end
	end
	local want = flat(second.centre - first.centre)
	local got = flat(second.mesh.Position - first.mesh.Position)
	local scale = got.Magnitude / want.Magnitude
	local turn = CFrame.Angles(0, math.atan2(got.X, got.Z) - math.atan2(want.X, want.Z), 0)
	local offset = first.mesh.Position - turn * (first.centre * scale)

	local worst, worstName, worstSize, worstSizeName = 0, "", 0, ""
	for _, item in found do
		local distance = (turn * (item.centre * scale) + offset - item.mesh.Position).Magnitude
		if distance > worst then
			worst, worstName = distance, `{item.model}--{item.part}`
		end
		local sizes = (item.mesh.Size - item.size * scale):Abs()
		local gap = math.max(sizes.X, sizes.Y, sizes.Z)
		if gap > worstSize then
			worstSize, worstSizeName = gap, `{item.model}--{item.part}`
		end
	end
	local report = {
		meshes = #found,
		scale = scale,
		yaw = math.deg(select(2, turn:ToOrientation())),
		partYaw = math.deg(select(2, first.mesh.CFrame:ToOrientation())),
		worstPosition = `{worst} {worstName}`,
		worstSize = `{worstSize} {worstSizeName}`,
		models = 0,
	}
	if worst > MAX_ERROR or worstSize > MAX_ERROR then
		report.stopped = "The parts do not line up with the pack, so nothing was built"
		return report
	end

	local models: { [string]: Model } = {}
	for _, item in found do
		local model = models[item.model]
		if not model then
			model = Instance.new("Model")
			model.Name = item.model
			models[item.model] = model
			report.models += 1
		end
		local part = item.mesh:Clone()
		part:ClearAllChildren()
		part.Name = item.part
		part.Size = item.size
		part.CFrame = CFrame.new(item.centre) * (turn.Rotation:Inverse() * item.mesh.CFrame.Rotation)
		part.Anchored = true
		part.CanCollide = false
		part.CanTouch = false
		part.CanQuery = false
		if item.glow then
			part.TextureID = ""
			part.Material = Enum.Material.Neon
			part.Color = Color3.fromHex(item.glow)
			part.CastShadow = false
		else
			part.TextureID = sheet
			part.Material = Enum.Material.SmoothPlastic
			part.Color = Color3.new(1, 1, 1)
		end
		part.Parent = model
	end
	for name, model in models do
		local root = (
			model:FindFirstChild("Body")
			or model:FindFirstChild("Mesh")
			or model:FindFirstChildWhichIsA("MeshPart")
		) :: BasePart
		model.PrimaryPart = root
		local pivot = Instance.new("Attachment")
		pivot.Name = "Pivot"
		pivot.Parent = root
		pivot.WorldCFrame = CFrame.identity
		local old = target:FindFirstChild(name)
		if old then
			old:Destroy()
		end
		model.Parent = target
	end
	return report
end

return Assemble
