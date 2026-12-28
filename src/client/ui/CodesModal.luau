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
	local hero = Widgets.tile({ LayoutOrder = 1, Parent = content }, Color3.fromHex("#F2A20C"))
	local gift = UIKit.icon("gift", {
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, 0.36),
		Size = UDim2.fromScale(0.72, 0.72),
		SizeConstraint = Enum.SizeConstraint.RelativeYY,
		Parent = hero,
	})
	UIKit.label({
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.fromScale(0.5, 0.86),
		Size = UDim2.fromScale(0.94, 0.2),
		Text = "Got a code? Type it in!",
		TextSize = 44,
		ZIndex = 2,
		Parent = hero,
		textStroke = 4,
	})
	Widgets.details({
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.fromScale(0.5, 0.97),
		Size = UDim2.fromScale(0.94, 0.11),
		Text = "Every code gives you free cash or strength.",
		TextSize = 22,
		ZIndex = 2,
		Parent = hero,
	})

	local row = Widgets.panel({ LayoutOrder = 2, Size = UDim2.new(1, 0, 0, 92), Parent = content }, colors.panelLight)
	local field = UIKit.frame({
		BackgroundColor3 = colors.bone,
		Position = UDim2.fromOffset(14, 14),
		Size = UDim2.new(0.65, -24, 1, -28),
		Parent = row,
		corner = 16,
	})
	local box = Instance.new("TextBox")
	box.Name = "CodeBox"
	box.BackgroundTransparency = 1
	box.ClearTextOnFocus = false
	box.FontFace = Skin.fonts.heading
	box.PlaceholderColor3 = Color3.fromHex("#B79C7C")
	box.PlaceholderText = "Type here..."
	box.Position = UDim2.fromOffset(14, 0)
	box.Size = UDim2.new(1, -28, 1, 0)
	box.Text = ""
	box.TextColor3 = colors.textDark
	box.TextSize = 34
	box.TextTruncate = Enum.TextTruncate.AtEnd
	box.Parent = field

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
			gift.Rotation = -14
			UIKit.tween(gift, 0.7, { Rotation = 0 }, Enum.EasingStyle.Elastic)
		else
			UIKit.shake(field)
		end
		redeeming = false
	end
	box.FocusLost:Connect(function(enterPressed)
		if enterPressed then
			redeem()
		end
	end)
	local set = Widgets.actionButton({
		Position = UDim2.fromScale(0.825, 0.5),
		Size = UDim2.new(0.35, -28, 1, -24),
		TextSize = 34,
		Parent = row,
	}, redeem)
	set("Redeem", colors.success, true)
	UIKit.onLayout(function()
		hero.Size = UDim2.new(1, 0, 0, if UIKit.isSmall() then 158 else 380)
	end)
end

return CodesModal
