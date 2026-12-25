--!strict
--[[ Tools modal, plus the card helpers shared by the other shop-style modals:
  watch(id, keys, render, tick?)       render when a key changed, only while the modal is open, at most once per frame
  list(content) / heading / bar / grid / line / details      layout pieces
  actionButton(props, onClick, confirmText?)       returns set(text, color, enabled); confirmText makes it two-tap
  itemCard(parent, order, onClick, confirmText?)   preview + title + details + button
  syncRows(rows, items, create)        keep one row per item.uid without rebuilding the others
  shelf(parent, order, spec)           a grid of buy/equip cards; returns its render function ]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local colors = UIKit.Theme.colors
local GAP = 14

export type SetButton = (text: string, color: Color3, enabled: boolean) -> ()
export type Preview = {
	holder: Frame,
	view: ViewportFrame,
	show: (key: string, build: (library: any) -> Model?) -> (),
}
export type Card = {
	root: Frame,
	border: UIStroke,
	preview: Preview,
	title: TextLabel,
	details: TextLabel,
	set: SetButton,
}
export type Shelf = {
	defs: { any },
	owned: string, -- PlayerData keys
	equipped: string,
	buy: string, -- remotes
	equip: string,
	removable: boolean,
	details: (def: any) -> string,
	colors: (def: any) -> { Color3 },
	build: ((library: any, def: any) -> Model?)?,
}

local ToolsModal = {}

-- What the server applies to income and sales.
function ToolsModal.cashMultiplier(): number
	return 1 + (ClientState.get("rebirths") or 0) * GameConfig.Rebirth.cashMultPer
end

function ToolsModal.watch(id: string, keys: { string }, render: () -> (), tick: boolean?)
	local dirty, queued = true, false
	local function flush()
		if dirty and not queued and UIKit.isOpen(id) then
			queued = true
			task.defer(function()
				dirty, queued = false, false
				render()
			end)
		end
	end
	local function invalidate()
		dirty = true
		flush()
	end
	for _, key in keys do
		ClientState.observe(key, invalidate)
	end
	UIKit.onModalChanged(flush)
	if tick then
		task.spawn(function()
			while true do
				task.wait(1)
				invalidate()
			end
		end)
	end
end

function ToolsModal.list(content: GuiObject)
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, GAP)
	layout.Parent = content
end

function ToolsModal.line(parent: Instance, x: number, y: number, height: number, textSize: number): TextLabel
	return UIKit.label({
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.new(1, -x - 10, 0, height),
		TextSize = textSize,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = parent,
	})
end

function ToolsModal.details(parent: Instance, x: number, y: number, height: number): TextLabel
	return UIKit.label({
		Font = UIKit.Theme.fonts.body,
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.new(1, -x - 10, 0, height),
		TextColor3 = colors.textMuted,
		TextSize = 15,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = parent,
		textStroke = 1,
	})
end

function ToolsModal.heading(parent: Instance, order: number, text: string): TextLabel
	return UIKit.label({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 32),
		Text = text,
		TextSize = 26,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = parent,
	})
end

-- A strip with a left label; labelWidth is the share kept free of buttons.
function ToolsModal.bar(parent: Instance, order: number, labelWidth: number): (Frame, TextLabel)
	local bar = UIKit.frame({ LayoutOrder = order, Size = UDim2.new(1, 0, 0, 64), Parent = parent })
	local label = UIKit.label({
		Position = UDim2.fromOffset(16, 8),
		Size = UDim2.new(labelWidth, -24, 1, -16),
		TextSize = 22,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = bar,
	})
	return bar, label
end

