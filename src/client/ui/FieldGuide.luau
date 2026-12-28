--!strict
-- A single directory for all menus. The cards share live badges with their HUD and tab counterparts.
local Skin = require(script.Parent.Skin)
local UIKit = require(script.Parent.UIKit)

local FieldGuide = {}
local hints: { [string]: string } = {
	Shop = "Browse upgrades",
	Tools = "Dig faster",
	Incubator = "Feed & hatch",
	Index = "Dinos & pen",
	Mounts = "Rides & trails",
	Rebirth = "Permanent boosts",
	Daily = "Claim rewards",
	Codes = "Redeem gifts",
	Settings = "Audio & graphics",
}

function FieldGuide.start()
	local _, page = UIKit.modal("Guide", Skin.menus.Guide.title)
	local grid = Instance.new("UIGridLayout")
	grid.SortOrder = Enum.SortOrder.LayoutOrder
	grid.CellPadding = UDim2.fromOffset(14, 14)
	grid.Parent = page
	local layouts: { (number, number) -> () } = {}
	for order, id in Skin.menuOrder do
		local menu = Skin.menus[id]
		local cell =
			UIKit.frame({ Name = id, BackgroundTransparency = 1, LayoutOrder = order, Parent = page, corner = 0 })
		local button = UIKit.button({
			Name = "Open",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = menu.color,
			Parent = cell,
			corner = 16,
		}, function()
			UIKit.openModal(id)
		end)
		local face = button:FindFirstChild("Face") :: Frame
		local icon = UIKit.icon(
			menu.icon,
			{ AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, 4, 0.5, 0), Parent = face }
		)
		local title = UIKit.label({
			Text = menu.label,
			TextSize = 34,
			TextXAlignment = Enum.TextXAlignment.Left,
			textStroke = 3,
			Parent = face,
		})
		local detail = UIKit.label({
			Text = hints[id],
			TextSize = 21,
			TextColor3 = Skin.colors.bone,
			TextXAlignment = Enum.TextXAlignment.Left,
			Parent = face,
		})
		UIKit.alertBadge(id, cell, { Size = UDim2.fromOffset(26, 26), Position = UDim2.new(1, -5, 0, 5) })
		table.insert(layouts, function(width, height)
			local side = math.floor(math.min(width * 0.33, height * 0.86))
			icon.Size = UDim2.fromOffset(side, side)
			local x = side + 8
			local compact = height < 70 or width < 146
			title.Position = UDim2.new(0, x, if compact then 0 else 0.14, 0)
			title.Size = UDim2.new(1, -x - 8, if compact then 1 else 0.44, 0)
			detail.Visible = not compact
			detail.Position = UDim2.new(0, x, 0.58, 0)
			detail.Size = UDim2.new(1, -x - 8, 0.28, 0)
		end)
	end
	UIKit.onLayout(function()
		local width = UIKit.contentWidth()
		local cols = if width < 430 then 2 else 3
		local rows = math.ceil(#Skin.menuOrder / cols)
		local height = math.max(54, math.floor((UIKit.contentHeight() - 14 * (rows - 1)) / rows))
		grid.FillDirectionMaxCells = cols
		grid.CellSize = UDim2.new(1 / cols, -math.ceil(14 * (cols - 1) / cols), 0, height)
		for _, layout in layouts do
			layout((width - 14 * (cols - 1)) / cols, height)
		end
	end)
end
return FieldGuide
