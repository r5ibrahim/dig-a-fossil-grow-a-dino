--!strict
-- Boss event bar and the countdown to the next meteor. Bottom right on desktop, right edge on touch.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Format = require(Shared:WaitForChild("Format"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

type BossState = { active: boolean, hp: number, maxHp: number, endsAt: number, nextAt: number }

local WorldHud = {}
local colors = UIKit.Theme.colors

function WorldHud.start()
	local root = UIKit.frame({
		Name = "Boss",
		Size = UDim2.fromOffset(330, 92),
		Visible = false,
		Parent = UIKit.screen("WorldHud", 1),
		corner = 18,
		stroke = 5,
	})
	local scale = Instance.new("UIScale")
	scale.Parent = root
	UIKit.label({
		Name = "Icon",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(0, 10, 0.5, 0),
		Size = UDim2.fromOffset(56, 56),
		Text = "☄️",
		TextSize = 48,
		Parent = root,
		textStroke = 0,
	})
	local title = UIKit.label({
		Name = "Title",
		Position = UDim2.fromOffset(74, 10),
		Size = UDim2.new(1, -86, 0, 30),
		TextSize = 24,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = root,
	})
	local track = UIKit.frame({
		Name = "Health",
		BackgroundColor3 = colors.xpTrack,
		Position = UDim2.fromOffset(74, 48),
		Size = UDim2.new(1, -90, 0, 30),
		Parent = root,
		corner = 12,
		stroke = 3,
	})
	local fill = UIKit.frame({
		Name = "Fill",
		BackgroundColor3 = colors.danger,
		Size = UDim2.fromScale(1, 1),
		Parent = track,
		corner = 12,
		stroke = 0,
	})
	local health = UIKit.label({ Size = UDim2.fromScale(1, 1), ZIndex = 2, Parent = track })
	local countdown = UIKit.label({
		Name = "Countdown",
		Position = UDim2.fromOffset(74, 42),
		Size = UDim2.new(1, -86, 0, 40),
		TextColor3 = colors.warning,
		TextSize = 34,
		TextXAlignment = Enum.TextXAlignment.Left,
		Parent = root,
		textStroke = 3,
	})

	local state: BossState? = nil
	local wasActive = false
	local touchLayout, modalOpen, baseScale = false, false, 1

	local function render()
		local current = state
		-- Phones have no room for this next to a modal or the escape banner.
		local covered = modalOpen or Players.LocalPlayer:GetAttribute("Carrying") == true
		if not current or (touchLayout and covered) then
			root.Visible = false
			return
		end
		local now = workspace:GetServerTimeNow()
		root.Visible = current.active or current.nextAt > 0
		root.BackgroundColor3 = if current.active then colors.panelLight else colors.panel
		track.Visible = current.active
		countdown.Visible = not current.active
		if current.active then
			title.Text = `METEOR FOSSIL  {Format.time(current.endsAt - now)}`
		else
			title.Text = "Next meteor"
			countdown.Text = if current.nextAt > now then Format.time(current.nextAt - now) else "Incoming!"
		end
	end

	Remotes.event("BossState").OnClientEvent:Connect(function(new: BossState)
		state = new
		health.Text = `{Format.number(math.ceil(new.hp))} / {Format.number(new.maxHp)}`
		local ratio = math.clamp(new.hp / math.max(new.maxHp, 1), 0, 1)
		UIKit.tween(fill, 0.2, { Size = UDim2.fromScale(ratio, 1) }, Enum.EasingStyle.Quad)
		if new.active and not wasActive then
			scale.Scale = baseScale * 1.3
			UIKit.tween(scale, 0.5, { Scale = baseScale })
		end
		wasActive = new.active
		render()
	end)
	UIKit.onLayout(function(touch, viewport)
		touchLayout = touch
		baseScale = if touch then 0.55 else UIKit.hudScale(viewport)
		scale.Scale = baseScale
		root.AnchorPoint = if touch then Vector2.new(1, 0) else Vector2.new(1, 1)
		root.Position = if touch then UDim2.new(1, -8, 0, 56) else UDim2.new(1, -16, 1, -16)
		render()
	end)
	UIKit.onModalChanged(function(openId)
		modalOpen = openId ~= nil
		render()
	end)
	Players.LocalPlayer:GetAttributeChangedSignal("Carrying"):Connect(render)
	while true do
		task.wait(0.5)
		render()
	end
end

return WorldHud
