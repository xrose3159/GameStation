-- Private native state tree. Undo restores a parent pointer, never merges branches.
-- All gameplay calls retain their original arguments and return values.
local G={attempts={},revision=0,undo=setmetatable({},{__mode='k'}),events={}}
local properties={'you','you2','win','stop','push','pull','defeat','sink','hot','melt','open','shut','weak','float','shift','move','swap','safe','up','down','left','right','fall','tele','more','word'}
local function uid(f) if not f or f==2 then return nil end return mmf.newObject(f).values[ID] end
local function active() return generaldata and generaldata.strings[CURRLEVEL]==GamebenchGradientLevel end
local function prop(u,p) return hasfeature(getname(u),'is',p,u.fixed,u.values[XPOS],u.values[YPOS])~=nil end
local function event(e) if active() then table.insert(G.events,e) end end
local collect
local old_cause=GamebenchCause
function GamebenchCause(kind,target,other)
 old_cause(kind,target,other)
 local id=uid(target);if not id then return end
 local u=mmf.newObject(target)
 event({kind=kind,id=id,other=uid(other),name=u.strings[UNITNAME],x=u.values[XPOS],y=u.values[YPOS]})
end
local old_push=GamebenchPush
function GamebenchPush(target,x,y,reason,pulling)
 old_push(target,x,y,reason,pulling)
 local id=uid(target);if not id then return end
 local u=mmf.newObject(target)
 event({kind='push',id=id,name=u.strings[UNITNAME],x=x,y=y,reason=reason,pulling=pulling or false,open=prop(u,'open'),hot=prop(u,'hot')})
end
local old_shift=GamebenchShift
function GamebenchShift(target,belt,x,y)
 old_shift(target,belt,x,y)
 if uid(target) then event({kind='shift',id=uid(target),other=uid(belt),x=x,y=y}) end
end
local old_has=GamebenchHas
function GamebenchHas(parent,object,created)
 old_has(parent,object,created)
 if uid(parent) then event({kind='has',id=uid(parent),name=object,created=uid(created)}) end
end
local old_swap=GamebenchSwap
function GamebenchSwap(mover,target,x,y,tx,ty,reason)
 if old_swap then old_swap(mover,target,x,y,tx,ty,reason) end
 if uid(mover) and uid(target) then event({kind='swap',id=uid(mover),other=uid(target),x=x,y=y,tx=tx,ty=ty,reason=reason}) end
end
function GamebenchTransform(parent,created,name,result,x,y,dir)
 event({kind='transform',id=parent,created=created,name=name,result=result,x=x,y=y,direction=dir})
end
function GamebenchMapTransform(result)
 if active() then G.goal='map_transform';event({kind='map_transform',id=1,result=result});if collect then collect() end;if GamebenchGoalTransition then GamebenchGoalTransition() end end
end
local function rules()
 local result={}
 for _,f in ipairs(features or {}) do
  local w=f[1];local row={subject=w[1],verb=w[2],object=w[3],units={},text_ids={}}
  local function ids(v)
   if type(v)=='table' then for _,a in ipairs(v) do ids(a) end
   elseif type(v)=='number' and v~=1 and v~=2 then local id=uid(v);if id then table.insert(row.text_ids,id) end end
  end
  ids(f[3] or {})
  for _,u in ipairs(units or {}) do
   if getname(u)==w[1] and testcond(f[2],u.fixed,u.values[XPOS],u.values[YPOS]) then table.insert(row.units,u.values[ID]) end
  end
  row.level_active=w[1]=='level' and testcond(f[2],1) or false
  table.insert(result,row)
 end
 return result
end
local function board()
 local result={}
 for _,u in ipairs(units or {}) do
  local row={id=u.values[ID],name=u.strings[UNITNAME],x=u.values[XPOS],y=u.values[YPOS],direction=u.values[DIR],props={}}
  for _,p in ipairs(properties) do if prop(u,p) then table.insert(row.props,p) end end
  table.insert(result,row)
 end
 return result
