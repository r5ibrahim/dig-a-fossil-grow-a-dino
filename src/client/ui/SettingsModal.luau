--!strict
-- Music, sound effects and low graphics switches.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Remotes = require(Shared:WaitForChild("Remotes"))
local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))
local ToolsModal = require(script.Parent:WaitForChild("ToolsModal"))
local UIKit = require(script.Parent:WaitForChild("UIKit"))

local colors = UIKit.Theme.colors
local CONFIRM_TIMEOUT = 2
local OPTIONS = {
	{ key = "music", name = "Music" },
	{ key = "sfx", name = "Sound Effects" },
	{ key = "lowGraphics", name = "Low Graphics" },
}

local SettingsModal = {}

local function saved(key: string): boolean
	local settings = ClientState.get("settings")
	return settings ~= nil and settings[key] == true
end

function SettingsModal.start()
	local _, content = UIKit.modal("Settings", "Settings")
	ToolsModal.list(content)
	local setters: { [string]: ToolsModal.SetButton } = {}
	local pending: { [string]: boolean } = {} -- shown until the server confirms

	local function render()
		for key, set in setters do
			local on = saved(key)
			if pending[key] ~= nil then
				on = pending[key]
			end
			set(if on then "ON" else "OFF", if on then colors.success else colors.danger, true)
		end
	end

	for order, option in OPTIONS do
		local key = option.key
		local bar, label = ToolsModal.bar(content, order, 0.65)
		label.Text = option.name
		setters[key] = ToolsModal.actionButton({
			Position = UDim2.new(1, -76, 0.5, 0),
			Size = UDim2.fromOffset(120, 46),
			Parent = bar,
		}, function()
			local wanted = not saved(key)
			pending[key] = wanted
			render()
			Remotes.event("SetSetting"):FireServer(key, wanted)
			local deadline = os.clock() + CONFIRM_TIMEOUT
			repeat
				task.wait(0.1)
			until saved(key) == wanted or os.clock() > deadline
			pending[key] = nil
			render()
		end)
	end
	ToolsModal.watch("Settings", { "settings" }, render)
end

return SettingsModal
