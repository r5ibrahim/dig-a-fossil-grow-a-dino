--!strict
--[[ Pieces shared by the menus:
  watch(id, keys, render, tick?)       render when a key changed, only while the menu is open, at most once per frame
  list(content) / heading / panel / grid                     layout pieces
  bar(props, color)                    progress bar; returns its frame and set(ratio, text)
  tag(parent, text, color, props?)     tilted sticker such as NEXT or MAX
  rays(parent, color, props?)          sunburst behind something special
  actionButton(props, onClick, confirmText?)       returns set(text, color, enabled, refusal?). confirmText makes it two-tap.
                                       With a refusal the button stays lively, but a click shakes it and says why.
  preview(props)                       shows a model from AssetLibrary
  itemCard(parent, order, color, onClick, confirmText?)      tall card: picture, name, stats, button
  syncRows(rows, items, create)        keep one row per item.uid without rebuilding the others
  shelf(parent, order, spec)           a grid of buy/equip cards; returns its render function ]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)
local WHITE = Color3.new(1, 1, 1)
local GAP = 14

export type SetButton = (text: string, color: Color3, enabled: boolean, refusal: string?) -> ()
export type SetBar = (ratio: number, text: string) -> ()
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
	tag: TextLabel,
	set: SetButton,
	paint: (color: Color3) -> (),
}
export type Shelf = {
	defs: { any },
	owned: string, -- PlayerData keys
	equipped: string,
	buy: string, -- remotes
	equip: string,
	removable: boolean,
	details: (def: any) -> string,
	color: (def: any) -> Color3,
	swatch: ((def: any) -> { Color3 })?, -- shown when there is no model
	build: ((library: any, def: any) -> Model?)?,
}

local Widgets = {}

-- What the server applies to income and sales.
function Widgets.cashMultiplier(): number
	return 1 + (ClientState.get("rebirths") or 0) * GameConfig.Rebirth.cashMultPer
end

