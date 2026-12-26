--!strict
-- Dino index (discoveries) and the player's pen.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local Types = require(Shared:WaitForChild("Types"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local ToolsModal = require(script.Parent:WaitForChild("ToolsModal"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local Theme = UIKit.Theme
local colors = Theme.colors
local IndexModal = {}

type Entry = { preview: ToolsModal.Preview, title: TextLabel, details: TextLabel, badges: { [string]: Frame } }

local function buildEntry(grid: Frame, order: number, def: Types.DinoDef): Entry
	local root = UIKit.frame({ LayoutOrder = order, Parent = grid, strokeColor = Theme.rarity[def.rarity] })
	local preview =
		ToolsModal.preview({ Position = UDim2.fromOffset(10, 10), Size = UDim2.new(0, 88, 1, -20), Parent = root })
	local title = ToolsModal.line(root, 108, 8, 26, 20)
	UIKit.label({
		BackgroundColor3 = Theme.rarity[def.rarity],
		BackgroundTransparency = 0,
		Position = UDim2.fromOffset(108, 37),
		Size = UDim2.fromOffset(104, 22),
		Text = def.rarity,
		TextColor3 = Theme.rarityText[def.rarity] or colors.text,
		TextSize = 15,
		Parent = root,
		corner = 8,
		textStroke = 0,
	})
	local badges: { [string]: Frame } = {}
	for index, mutation in GameConfig.Mutations do
		badges[mutation.id] = UIKit.frame({
			Name = mutation.id,
			Position = UDim2.fromOffset(110 + (index - 1) * 20, 67),
			Size = UDim2.fromOffset(15, 15),
			Parent = root,
			corner = 8,
			stroke = 2,
		})
	end
	return { preview = preview, title = title, details = ToolsModal.details(root, 108, 88, 34), badges = badges }
end

local function startIndex(content: ScrollingFrame): ({ GuiObject }, () -> ())
	local total = ToolsModal.heading(content, 2, "")
	local grid = ToolsModal.grid(content, 3, 300, 132)
	local entries: { [string]: Entry } = {}
	for order, def in GameConfig.Dinos do
		entries[def.id] = buildEntry(grid, order, def)
	end
	local mutationCount = #GameConfig.Mutations
	return { total, grid }, function()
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
					then Theme.mutation[mutation.id] or mutation.color
					else colors.xpTrack
			end
			mutationsFound += count
			dinosFound += if count > 0 then 1 else 0
			entry.title.Text = if count > 0 then def.name else "???"
			local source = if def.id == GameConfig.BossDinoId then "Meteor boss" else `Tier {def.tier}`
			local income = if count > 0 then `, {Format.cash(def.cashPerSec)}/s` else ""
			entry.details.Text = `{count}/{mutationCount} mutations\n{source}{income}`
			entry.preview.view.ImageColor3 = if count > 0 then Color3.new(1, 1, 1) else Color3.new(0, 0, 0)
			entry.preview.show(def.id, function(library)
				return library.dino(def.archetype, def.color, def.accent, def.id)
			end)
		end
		local dinoCount = #GameConfig.Dinos
		total.Text = `Dinos {dinosFound}/{dinoCount}   Mutations {mutationsFound}/{dinoCount * mutationCount}`
	end
end

local function startPen(content: ScrollingFrame): ({ GuiObject }, () -> ())
	local bar, summary = ToolsModal.bar(content, 4, 0.5)
	local setSlot = ToolsModal.actionButton({
		Position = UDim2.fromScale(0.76, 0.5),
		Size = UDim2.new(0.45, 0, 0, 46),
		TextSize = 20,
		Parent = bar,
	}, function()
		UIKit.invoke("BuyPenSlot")
	end)
	local grid = ToolsModal.grid(content, 5, 300, 132)
	local rows: { [string]: Frame } = {}
	local multiplier = ToolsModal.cashMultiplier()

	local function createRow(item: any): Frame
		local record: Types.DinoRecord = item
		local def = GameConfig.DinoById[record.id]
		local card = ToolsModal.itemCard(grid, 0, function()
			UIKit.invoke("SellDino", record.uid)
		end, "Sure? Tap again")
		card.title.Text = if def then def.name else record.id
		local size = if record.size == "Normal" then "" else `{record.size} `
		card.details.Text = `{size}{record.mutation}\n{Format.cash(GameConfig.dinoIncome(record) * multiplier)}/s`
		card.border.Color = Theme.mutation[record.mutation] or colors.outline
		card.set(`Sell {Format.cash(GameConfig.dinoSellValue(record) * multiplier)}`, colors.dig, true)
		if def then
			card.preview.show(def.id, function(library)
				return library.dino(def.archetype, def.color, def.accent, def.id)
			end)
		end
		return card.root
	end

	return { bar, grid }, function()
		local dinos: { Types.DinoRecord } = ClientState.get("dinos") or {}
		local slots: number = ClientState.get("penSlots") or GameConfig.Pen.startSlots
		local cash: number = ClientState.get("cash") or 0
		if multiplier ~= ToolsModal.cashMultiplier() then -- a rebirth changes every price shown
			multiplier = ToolsModal.cashMultiplier()
			ToolsModal.syncRows(rows, {}, createRow)
		end
		local income = 0
		for _, record in dinos do
			income += GameConfig.dinoIncome(record) * multiplier
		end
		summary.Text = `Pen {#dinos}/{slots}   {Format.cash(income)}/s`
		ToolsModal.syncRows(rows, dinos, createRow)
		local cost = GameConfig.penSlotCost(slots)
		if slots >= GameConfig.Pen.maxSlots then
			setSlot("Max slots", colors.success, false)
		elseif cash < cost then
			setSlot(`Slot: need {Format.cash(math.ceil(cost - cash))} more`, colors.success, false)
		else
			setSlot(`Buy Pen Slot {Format.cash(cost)}`, colors.success, true)
		end
	end
end

function IndexModal.start()
	local _, content = UIKit.modal("Index", "Dino Index")
	ToolsModal.list(content)
	local tabs = UIKit.frame({
		BackgroundTransparency = 1,
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, 52),
		Parent = content,
		corner = 0,
	})
	local indexParts, renderIndex = startIndex(content)
	local penParts, renderPen = startPen(content)
	local setIndexTab: ToolsModal.SetButton
	local setPenTab: ToolsModal.SetButton

	local function showTab(pen: boolean)
		for _, part in indexParts do
			part.Visible = not pen
		end
		for _, part in penParts do
			part.Visible = pen
		end
		setIndexTab("Discoveries", if pen then colors.panelLight else colors.base, true)
		setPenTab("My Pen", if pen then colors.base else colors.panelLight, true)
		content.CanvasPosition = Vector2.zero
	end
	local function tab(x: number, pen: boolean): ToolsModal.SetButton
		return ToolsModal.actionButton({
			Position = UDim2.fromScale(x, 0.5),
			Size = UDim2.new(0.5, -12, 0, 44),
			Parent = tabs,
		}, function()
			showTab(pen)
		end)
	end
	setIndexTab = tab(0.25, false)
	setPenTab = tab(0.75, true)
	showTab(false)

	ToolsModal.watch("Index", { "index" }, renderIndex)
	ToolsModal.watch("Index", { "dinos", "penSlots", "cash", "rebirths" }, renderPen)
end

return IndexModal
