--!strict
-- Pooled playback on the modular audio API.
-- 2D: AudioPlayer -> sfx fader -> output. 3D: AudioPlayer -> AudioEmitter ~> AudioListener -> sfx fader -> output.
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local ClientState = require(script.Parent.Parent:WaitForChild("ClientState"))

type SoundDef = { asset: string, volume: number, pitch: NumberRange, seconds: number? }

local function sound(asset: string, volume: number, lowPitch: number, highPitch: number, seconds: number?): SoundDef
	return { asset = asset, volume = volume, pitch = NumberRange.new(lowPitch, highPitch), seconds = seconds }
end

local JUMP = "rbxasset://sounds/action_jump.mp3"
local LAND = "rbxasset://sounds/action_jump_land.mp3"
local GET_UP = "rbxasset://sounds/action_get_up.mp3"
local EXPLOSION = "rbxasset://sounds/impact_explosion_03.mp3"
local SPLASH = "rbxasset://sounds/impact_water.mp3"
local OOF = "rbxasset://sounds/oof.ogg"
local OUCH = "rbxasset://sounds/ouch.ogg"
local TICK = "rbxasset://sounds/volume_slider.ogg"

-- SWAP CUSTOM SOUNDS HERE: replace the first argument with your own "rbxassetid://..." id.
-- sound(asset, volume, lowest pitch, highest pitch, seconds to play or nil for all of it)
local CUSTOM_SOUNDS: { [string]: SoundDef } = {
	Hover = sound(TICK, 0.12, 2.2, 2.3, 0.2),
	Click = sound(TICK, 0.35, 1.5, 1.6, 0.3),
	Open = sound(JUMP, 0.3, 1.3, 1.4),
	Close = sound(JUMP, 0.25, 0.95, 1.05),
	Error = sound(OUCH, 0.25, 0.7, 0.75),
	Success = sound(TICK, 0.5, 1.8, 1.9),
	Cash = sound(TICK, 0.45, 2, 2.3, 0.6),
	Fanfare = sound(TICK, 0.7, 1.2, 1.3),
	Swing = sound(JUMP, 0.3, 1.5, 1.8),
	Dig = sound(LAND, 0.7, 0.85, 1.25),
	Break = sound(EXPLOSION, 0.45, 1.5, 1.75, 1.4),
	Bonk = sound(OOF, 0.7, 0.85, 1.15),
	Trap = sound(GET_UP, 0.8, 0.6, 0.7),
	TarTrap = sound(SPLASH, 0.6, 0.6, 0.7, 1.4),
	Feed = sound(GET_UP, 0.45, 1.35, 1.55),
	Evolve = sound(TICK, 0.7, 0.9, 1),
	Hatch = sound(SPLASH, 0.5, 1.5, 1.6, 1.4),
	BossSpawn = sound(EXPLOSION, 0.9, 0.55, 0.6),
	BossEnd = sound(EXPLOSION, 0.6, 0.9, 1),
}
-- MUSIC SLOT: put a looping track id here. While it is empty no music player is created.
local MUSIC_ASSET = ""
local MUSIC_VOLUME = 0.35

local GROUP = "FossilSfx" -- keeps our listener and emitters apart from any default ones
local VOICES_PER_ASSET = 4
local MIN_REPEAT_SECONDS = 0.04
local HEARING_RANGE = 150

type Voice = { player: AudioPlayer, attachment: Attachment?, startedAt: number }

local AudioController = {}
local random = Random.new()
local pools: { [string]: { Voice } } = {}
local lastPlayed: { [string]: number } = {}
local warned: { [string]: boolean } = {}

local folder = Instance.new("Folder")
folder.Name = "FossilAudio"
folder.Parent = SoundService

local function wire(source: Instance, target: Instance)
	local connection = Instance.new("Wire")
	connection.SourceInstance = source
	connection.TargetInstance = target
	connection.Parent = target
end

local function newFader(name: string, output: AudioDeviceOutput): AudioFader
	local fader = Instance.new("AudioFader")
	fader.Name = name
	fader.Parent = folder
	wire(fader, output)
	return fader
end

