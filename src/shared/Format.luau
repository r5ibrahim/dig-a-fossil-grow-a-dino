--!strict
local Format = {}

local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc" }

function Format.number(value: number): string
	if value ~= value then
		return "0"
	end
	if math.abs(value) < 1000 then
		return if value % 1 == 0 then tostring(value) else string.format("%.1f", value)
	end
	local index = math.min(math.floor(math.log10(math.abs(value)) / 3), #SUFFIXES - 1)
	return string.format("%.2f", value / 1000 ^ index):gsub("%.?0+$", "") .. SUFFIXES[index + 1]
end

function Format.cash(value: number): string
	return "$" .. Format.number(math.floor(value))
end

function Format.time(seconds: number): string
	local total = math.max(0, math.floor(seconds))
	local hours = total // 3600
	local minutes = (total % 3600) // 60
	if hours > 0 then
		return string.format("%d:%02d:%02d", hours, minutes, total % 60)
	end
	return string.format("%d:%02d", minutes, total % 60)
end

return Format
