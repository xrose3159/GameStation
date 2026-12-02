-- Observe original engine hooks. Never solve, change rules, or mark a level won.
local gb_path = true
local gb_won, gb_moves, gb_undos, gb_restarts, gb_revision = false, 0, 0, 0, 0
local gb_directions={[0]='right',[1]='up',[2]='left',[3]='down'}
local function quote(s)
 return '"' .. tostring(s):gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n'):gsub('\r','') .. '"'
end
local function emit()
 if not gb_path or not generaldata or not generaldata.strings then return end
 local level=generaldata.strings[CURRLEVEL] or ''
 local objects={}
 for _,u in ipairs(units or {}) do
  if u.values and u.strings then
   table.insert(objects,'{"name":'..quote(u.strings[UNITNAME] or '')..',"x":'..tostring(u.values[XPOS] or -1)..',"y":'..tostring(u.values[YPOS] or -1)..',"direction":'..quote(gb_directions[u.values[DIR]] or 'unknown')..'}')
  end
 end
 gb_revision=gb_revision+1
 print('GAMEBENCH_STATE '..'{"level":'..quote(level)..',"won":'..tostring(gb_won)..',"moves":'..gb_moves..',"undos":'..gb_undos..',"restarts":'..gb_restarts..',"revision":'..gb_revision..',"width":'..tostring(roomsizex or 0)..',"height":'..tostring(roomsizey or 0)..',"objects":['..table.concat(objects,',')..'],'..GamebenchProgressJSON(gb_moves+gb_undos)..'}')
end
function GamebenchGoalTransition() emit() end
local gb_started=false
table.insert(mod_hook_functions.level_start,function()
 if gb_started and generaldata.flags[RESTARTED] then gb_restarts=gb_restarts+1 end
 gb_started=true;emit()
end)
table.insert(mod_hook_functions.turn_end,emit)
table.insert(mod_hook_functions.undoed_after,function() gb_undos=gb_undos+1;emit() end)
-- A restart request may only open confirmation; preserve the current attempt.
table.insert(mod_hook_functions.level_restart,emit)
table.insert(mod_hook_functions.command_given,function() gb_moves=gb_moves+1 end)
table.insert(mod_hook_functions.level_win,function() gb_won=true;emit() end)
local gb_frames=0
table.insert(mod_hook_functions.always,function() gb_frames=gb_frames+1;if gb_frames%30==0 then emit() end end)
