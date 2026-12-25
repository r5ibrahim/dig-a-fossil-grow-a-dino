--!strict
-- Starts every UI and controller module that exports start().
local TextChatService = game:GetService("TextChatService")

-- A smaller chat window keeps the sidebar buttons clear.
local chatWindow = TextChatService:FindFirstChildOfClass("ChatWindowConfiguration")
if chatWindow then
	chatWindow.HeightScale = 0.5
	chatWindow.WidthScale = 0.6
end

local ClientState = require(script.Parent:WaitForChild("ClientState"))
ClientState.start()

for _, folderName in { "ui", "controllers" } do
	local folder = script.Parent:WaitForChild(folderName)
	for _, child in folder:GetChildren() do
		if child:IsA("ModuleScript") then
			task.spawn(function()
				local ok, result = pcall(function()
					local module = (require :: any)(child)
					if type(module) == "table" and type(module.start) == "function" then
						module.start()
					end
				end)
				if not ok then
					warn(`[Client] {child.Name} failed: {result}`)
				end
			end)
		end
	end
end