function Widgets.rarityOfRank(rank: number): Color3
	return Skin.rarity[Skin.rarityOrder[math.clamp(rank, 1, #Skin.rarityOrder)]]
end

function Widgets.watch(id: string, keys: { string }, render: () -> (), tick: boolean?)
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

-- Layout ---------------------------------------------------------------------
function Widgets.list(content: GuiObject)
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, GAP)
	layout.Parent = content
end

function Widgets.line(parent: Instance, x: number, y: number, height: number, textSize: number): TextLabel
	return UIKit.label({
		Position = UDim2.fromOffset(x, y),
		Size = UDim2.new(1, -x - 12, 0, height),
		TextSize = textSize,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = parent,
		textStroke = 3,
	})
end

function Widgets.details(props: UIKit.Props): TextLabel
	local merged: UIKit.Props = {
		FontFace = Skin.fonts.body,
		TextSize = 18,
		TextWrapped = true,
		textStroke = 2,
	}
	for key, value in props do
		merged[key] = value
	end
	return UIKit.label(merged)
end

function Widgets.heading(parent: Instance, order: number, text: string, icon: string?): TextLabel
	local row = UIKit.frame({
		BackgroundTransparency = 1,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 40),
		Parent = parent,
		corner = 0,
	})
	if icon then
		UIKit.icon(icon, { Position = UDim2.fromOffset(0, -4), Size = UDim2.fromOffset(48, 48), Parent = row })
	end
	return UIKit.label({
		Position = UDim2.fromOffset(if icon then 54 else 4, 2),
		Size = UDim2.new(1, -60, 1, -4),
		Text = text,
		TextColor3 = colors.bone,
		TextSize = 32,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = row,
		textStroke = 3.5,
	})
end

-- A raised slab of one colour.
function Widgets.panel(props: UIKit.Props, color: Color3): Frame
	local merged = table.clone(props)
	merged.corner = props.corner or 18
	local panel = UIKit.frame(merged)
	UIKit.shade(panel, UIKit.lighter(color, 0.12), UIKit.darker(color, 0.22))
	return panel
end

-- lowHeight is used on phones, where a menu shows little more than one row.
function Widgets.grid(parent: Instance, order: number, minWidth: number, fullHeight: number, lowHeight: number?): Frame
	local frame = UIKit.frame({ BackgroundTransparency = 1, LayoutOrder = order, Parent = parent, corner = 0 })
	local layout = Instance.new("UIGridLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.CellPadding = UDim2.fromOffset(GAP, GAP)
	layout.Parent = frame
	local columns, height = 1, fullHeight
	local function refit()
		local count = 0
		for _, child in frame:GetChildren() do
			if child:IsA("GuiObject") then
				count += 1
			end
		end
		frame.Size = UDim2.new(1, 0, 0, math.max(0, math.ceil(count / columns) * (height + GAP) - GAP))
	end
	UIKit.onLayout(function()
		height = if UIKit.isSmall() then lowHeight or fullHeight else fullHeight
		columns = math.max(1, math.floor((UIKit.contentWidth() + GAP) / (minWidth + GAP)))
		layout.FillDirectionMaxCells = columns
		layout.CellSize = UDim2.new(1 / columns, -math.ceil(GAP * (columns - 1) / columns) - 1, 0, height)
		refit()
	end)
	frame.ChildAdded:Connect(refit)
	frame.ChildRemoved:Connect(refit)
	return frame
end

function Widgets.bar(props: UIKit.Props, color: Color3): (Frame, SetBar)
	local merged = table.clone(props)
	merged.BackgroundColor3 = colors.xpTrack
	merged.TextSize = nil -- for the label only
	merged.corner = props.corner or 14
	local track = UIKit.frame(merged)
	local fill = UIKit.frame({
		Name = "Fill",
		Size = UDim2.fromScale(0, 1),
		Parent = track,
		corner = merged.corner,
		stroke = 0,
	})
	UIKit.shade(fill, UIKit.lighter(color, 0.35), color)
	UIKit.gloss(fill, merged.corner, 0.5)
	local label = UIKit.label({
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.new(1, -16, 1, -4),
		TextSize = props.TextSize or 22,
		ZIndex = 3,
		Parent = track,
		textStroke = 3,
	})
	return track,
		function(ratio, text)
			local share = math.clamp(ratio, 0, 1)
			fill.Visible = share > 0
			-- Never narrower than its round ends.
			UIKit.tween(fill, 0.35, { Size = UDim2.fromScale(math.max(share, 0.05), 1) }, Enum.EasingStyle.Quad)
			label.Text = text
		end
end

function Widgets.tag(parent: Instance, text: string, color: Color3, props: UIKit.Props?): TextLabel
	local merged: UIKit.Props = {
		Name = "Tag",
		AnchorPoint = CENTER,
		BackgroundColor3 = color,
		BackgroundTransparency = 0,
		Position = UDim2.new(1, -34, 0, 12),
		Rotation = 9,
		Size = UDim2.fromOffset(84, 30),
		Text = text,
		TextSize = 20,
		ZIndex = 5,
		Parent = parent,
		corner = 9,
		stroke = 3.5,
	}
	if props then
		for key, value in props do
			merged[key] = value
		end
	end
	return UIKit.label(merged)
end

function Widgets.rays(parent: Instance, color: Color3, props: UIKit.Props?): ImageLabel
	local image = Instance.new("ImageLabel")
	image.Name = "Rays"
	image.AnchorPoint = CENTER
	image.BackgroundTransparency = 1
	image.Image = Skin.images.rays
	image.ImageColor3 = color
	image.ImageTransparency = 0.6
	image.Position = UDim2.fromScale(0.5, 0.5)
	image.Size = UDim2.fromScale(1.5, 1.5)
	image.SizeConstraint = Enum.SizeConstraint.RelativeXX
	if props then
		for key, value in props do
			(image :: any)[key] = value
		end
	end
	image.Parent = parent
	return image
end

-- A switch between two pages of one menu.
function Widgets.pages(
	parent: Instance,
	order: number,
	names: { string },
	onPick: (index: number) -> ()
): (number) -> ()
	local row = UIKit.frame({
		BackgroundTransparency = 1,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 58),
		Parent = parent,
		corner = 0,
	})
	local buttons: { TextButton } = {}
	local function pick(index: number)
		for other, button in buttons do
			button.BackgroundColor3 = if other == index then colors.info else colors.panelLight
		end
		onPick(index)
	end
	for index, name in names do
		table.insert(
			buttons,
			UIKit.button({
				Name = name,
				AnchorPoint = CENTER,
				Position = UDim2.fromScale((index - 0.5) / #names, 0.5),
				Size = UDim2.new(1 / #names, -12, 1, -6),
				Text = name,
				TextSize = 28,
				Parent = row,
			}, function()
				pick(index)
			end)
		)
	end
	return pick
end

-- Buttons --------------------------------------------------------------------
function Widgets.actionButton(props: UIKit.Props, onClick: () -> (), confirmText: string?): SetButton
	local idleText, idleColor, idleEnabled = " ", colors.success, true
	local idleRefusal: string? = nil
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
	merged.AnchorPoint = CENTER -- Position is the button's centre
	merged.Text = " "
	button = UIKit.button(merged, function()
		if idleRefusal then
			UIKit.toast(idleRefusal, "bad")
			UIKit.shake(button)
			return
		end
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
	return function(text, color, enabled, refusal)
		idleText, idleColor, idleEnabled, idleRefusal = text, color, enabled, refusal
		if not enabled or refusal then
			armedAt = nil
		end
		draw()
	end
end

-- The buy button of anything that costs cash.
function Widgets.setPrice(set: SetButton, cost: number, prefix: string?)
	local cash: number = ClientState.get("cash") or 0
	local text = `{prefix or ""}{Format.cash(cost)}`
	if cash >= cost then
		set(text, colors.success, true)
	else
		set(text, Color3.fromHex("#C96A55"), true, `You need {Format.cash(math.ceil(cost - cash))} more!`)
	end
end

-- Models ---------------------------------------------------------------------
function Widgets.preview(props: UIKit.Props): Preview
	local merged = table.clone(props)
	merged.BackgroundTransparency = 1
	merged.corner, merged.stroke = 0, 0
	local holder = UIKit.frame(merged)
	local view = Instance.new("ViewportFrame")
	view.BackgroundTransparency = 1
	view.Size = UDim2.fromScale(1, 1)
	view.Ambient = Color3.fromRGB(200, 195, 190)
	view.LightColor = WHITE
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

-- Cards ----------------------------------------------------------------------
-- The coloured, sunlit tile that cards are made of.
function Widgets.tile(props: UIKit.Props, color: Color3): (Frame, (Color3) -> ())
	local merged = table.clone(props)
	merged.corner = props.corner or 16
	local root = UIKit.frame(merged)
	local clip = UIKit.frame({
		Name = "Light",
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		Position = UDim2.fromOffset(4, 4),
		Size = UDim2.new(1, -8, 1, -8),
		Parent = root,
		corner = 0,
	})
	Widgets.rays(clip, WHITE, { ImageTransparency = 0.72, Position = UDim2.fromScale(0.5, 0.38) })
	local rim = Instance.new("UIStroke")
	rim.Name = "Rim"
	rim.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	rim.BorderStrokePosition = Enum.BorderStrokePosition.Inner
	rim.Color = WHITE
	rim.Thickness = 2
	rim.Transparency = 0.55
	rim.ZIndex = 2
	rim.Parent = root
	local function paint(new: Color3)
		UIKit.shade(root, UIKit.lighter(new, 0.3), UIKit.darker(new, 0.18))
	end
	paint(color)
	return root, paint
end

function Widgets.itemCard(parent: Instance, order: number, color: Color3, onClick: () -> (), confirmText: string?): Card
	local root, paint = Widgets.tile({ LayoutOrder = order, Parent = parent }, color)
	local preview = Widgets.preview({
		Position = UDim2.fromOffset(8, 6),
		Size = UDim2.new(1, -16, 1, -136),
		Parent = root,
	})
	local title = UIKit.label({
		Position = UDim2.new(0, 8, 1, -132),
		Size = UDim2.new(1, -16, 0, 28),
		TextSize = 25,
		Parent = root,
		textStroke = 3,
	})
	local details = Widgets.details({
		Position = UDim2.new(0, 8, 1, -104),
		Size = UDim2.new(1, -16, 0, 42),
		TextSize = 17,
		Parent = root,
	})
	local set = Widgets.actionButton({
		Position = UDim2.new(0.5, 0, 1, -34),
		Size = UDim2.new(1, -20, 0, 48),
		TextSize = 26,
		Parent = root,
	}, onClick, confirmText)
	local tag = Widgets.tag(root, "", colors.magic, { Visible = false })
	return {
		root = root,
		border = root:FindFirstChild("Border") :: UIStroke,
		preview = preview,
		title = title,
		details = details,
		tag = tag,
		set = set,
		paint = paint,
	}
end

function Widgets.syncRows(rows: { [string]: Frame }, items: { any }, create: (item: any) -> Frame)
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

function Widgets.gradientOf(list: { Color3 }): ColorSequence
	if #list == 1 then
		return ColorSequence.new(list[1])
	end
	local points = {}
	for index, color in list do
		table.insert(points, ColorSequenceKeypoint.new((index - 1) / (#list - 1), color))
	end
	return ColorSequence.new(points)
end

function Widgets.owns(def: any, ownedKey: string): boolean
	local owned = ClientState.get(ownedKey) or {}
	return owned[def.id] == true or def.cost == 0
end

function Widgets.shelf(parent: Instance, order: number, spec: Shelf): () -> ()
	local grid = Widgets.grid(parent, order, 205, 286, 238)
	local cards: { [string]: Card } = {}
	for index, def in spec.defs do
		local card = Widgets.itemCard(grid, index, spec.color(def), function()
			if not Widgets.owns(def, spec.owned) then
				UIKit.invoke(spec.buy, def.id)
			elseif ClientState.get(spec.equipped) ~= def.id then
				UIKit.invoke(spec.equip, def.id)
			elseif spec.removable then
				UIKit.invoke(spec.equip, "")
			end
		end)
		card.title.Text = def.name
		card.details.Text = spec.details(def)
		if spec.swatch then
			local ribbon = UIKit.icon("trail", {
				AnchorPoint = CENTER,
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(0.95, 0.95),
				ZIndex = 2,
				Parent = card.preview.holder,
			})
			local tint = Instance.new("UIGradient")
			tint.Color = Widgets.gradientOf(spec.swatch(def))
			tint.Rotation = 35
			tint.Enabled = def.id ~= "Rainbow"
			tint.Parent = ribbon
		end
		cards[def.id] = card
	end
	return function()
		local rebirths: number = ClientState.get("rebirths") or 0
		local nextShown = false
		for _, def in spec.defs do
			local card = cards[def.id]
			local equipped = ClientState.get(spec.equipped) == def.id
			local owned = Widgets.owns(def, spec.owned)
			local needed: number = def.rebirths or 0
			card.border.Color = if equipped then Color3.fromHex("#B6FF3C") else colors.outline
			card.border.Thickness = if equipped then 6 else 4
			card.tag.Visible = false
			if equipped then
				card.set(if spec.removable then "Take off" else "Equipped", colors.info, spec.removable)
				card.tag.Text, card.tag.BackgroundColor3, card.tag.Visible = "IN USE", colors.success, true
				card.tag.Size = UDim2.fromOffset(84, 30)
			elseif owned then
				card.set("Equip", colors.info, true)
			elseif rebirths < needed then
				local text = `{needed} Rebirth{if needed == 1 then "" else "s"}`
				card.set(text, colors.disabled, true, `Unlocks at {text}!`)
			else
				Widgets.setPrice(card.set, def.cost)
				if not nextShown then
					nextShown = true
					card.tag.Text, card.tag.BackgroundColor3, card.tag.Visible = "NEXT", colors.magic, true
				end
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

return Widgets
