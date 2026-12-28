--!strict
-- Dino index (discoveries) and the player's pen.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Types = require(Shared:WaitForChild("Types"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)
local WHITE, BLACK = Color3.new(1, 1, 1), Color3.new(0, 0, 0)
local IndexModal = {}

type Entry = {
	paint: (Color3) -> (),
	preview: Widgets.Preview,
	title: TextLabel,
	details: TextLabel,
	badges: { [string]: Frame },
}

local function dinoModel(def: Types.DinoDef): (library: any) -> Model?
	return function(library)
		return library.dino(def.archetype, def.color, def.accent, def.id)
	end
end

local function buildEntry(grid: Frame, order: number, def: Types.DinoDef): Entry
	local root, paint = Widgets.tile({ LayoutOrder = order, Parent = grid }, Skin.rarity[def.rarity])
	local preview = Widgets.preview({
		Position = UDim2.fromOffset(8, 22),
		Size = UDim2.new(1, -16, 1, -112),
		Parent = root,
	})
	Widgets.tag(root, def.rarity, Skin.rarity[def.rarity], {
		Position = UDim2.new(0.5, 0, 0, 8),
		Rotation = -3,
		Size = UDim2.fromOffset(116, 29),
	})
	local title = UIKit.label({
		Position = UDim2.new(0, 8, 1, -90),
		Size = UDim2.new(1, -16, 0, 28),
		TextSize = 24,
		Parent = root,
		textStroke = 3,
	})
	local details = Widgets.details({
		Position = UDim2.new(0, 8, 1, -62),
		Size = UDim2.new(1, -16, 0, 24),
		TextSize = 18,
		Parent = root,
	})
	-- One dot per mutation, lit once found.
	local row = UIKit.frame({
		AnchorPoint = Vector2.new(0.5, 1),
		BackgroundColor3 = colors.panelInner,
		Position = UDim2.new(0.5, 0, 1, -8),
		Size = UDim2.new(1, -18, 0, 24),
		Parent = root,
		corner = 12,
		stroke = 0,
	})
	local badges: { [string]: Frame } = {}
	for index, mutation in GameConfig.Mutations do
		badges[mutation.id] = UIKit.frame({
			Name = mutation.id,
			AnchorPoint = CENTER,
			Position = UDim2.fromScale((index - 0.5) / #GameConfig.Mutations, 0.5),
			Size = UDim2.fromOffset(14, 14),
			Parent = row,
			corner = 7,
			stroke = 0,
		})
	end
	return { paint = paint, preview = preview, title = title, details = details, badges = badges }
end

local function startIndex(content: ScrollingFrame): ({ GuiObject }, () -> ())
	local track, setProgress = Widgets.bar({
		LayoutOrder = 2,
		Size = UDim2.new(1, 0, 0, 44),
		TextSize = 28,
		Parent = content,
		corner = 20,
	}, colors.warning)
	local grid = Widgets.grid(content, 3, 205, 256, 232)
	local entries: { [string]: Entry } = {}
	for order, def in GameConfig.Dinos do
		entries[def.id] = buildEntry(grid, order, def)
	end
	local mutationCount = #GameConfig.Mutations
	return { track, grid }, function()
		local index: { [string]: { [string]: boolean } } = ClientState.get("index") or {}
		local dinosFound, mutationsFound = 0, 0
		for _, def in GameConfig.Dinos do
			local entry = entries[def.id]
			local found = index[def.id] or {}
			local count = 0
			for _, mutation in GameConfig.Mutations do
				local has = found[mutation.id] == true
				count += if has then 1 else 0
				entry.badges[mutation.id].BackgroundColor3 = if has
					then Skin.mutation[mutation.id] or mutation.color
					else Color3.fromHex("#6B4430")
			end
			mutationsFound += count
			dinosFound += if count > 0 then 1 else 0
			entry.title.Text = if count > 0 then def.name else "???"
			local source = if def.id == GameConfig.BossDinoId then "Meteor boss" else `Tier {def.tier} egg`
			entry.details.Text = if count > 0 then `{Format.cash(def.cashPerSec)}/s` else source
			entry.paint(if count > 0 then Skin.rarity[def.rarity] else colors.slotEmpty)
			entry.preview.view.ImageColor3 = if count > 0 then WHITE else BLACK
			entry.preview.view.ImageTransparency = if count > 0 then 0 else 0.35
			entry.preview.show(def.id, dinoModel(def))
		end
		local dinoCount = #GameConfig.Dinos
		setProgress(
			dinosFound / dinoCount,
			`{dinosFound}/{dinoCount} dinos    {mutationsFound}/{dinoCount * mutationCount} mutations`
		)
	end
end

local function startPen(content: ScrollingFrame): ({ GuiObject }, () -> ())
	local bar = Widgets.panel({ LayoutOrder = 4, Size = UDim2.new(1, 0, 0, 74), Parent = content }, colors.panelLight)
	UIKit.icon("pen", {
		AnchorPoint = CENTER,
		Position = UDim2.new(0, 42, 0.5, 0),
		Rotation = -6,
		Size = UDim2.fromOffset(88, 88),
		Parent = bar,
	})
	local summary = Widgets.line(bar, 92, 18, 38, 30)
	local earning = UIKit.label({
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -18, 0.5, 0),
		Size = UDim2.new(0.45, 0, 0, 42),
		TextColor3 = colors.cash,
		TextSize = 34,
		TextXAlignment = Enum.TextXAlignment.Right,
		Parent = bar,
		textStroke = 3.5,
	})
	summary.Size = UDim2.new(0.5, -92, 0, 38)
	local grid = Widgets.grid(content, 5, 205, 286, 238)
	local rows: { [string]: Frame } = {}
	local multiplier = Widgets.cashMultiplier()

	-- The slot for sale stands at the end of the pen.
	local slot = Widgets.itemCard(grid, 1000, colors.slotEmpty, function()
		UIKit.invoke("BuyPenSlot")
	end)
	slot.title.Text = "New Pen Slot"
	slot.details.Text = "Room for one more\ndino to earn cash"
	UIKit.icon("plus", {
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(0.8, 0.8),
		Parent = slot.preview.holder,
	})

	local function createRow(item: any): Frame
		local record: Types.DinoRecord = item
		local def = GameConfig.DinoById[record.id]
		local card = Widgets.itemCard(grid, 0, if def then Skin.rarity[def.rarity] else colors.slotEmpty, function()
			UIKit.invoke("SellDino", record.uid)
		end, "Sure? Tap again")
		card.title.Text = if def then def.name else record.id
		local size = if record.size == "Normal" then "" else `{record.size} `
		card.details.Text = `{size}{record.mutation}\n{Format.cash(GameConfig.dinoIncome(record) * multiplier)}/s`
		if record.mutation ~= "Normal" then
			card.tag.Text = record.mutation
			card.tag.BackgroundColor3 = Skin.mutation[record.mutation] or colors.magic
			card.tag.Visible = true
			card.border.Color = Skin.mutation[record.mutation] or colors.outline
		end
		card.set(`Sell {Format.cash(GameConfig.dinoSellValue(record) * multiplier)}`, colors.dig, true)
		if def then
			card.preview.show(def.id, dinoModel(def))
		end
		return card.root
	end

	-- Free places, so the pen reads as something to fill.
	local places: { Frame } = {}
	local function place(index: number): Frame
		local existing = places[index]
		if existing then
			return existing
		end
		local root = UIKit.frame({
			Name = "Empty",
			BackgroundColor3 = colors.panelInner,
			BackgroundTransparency = 0.3,
			LayoutOrder = 500 + index,
			Parent = grid,
			strokeColor = colors.slotEmpty,
		})
		UIKit.icon("footprint", {
			AnchorPoint = CENTER,
			ImageTransparency = 0.6,
			Position = UDim2.fromScale(0.5, 0.42),
			Size = UDim2.fromScale(0.55, 0.55),
			Parent = root,
		})
		UIKit.label({
			AnchorPoint = Vector2.new(0.5, 1),
			Position = UDim2.new(0.5, 0, 1, -22),
			Size = UDim2.new(1, -16, 0, 30),
			Text = "Empty",
			TextColor3 = colors.textMuted,
			TextSize = 26,
			Parent = root,
		})
		places[index] = root
		return root
	end

	return { bar, grid }, function()
		local dinos: { Types.DinoRecord } = ClientState.get("dinos") or {}
		local slots: number = ClientState.get("penSlots") or GameConfig.Pen.startSlots
		if multiplier ~= Widgets.cashMultiplier() then -- a rebirth changes every price shown
			multiplier = Widgets.cashMultiplier()
			Widgets.syncRows(rows, {}, createRow)
		end
		local income = 0
		for _, record in dinos do
			income += GameConfig.dinoIncome(record) * multiplier
		end
		summary.Text = `{#dinos}/{slots} dinos`
		earning.Text = `{Format.cash(income)}/s`
		Widgets.syncRows(rows, dinos, createRow)
		local free = math.max(0, slots - #dinos)
		for index = 1, free do
			place(index)
		end
		for index = #places, free + 1, -1 do
			places[index]:Destroy()
			places[index] = nil
		end
		slot.root.Visible = slots < GameConfig.Pen.maxSlots
		Widgets.setPrice(slot.set, GameConfig.penSlotCost(slots))
	end
end

function IndexModal.start()
	local _, content = UIKit.modal("Index", "Dino Index")
	Widgets.list(content)
	local indexParts, renderIndex = startIndex(content)
	local penParts, renderPen = startPen(content)
	local pick = Widgets.pages(content, 1, { "Discoveries", "My Pen" }, function(page)
		for _, part in indexParts do
			part.Visible = page == 1
		end
		for _, part in penParts do
			part.Visible = page == 2
		end
		content.CanvasPosition = Vector2.zero
	end)
	pick(1)

	Widgets.watch("Index", { "index" }, renderIndex)
	Widgets.watch("Index", { "dinos", "penSlots", "cash", "rebirths" }, renderPen)
end

return IndexModal
