--!strict
-- Shop front: the next tool as a big offer, and a card for everything else that is on sale or free.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local GameConfig = require(Shared:WaitForChild("GameConfig"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local DailyModal = require(script.Parent:WaitForChild("DailyModal"))
local MountsModal = require(script.Parent:WaitForChild("MountsModal"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local ToolsModal = require(script.Parent:WaitForChild("ToolsModal"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))
local Widgets = require(script.Parent:WaitForChild("Widgets"))

local colors = Skin.colors
local CENTER = Vector2.new(0.5, 0.5)

local ShopModal = {}

-- The first one not owned, and how many are.
local function nextOf(defs: { any }, ownedKey: string): (any, number)
	local count = 0
	local upcoming: any = nil
	for _, def in defs do
		if Widgets.owns(def, ownedKey) then
			count += 1
		elseif not upcoming then
			upcoming = def
		end
	end
	return upcoming, count
end

local function buildOffer(content: ScrollingFrame): () -> ()
	local offer: any = nil
	local root, paint = Widgets.tile({ Name = "Offer", LayoutOrder = 1, Parent = content, corner = 20 }, colors.dig)
	local preview = Widgets.preview({
		AnchorPoint = CENTER,
		Position = UDim2.fromScale(0.21, 0.5),
		Size = UDim2.fromScale(0.4, 1.02),
		ZIndex = 2,
		Parent = root,
	})
	local tag = Widgets.tag(root, "NEXT UPGRADE", colors.danger, {
		Position = UDim2.fromOffset(96, 14),
		Rotation = -5,
		Size = UDim2.fromOffset(186, 38),
		TextSize = 27,
	})
	local name = UIKit.label({
		FontFace = Skin.fonts.title,
		Position = UDim2.fromScale(0.42, 0.08),
		Size = UDim2.fromScale(0.55, 0.23),
		TextSize = 52,
		Parent = root,
		textStroke = 5,
	})
	type Stat = { root: Frame, label: TextLabel }
	local function stat(x: number, icon: string, color: Color3): Stat
		local pill = UIKit.frame({
			BackgroundColor3 = colors.panelInner,
			Position = UDim2.fromScale(x, 0.37),
			Size = UDim2.fromScale(0.265, 0.2),
			Parent = root,
			corner = 14,
			stroke = 3,
		})
		UIKit.icon(icon, {
			AnchorPoint = CENTER,
			Position = UDim2.new(0, 16, 0.5, 0),
			Size = UDim2.fromScale(1.45, 1.45),
			SizeConstraint = Enum.SizeConstraint.RelativeYY,
			Parent = pill,
		})
		local label = UIKit.label({
			Position = UDim2.fromOffset(46, 2),
			Size = UDim2.new(1, -54, 1, -4),
			TextColor3 = color,
			TextSize = 28,
			Parent = pill,
			textStroke = 3,
		})
		return { root = pill, label = label }
	end
	local power = stat(0.42, "power", colors.warning)
	local strength = stat(0.705, "strength", colors.strength)
	local setBuy = Widgets.actionButton({
		Position = UDim2.fromScale(0.695, 0.8),
		Size = UDim2.fromScale(0.55, 0.28),
		TextSize = 42,
		Parent = root,
		corner = 18,
		shine = true,
		stroke = 5,
	}, function()
		if offer then
			if UIKit.invoke("BuyTool", offer.id).ok then
				UIKit.confetti(30)
			end
		else
			UIKit.openModal("Tools")
		end
	end)
	UIKit.onLayout(function()
		root.Size = UDim2.new(1, 0, 0, if UIKit.isSmall() then 168 else 238)
	end)

	return function()
		local current = GameConfig.tool(ClientState.get("equippedTool") or "") or GameConfig.Tools[1]
		offer = nextOf(GameConfig.Tools, "ownedTools")
		local shown = offer or current
		paint(ToolsModal.color(shown))
		name.Text = shown.name
		preview.show(shown.id, function(library)
			return library.tool(shown.id)
		end)
		if offer then
			tag.Text = "NEXT UPGRADE"
			power.label.Text = `{Format.number(current.power)} > {Format.number(offer.power)}`
			strength.label.Text = `{Format.number(current.strengthGain)} > {Format.number(offer.strengthGain)}`
			Widgets.setPrice(setBuy, offer.cost, "Buy ")
		else
			tag.Text = "BEST TOOL"
			power.label.Text = Format.number(shown.power)
			strength.label.Text = `+{Format.number(shown.strengthGain)}`
			setBuy("See all tools", colors.info, true)
		end
	end
end

function ShopModal.start()
	local _, content = UIKit.modal("Shop", "Fossil Shop")
	Widgets.list(content)
	local renderOffer = buildOffer(content)
	local grid = Widgets.grid(content, 2, 205, 286, 238)

	local function opener(id: string): () -> ()
		return function()
			UIKit.openModal(id)
		end
	end
	local mounts = Widgets.itemCard(grid, 1, colors.success, opener("Mounts"))
	local trails = Widgets.itemCard(grid, 2, colors.info, opener("Mounts"))
	local daily = Widgets.itemCard(grid, 3, Skin.menus.Daily.color, DailyModal.claim)
	local codes = Widgets.itemCard(grid, 4, Skin.menus.Codes.color, opener("Codes"))
	local function picture(card: Widgets.Card, icon: string): ImageLabel
		return UIKit.icon(icon, {
			AnchorPoint = CENTER,
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromScale(1, 1),
			ZIndex = 2,
			Parent = card.preview.holder,
		})
	end
	local ribbon = picture(trails, "trail")
	local tint = Instance.new("UIGradient")
	tint.Rotation = 35
	tint.Parent = ribbon
	picture(daily, "chest")
	picture(codes, "gift")
	daily.title.Text = "Daily Reward"
	daily.tag.Text, daily.tag.BackgroundColor3 = "FREE", colors.success
	codes.title.Text = "Codes"
	codes.details.Text = "Swap a code for\nfree rewards"
	codes.tag.Text, codes.tag.BackgroundColor3, codes.tag.Visible = "FREE", colors.success, true
	codes.set("Enter code", colors.info, true)

	local function summary(card: Widgets.Card, title: string, defs: { any }, ownedKey: string): any
		local upcoming, count = nextOf(defs, ownedKey)
		card.title.Text = title
		card.details.Text = `{count}/{#defs} owned\n{if upcoming then `Next: {upcoming.name}` else "You own them all!"}`
		card.set(if upcoming then "View" else "Collection", colors.info, true)
		return upcoming or defs[#defs]
	end
	Widgets.watch("Shop", {
		"cash",
		"ownedTools",
		"equippedTool",
		"ownedMounts",
		"ownedTrails",
		"dailyLastDay",
		"dailyStreak",
	}, function()
		renderOffer()
		local mount = summary(mounts, "Mounts", GameConfig.Mounts, "ownedMounts")
		mounts.paint(MountsModal.mountColor(mount))
		mounts.preview.show(mount.id, function(library)
			return library.dino(mount.archetype, mount.color, mount.accent, "Mount_" .. mount.id)
		end)
		local trail = summary(trails, "Trails", GameConfig.Trails, "ownedTrails")
		trails.paint(MountsModal.trailColor(trail))
		tint.Color = Widgets.gradientOf(trail.colors)

		local reward = DailyModal.today()
		daily.details.Text = if reward.claimed
			then `Day {reward.day} claimed\nNext in {Format.time(reward.resetIn)}`
			else `Day {reward.day} of {#GameConfig.Daily}\n{Format.cash(reward.cash)}`
		daily.set(if reward.claimed then "Claimed" else "Claim", colors.success, not reward.claimed)
		daily.tag.Visible = not reward.claimed
	end, true)
end

return ShopModal