local output = Instance.new("AudioDeviceOutput")
output.Parent = folder
local sfxFader = newFader("Sfx", output)

local listener = Instance.new("AudioListener")
listener.Name = "FossilListener"
listener.AudioInteractionGroup = GROUP
listener.Parent = Workspace.CurrentCamera
wire(listener, sfxFader)

local function settingOn(key: string): boolean
	local settings = ClientState.get("settings")
	return settings == nil or settings[key] ~= false
end

local function newVoice(asset: string, positional: boolean): Voice
	local player = Instance.new("AudioPlayer")
	player.Asset = asset
	player.Parent = folder
	if not positional then
		wire(player, sfxFader)
		return { player = player, attachment = nil, startedAt = 0 }
	end
	local attachment = Instance.new("Attachment")
	attachment.Name = "SfxPoint"
	local emitter = Instance.new("AudioEmitter")
	emitter.AudioInteractionGroup = GROUP
	emitter.DistanceAttenuationMode = Enum.DistanceAttenuationMode.InverseTapered
	emitter.DistanceAttenuationBounds = NumberRange.new(14, HEARING_RANGE)
	emitter.Parent = attachment
	attachment.Parent = Workspace.Terrain
	wire(player, emitter)
	return { player = player, attachment = attachment, startedAt = 0 }
end

-- An idle voice, a new one while the pool has room, or the one that started longest ago.
local function takeVoice(asset: string, positional: boolean): Voice
	local key = (if positional then "3D|" else "2D|") .. asset
	local pool = pools[key]
	if not pool then
		pool = {}
		pools[key] = pool
	end
	local oldest: Voice? = nil
	for _, voice in pool do
		if not voice.player.IsPlaying then
			return voice
		end
		if not oldest or voice.startedAt < oldest.startedAt then
			oldest = voice
		end
	end
	if oldest and #pool >= VOICES_PER_ASSET then
		oldest.player:Stop()
		return oldest
	end
	local voice = newVoice(asset, positional)
	table.insert(pool, voice)
	return voice
end

-- Plays a named sound, in the world if a position is given. Unknown names are silent.
function AudioController.play(name: string, position: Vector3?)
	local def = CUSTOM_SOUNDS[name]
	if not def then
		if not warned[name] then
			warned[name] = true
			warn(`[AudioController] No sound named "{name}"`)
		end
		return
	end
	if def.asset == "" or not settingOn("sfx") then
		return
	end
	local now = os.clock()
	if now - (lastPlayed[name] or 0) < MIN_REPEAT_SECONDS then
		return
	end
	local camera = Workspace.CurrentCamera
	if position and camera and (camera.CFrame.Position - position).Magnitude > HEARING_RANGE then
		return
	end
	lastPlayed[name] = now

	local voice = takeVoice(def.asset, position ~= nil)
	local pitch = random:NextNumber(def.pitch.Min, def.pitch.Max)
	if position and voice.attachment then
		voice.attachment.WorldPosition = position
	end
	voice.startedAt = now
	voice.player.Volume = def.volume
	voice.player.PlaybackSpeed = pitch
	-- The region is in track time, so scale it by pitch to get real seconds.
	voice.player.PlaybackRegion = NumberRange.new(0, if def.seconds then def.seconds * pitch else 60000)
	voice.player.TimePosition = 0
	voice.player:Play()
end

local function startMusic(): AudioPlayer?
	if MUSIC_ASSET == "" then
		return nil
	end
	local music = Instance.new("AudioPlayer")
	music.Name = "Music"
	music.Asset = MUSIC_ASSET
	music.Looping = true
	music.Volume = MUSIC_VOLUME
	music.Parent = folder
	wire(music, newFader("MusicFader", output))
	return music
end

function AudioController.start()
	Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(function()
		listener.Parent = Workspace.CurrentCamera
	end)
	local music = startMusic()
	ClientState.observe("settings", function()
		sfxFader.Volume = if settingOn("sfx") then 1 else 0
		if music then
			if not settingOn("music") then
				music:Stop()
			elseif not music.IsPlaying then
				music:Play()
			end
		end
	end)
end

return AudioController
