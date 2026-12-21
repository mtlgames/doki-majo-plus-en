-- Load after warp.lua with --debugger --var "SCENE='adv_talk'" --frames 1120
-- and --shots 820,850,880,910,940,970,1000,1030,1060,1090.
-- Swap only the NCER index passed to the sub-screen sprite draw routine.
-- Leave the chosen character, input handlers and script flow untouched.
local index = 0
L.on_frame(function(n)
  index = math.max(0, math.min(9, math.floor((n - 800) / 30)))
end)
L.on_exec(0x020387D0, function()
  memory.writedword(memory.getregister("arm9.r13"), 25 + index)
end)
L.on_exec(0x02039A6C, function()
  if index >= 5 and memory.getregister("arm9.r4") == 2 then
    memory.writedword(memory.getregister("arm9.r13"), 3)
  end
end)
