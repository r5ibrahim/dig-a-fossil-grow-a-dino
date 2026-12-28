--!strict
-- Rebirth: what it gives, what it costs, what it resets and what stays.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)
local PURPLE = Skin.menus.Rebirth.color
local RebirthModal = {}

type Boosts = { title: TextLabel, cash: TextLabel, strength: TextLabel }

function RebirthModal.start()
	local _, content = UIKit.modal("Rebirth", "Rebirth")
	Widgets.list(content)

	local hero = UIKit.frame({ BackgroundTransparency = 1, LayoutOrder = 1, Parent = content, corner = 0 })
	local function side(x: number, color: Color3): Boosts
		local card = Widgets.tile({
			AnchorPoint = CENTER,
			Position = UDim2.fromScale(x, 0.5),
			Size = UDim2.fromScale(0.44, 1),
			Parent = hero,
			corner = 20,
		}, color)
		local title = UIKit.label({
			Position = UDim2.fromScale(0.04, 0.05),
			Size = UDim2.fromScale(0.92, 0.24),
			TextSize = 34,
			Parent = card,
			textStroke = 3.5,
		})
		local function boost(y: number, icon: string, tint: Color3): TextLabel
			local pill = UIKit.frame({
				BackgroundColor3 = colors.panelInner,
				Position = UDim2.fromScale(0.09, y),
				Size = UDim2.fromScale(0.85, 0.27),
				Parent = card,
				corner = 16,
				stroke = 3,
			})
			UIKit.icon(icon, {
				AnchorPoint = CENTER,
				Position = UDim2.new(0, 18, 0.5, 0),
				Size = UDim2.fromScale(1.45, 1.45),
				SizeConstraint = Enum.SizeConstraint.RelativeYY,
				Parent = pill,
			})
			return UIKit.label({
				Position = UDim2.fromOffset(52, 2),
				Size = UDim2.new(1, -60, 1, -4),
				TextColor3 = tint,
				TextSize = 32,
				Parent = pill,
				textStroke = 3,
			})
		end
		return {
			title = title,
			cash = boost(0.33, "cash", colors.cash),
			strength = boost(0.66, "strength", colors.strength),
		}
	end
	local now = side(0.22, colors.panelLight)
	local after = side(0.78, PURPLE)
	UIKit.icon("arrow", {
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(0.15, 0.6),
		ZIndex = 3,
		Parent = hero,
	})

	local _, setProgress = Widgets.bar({
		LayoutOrder = 2,
		Size = UDim2.new(1, 0, 0, 48),
		TextSize = 30,
		Parent = content,
		corner = 22,
	}, colors.cash)
	local action = UIKit.frame({
		BackgroundTransparency = 1,
		LayoutOrder = 3,
		Size = UDim2.new(1, 0, 0, 84),
		Parent = content,
		corner = 0,
	})
	local set = Widgets.actionButton({
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.new(0.7, 0, 1, -8),
		TextSize = 44,
		Parent = action,
		corner = 20,
		icon = "rebirth",
		iconSize = 84,
		shine = true,
		stroke = 5,
	}, function()
		if UIKit.invoke("Rebirth").ok then
			UIKit.sound("Fanfare")
			UIKit.confetti(60)
		end
	end, "Reset progress? Tap again")

	local lists = Widgets.grid(content, 4, 370, 116)
	local function note(order: number, title: string, text: string, icon: string, color: Color3)
		local card = Widgets.panel({ LayoutOrder = order, Parent = lists }, color)
		UIKit.icon(icon, {
			AnchorPoint = CENTER,
			Position = UDim2.new(0, 48, 0.5, 0),
			Size = UDim2.fromOffset(86, 86),
			Parent = card,
		})
		Widgets.line(card, 96, 10, 34, 28).Text = title
		Widgets.details({
			Position = UDim2.fromOffset(96, 46),
			Size = UDim2.new(1, -110, 1, -56),
			Text = text,
			TextSize = 20,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Top,
			Parent = card,
		})
	end
	note(1, "Starts again", "Cash, strength, tools, training, egg and stash", "warning", Color3.fromHex("#D9482F"))
	note(2, "You keep", "Dinos, pen slots, mounts, trails and index", "lock", Color3.fromHex("#3DAA2B"))
	UIKit.onLayout(function()
		-- The rebirth button stays in view on every screen.
		local buttonHeight = if UIKit.isSmall() then 62 else 84
		local room = UIKit.contentHeight() - 48 - buttonHeight - 28
		hero.Size = UDim2.new(1, 0, 0, math.clamp(room, 108, 216))
		action.Size = UDim2.new(1, 0, 0, buttonHeight)
	end)

	local function show(boosts: Boosts, title: string, rebirths: number)
		boosts.title.Text = title
		boosts.cash.Text = `x{Format.number(1 + rebirths * GameConfig.Rebirth.cashMultPer)} Cash`
		boosts.strength.Text = `x{Format.number(1 + rebirths * GameConfig.Rebirth.strengthMultPer)} Strength`
	end
	Widgets.watch("Rebirth", { "cash", "rebirths" }, function()
		local rebirths: number = ClientState.get("rebirths") or 0
		local cash: number = ClientState.get("cash") or 0
		local cost = GameConfig.rebirthCost(rebirths)
		show(now, `Rebirth {rebirths}`, rebirths)
		show(after, `Rebirth {rebirths + 1}`, rebirths + 1)
		setProgress(cash / cost, `{Format.cash(cash)} / {Format.cash(cost)}`)
		if cash >= cost then
			set("Rebirth!", PURPLE, true)
		else
			set("Rebirth", colors.disabled, true, `You need {Format.cash(math.ceil(cost - cash))} more!`)
		end
	end)
end

return RebirthModal