function ToolsModal.grid(parent: Instance, order: number, minWidth: number, height: number): Frame
	local frame = UIKit.frame({ BackgroundTransparency = 1, LayoutOrder = order, Parent = parent, corner = 0 })
	local layout = Instance.new("UIGridLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.CellPadding = UDim2.fromOffset(GAP, GAP)
	layout.Parent = frame
	local columns = 1
	local function refit()
		local count = 0
		for _, child in frame:GetChildren() do
			if child:IsA("GuiObject") then
				count += 1
			end
		end
		frame.Size = UDim2.new(1, 0, 0, math.max(0, math.ceil(count / columns) * (height + GAP) - GAP))
	end
	UIKit.onLayout(function(_, viewport)
		local width = math.min(viewport.X * 0.9, 1040) - 92 -- modal margins, padding and scroll bar
		columns = math.max(1, math.floor((width + GAP) / (minWidth + GAP)))
		layout.FillDirectionMaxCells = columns
		layout.CellSize = UDim2.new(1 / columns, -math.ceil(GAP * (columns - 1) / columns) - 1, 0, height)
		refit()
	end)
	frame.ChildAdded:Connect(refit)
	frame.ChildRemoved:Connect(refit)
	return frame
end

-- Position is the button's centre.
function ToolsModal.actionButton(props: UIKit.Props, onClick: () -> (), confirmText: string?): SetButton
	local idleText, idleColor, idleEnabled = " ", colors.success, true
	local armedAt: number? = nil
	local button: TextButton
	local function draw()
		local armed = armedAt ~= nil and idleEnabled
		local color = if armed then colors.danger else idleColor
		button.Text = if armed and confirmText then confirmText else idleText
		if button.Interactable ~= idleEnabled or button:GetAttribute("Look") ~= color then
			UIKit.setEnabled(button, true)
			button.BackgroundColor3 = color
			button:SetAttribute("Look", color)
			UIKit.setEnabled(button, idleEnabled)
		end
	end
	local merged = table.clone(props)
	merged.AnchorPoint = Vector2.new(0.5, 0.5)
	merged.Text = " "
	button = UIKit.button(merged, function()
		if confirmText then
			local now = os.clock()
			local armed = armedAt
			if not armed then
				armedAt = now
				draw()
				task.delay(3, function()
					if armedAt == now then
						armedAt = nil
						draw()
					end
				end)
				return
			elseif now - armed < 0.35 then
				return -- an accidental double click is not a confirmation
			end
			armedAt = nil
			draw()
		end
		onClick()
	end)
	return function(text, color, enabled)
		idleText, idleColor, idleEnabled = text, color, enabled
		if not enabled then
			armedAt = nil
		end
		draw()
	end
end

-- Shows a model from AssetLibrary; the holder's colour stands in if there is none.
function ToolsModal.preview(props: UIKit.Props): Preview
	local merged = table.clone(props)
	merged.corner, merged.stroke = 14, 0
	merged.BackgroundColor3 = props.BackgroundColor3 or colors.slotEmpty
	local holder = UIKit.frame(merged)
	local view = Instance.new("ViewportFrame")
	view.BackgroundTransparency = 1
	view.Size = UDim2.fromScale(1, 1)
	view.Ambient = Color3.fromRGB(190, 190, 200)
	view.LightColor = Color3.new(1, 1, 1)
	view.LightDirection = Vector3.new(-1, -2, 1)
	view.Parent = holder
	local camera = Instance.new("Camera")
	camera.FieldOfView = 30
	camera.Parent = view
	view.CurrentCamera = camera

	local shown: string? = nil
	local model: Model? = nil
	local function show(key: string, build: (library: any) -> Model?)
		if shown == key then
			return
		end
		shown = key
		if model then
			model:Destroy()
			model = nil
		end
		local assets = Shared:FindFirstChild("assets")
		local module = assets and assets:FindFirstChild("AssetLibrary")
		if not module then
			return
		end
		local ok, built = pcall(function(): any
			return build((require :: any)(module))
		end)
		if ok and built then
			local box, size = built:GetBoundingBox()
			local distance = size.Magnitude * 0.48 / math.tan(math.rad(camera.FieldOfView / 2))
			local offset = Vector3.new(0.75, 0.35, -1).Unit * distance
			camera.CFrame = CFrame.lookAt(box.Position + offset, box.Position)
			built.Parent = view
			model = built
		elseif not ok then
			warn(`[UI] preview {key}: {built}`)
		end
	end
	return { holder = holder, view = view, show = show }
end

function ToolsModal.itemCard(parent: Instance, order: number, onClick: () -> (), confirmText: string?): Card
	local root = UIKit.frame({ LayoutOrder = order, Parent = parent })
	local preview =
		ToolsModal.preview({ Position = UDim2.fromOffset(10, 10), Size = UDim2.new(0, 88, 1, -20), Parent = root })
	local title = ToolsModal.line(root, 108, 8, 28, 22)
	local details = ToolsModal.details(root, 108, 37, 36)
	local set = ToolsModal.actionButton({
		Position = UDim2.new(0.5, 49, 1, -31),
		Size = UDim2.new(1, -122, 0, 42),
		TextSize = 20,
		Parent = root,
	}, onClick, confirmText)
	local border = root:FindFirstChild("Border") :: UIStroke
	return { root = root, border = border, preview = preview, title = title, details = details, set = set }
end

function ToolsModal.syncRows(rows: { [string]: Frame }, items: { any }, create: (item: any) -> Frame)
	local seen: { [string]: boolean } = {}
	for index, item in items do
		seen[item.uid] = true
		local row = rows[item.uid] or create(item)
		row.LayoutOrder = index
		rows[item.uid] = row
	end
	for uid, row in rows do
		if not seen[uid] then
			rows[uid] = nil
			row:Destroy()
		end
	end
end

function ToolsModal.shelf(parent: Instance, order: number, spec: Shelf): () -> ()
	local grid = ToolsModal.grid(parent, order, 300, 132)
	local cards: { [string]: Card } = {}
	local function owns(def: any): boolean
		local owned = ClientState.get(spec.owned) or {}
		return owned[def.id] == true or def.cost == 0
	end
	for index, def in spec.defs do
		local card = ToolsModal.itemCard(grid, index, function()
			if not owns(def) then
				UIKit.invoke(spec.buy, def.id)
			elseif ClientState.get(spec.equipped) ~= def.id then
				UIKit.invoke(spec.equip, def.id)
			elseif spec.removable then
				UIKit.invoke(spec.equip, "")
			end
		end)
		card.title.Text = def.name
		local price = if def.cost == 0 then "Free" else Format.cash(def.cost)
		card.details.Text = `{spec.details(def)}\nPrice: {price}`
		local swatch = spec.colors(def)
		card.preview.holder.BackgroundColor3 = swatch[1]
		if #swatch > 1 then
			card.preview.holder.BackgroundColor3 = Color3.new(1, 1, 1)
			local points = {}
			for i, color in swatch do
				table.insert(points, ColorSequenceKeypoint.new((i - 1) / (#swatch - 1), color))
			end
			local gradient = Instance.new("UIGradient")
			gradient.Color = ColorSequence.new(points)
			gradient.Rotation = 45
			gradient.Parent = card.preview.holder
		end
		cards[def.id] = card
	end
	return function()
		local cash: number = ClientState.get("cash") or 0
		local rebirths: number = ClientState.get("rebirths") or 0
		for _, def in spec.defs do
			local card = cards[def.id]
			local equipped = ClientState.get(spec.equipped) == def.id
			local needed: number = def.rebirths or 0
			card.border.Color = if equipped then colors.success else colors.outline
			if equipped then
				card.set(if spec.removable then "Equipped (remove)" else "Equipped", colors.panelLight, spec.removable)
			elseif owns(def) then
				card.set("Equip", colors.base, true)
			elseif rebirths < needed then
				card.set(`Needs {needed} Rebirth{if needed == 1 then "" else "s"}`, colors.success, false)
			elseif cash < def.cost then
				card.set(`Need {Format.cash(math.ceil(def.cost - cash))} more`, colors.success, false)
			else
				card.set(`Buy {Format.cash(def.cost)}`, colors.success, true)
			end
			local build = spec.build
			if build then
				card.preview.show(def.id, function(library)
					return build(library, def)
				end)
			end
		end
	end
end

function ToolsModal.start()
	local _, content = UIKit.modal("Tools", "Tools")
	ToolsModal.list(content)
	local render = ToolsModal.shelf(content, 1, {
		defs = GameConfig.Tools,
		owned = "ownedTools",
		equipped = "equippedTool",
		buy = "BuyTool",
		equip = "EquipTool",
		removable = false,
		details = function(def)
			return `Power {Format.number(def.power)}, +{Format.number(def.strengthGain)} strength, {def.cooldown}s swing`
		end,
		colors = function()
			return { colors.slotEmpty }
		end,
		build = function(library, def)
			return library.tool(def.id)
		end,
	})
	ToolsModal.watch("Tools", { "cash", "ownedTools", "equippedTool" }, render)
end

return ToolsModal
