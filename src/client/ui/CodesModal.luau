--!strict
-- Swap a code for a reward.
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)

local CodesModal = {}

function CodesModal.start()
	local _, content = UIKit.modal("Codes", "Codes")
	Widgets.list(content)
	-- A torn ticket with a gift stub. The perforations use plain frames so they also
	-- show up before the icon and texture sheets have been uploaded.
	local ticket = Widgets.tile({ Name = "Ticket", LayoutOrder = 2, Parent = content }, colors.dig)
	local gift = UIKit.icon("gift", {
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.15, 0.5),
		Rotation = -8,
		Size = UDim2.fromScale(0.28, 0.9),
		Parent = ticket,
	})
	for i = 1, 7 do
		UIKit.frame({
			AnchorPoint = CENTER,
			BackgroundColor3 = colors.panelInner,
			Position = UDim2.fromScale(0.3, i / 8),
			Size = UDim2.new(0, 4, 0.065, 0),
			Parent = ticket,
			stroke = 0,
			corner = 2,
		})
	end
	UIKit.label({
		Position = UDim2.fromScale(0.34, 0.14),
		Size = UDim2.fromScale(0.62, 0.38),
		FontFace = Skin.fonts.title,
		Text = "Dig up a bonus!",
		TextColor3 = colors.bone,
		TextSize = 58,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = ticket,
		textStroke = 4,
	})
	Widgets.details({
		Position = UDim2.fromScale(0.34, 0.52),
		Size = UDim2.fromScale(0.62, 0.36),
		Text = "Get cash or strength. Each code works once.",
		TextSize = 28,
		TextColor3 = colors.textDark,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = ticket,
		textStroke = 0,
	})

	local row = Widgets.panel({ Name = "Redeem", Parent = content }, colors.panel)
	local field = UIKit.frame({
		BackgroundColor3 = colors.bone,
		Position = UDim2.fromOffset(12, 12),
		Parent = row,
		corner = 14,
	})
	local border = field:FindFirstChild("Border") :: UIStroke
	local box = Instance.new("TextBox")
	box.Name = "CodeBox"
	box.BackgroundTransparency = 1
	box.ClearTextOnFocus = false
	box.FontFace = Skin.fonts.heading
	box.PlaceholderColor3 = colors.panel
	box.PlaceholderText = "Enter code"
	box.Position = UDim2.fromOffset(12, 0)
	box.Size = UDim2.new(1, -24, 1, 0)
	box.Text = ""
	box.TextColor3 = colors.textDark
	box.TextTruncate = Enum.TextTruncate.AtEnd
	box.TextXAlignment = Enum.TextXAlignment.Left
	box.Parent = field
	box.Focused:Connect(function()
		border.Color = colors.warning
	end)

	local redeeming = false
	local function redeem()
		if redeeming then
			return
		end
		local code = string.sub(string.upper(string.match(box.Text, "^%s*(.-)%s*$") or ""), 1, 32)
		if code == "" then
			UIKit.toast("Type a code first!", "bad")
			UIKit.shake(field)
			return
		end
		redeeming = true
		if UIKit.invoke("RedeemCode", code).ok then
			box.Text = ""
			UIKit.sound("Fanfare")
			UIKit.confetti()
			UIKit.flyCoins()
			gift.Rotation = -22
			UIKit.tween(gift, 0.7, { Rotation = -8 }, Enum.EasingStyle.Elastic)
		else
			UIKit.shake(field)
		end
		redeeming = false
	end
	box.FocusLost:Connect(function(enterPressed)
		border.Color = colors.outline
		if enterPressed then
			redeem()
		end
	end)
	local action = UIKit.frame({ BackgroundTransparency = 1, Parent = row, corner = 0 })
	local set = Widgets.actionButton({
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(1, 1),
		TextSize = 34,
		Parent = action,
		shine = true,
	}, redeem)
	set("Redeem", colors.success, true)
	UIKit.onLayout(function()
		local narrow = UIKit.contentWidth() < 400
		local small = UIKit.isSmall() or narrow
		local rowHeight = if narrow then 148 elseif small then 80 else 106
		-- Keep the text field high on phones, well clear of the on-screen keyboard.
		row.LayoutOrder = if small then 1 else 3
		row.Size = UDim2.new(1, 0, 0, rowHeight)
		box.TextSize = if small then 24 else 34
		field.Size = if narrow then UDim2.new(1, -24, 0, 56) else UDim2.new(0.65, -20, 1, -24)
		action.Position = if narrow then UDim2.fromOffset(12, 80) else UDim2.new(0.65, 6, 0, 12)
		action.Size = if narrow then UDim2.new(1, -24, 0, 56) else UDim2.new(0.35, -18, 1, -24)
		local room = UIKit.contentHeight() - rowHeight - 14
		ticket.Size = UDim2.new(1, 0, 0, math.clamp(room, 100, if narrow then 150 else 340))
	end)
end

return CodesModal