end
collect=function()
 if not active() then return end
 local a=G.attempts[#G.attempts];if not a then return end
 G.revision=G.revision+1
 local current=board();local prior=G.boards and G.boards[G.current];local s={id=G.revision,parent=G.current,events=G.events,rules=rules(),goal=G.goal or 'ordinary'}
 G.boards=G.boards or {}
 if not prior then s.board=current else
  s.changed={};s.removed={};local before,after={},{}
  for _,u in ipairs(prior) do before[u.id]=u end
  for _,u in ipairs(current) do
   after[u.id]=true;local b=before[u.id]
   if not b or b.name~=u.name or b.x~=u.x or b.y~=u.y or b.direction~=u.direction or table.concat(b.props,',')~=table.concat(u.props,',') then table.insert(s.changed,u) end
  end
  for id in pairs(before) do if not after[id] then table.insert(s.removed,id) end end
 end
 table.insert(a.snapshots,s);G.boards[s.id]=current;G.current=s.id;G.events={}
end
local started=false
table.insert(mod_hook_functions.level_start,function()
 if not active() then return end
 if not started or generaldata.flags[RESTARTED] then
  table.insert(G.attempts,{id=#G.attempts,snapshots={}})
  G.current=nil;G.events={};G.boards={};G.goal='ordinary';G.undo=setmetatable({},{__mode='k'})
 end
 started=true;collect()
end)
table.insert(mod_hook_functions.command_given,function()
 if active() and undobuffer and undobuffer[1] then G.undo[undobuffer[1]]=G.current;G.events={} end
end)
table.insert(mod_hook_functions.turn_end,collect)
table.insert(mod_hook_functions.level_win,collect)
table.insert(mod_hook_functions.undoed,function()
 if active() then G.restore=undobuffer and G.undo[undobuffer[2]] end
end)
table.insert(mod_hook_functions.undoed_after,function()
 if active() then assert(G.restore,'Missing native gradient undo parent');G.current=G.restore;G.goal='ordinary';G.restore=nil;G.events={} end
end)
local function json(v)
 if type(v)=='nil' then return 'null' end
 if type(v)=='boolean' or type(v)=='number' then return tostring(v) end
 if type(v)=='string' then return '"'..v:gsub('\\','\\\\'):gsub('"','\\"'):gsub('\n','\\n')..'"' end
 local out={}
 if #v>0 then for _,x in ipairs(v) do table.insert(out,json(x)) end return '['..table.concat(out,',')..']' end
 for k,x in pairs(v) do table.insert(out,json(tostring(k))..':'..json(x)) end
 return '{'..table.concat(out,',')..'}'
end
-- Appended snapshots are never changed, so each one is printed once: a state
-- line carries only snapshots added since the previous line, and the session
-- rebuilds gradient_attempts from them. Reprinting the whole tree every emit
-- grew the log quadratically and slowed native frames in long episodes.
local emitted={}
local function appended()
 local out={}
 for i,a in ipairs(G.attempts) do
  local from=emitted[i]
  if from==nil or from<#a.snapshots then
   local rows={}
   for j=(from or 0)+1,#a.snapshots do table.insert(rows,json(a.snapshots[j])) end
   table.insert(out,'{"attempt":'..json(a.id)..',"start":'..(from or 0)..',"snapshots":['..table.concat(rows,',')..']}')
   emitted[i]=#a.snapshots
  end
 end
 return '['..table.concat(out,',')..']'
end
local old_json=GamebenchProgressJSON
function GamebenchProgressJSON(actions)
 if not active() then return old_json(actions) end
 return '"progress_collector":"baba-native-state-tree-v1","stage_collector":"baba-stage-evidence-v2","native_goal_kind":'..json(G.goal or 'ordinary')..',"native_puzzle_actions":'..actions..
  ',"gradient_level":'..json(GamebenchGradientLevel)..',"gradient_attempts_append":'..appended()..
  ',"gradient_attempt_count":'..#G.attempts..',"gradient_active_state":'..json(G.current)
end
