-- Candidate private rubric for original 5level (Off Limits), not a solver.
-- No gameplay writes: observe native pushes, rule properties and real units.
local O={attempt=0,revision=0,attempts={{id=0,snapshots={}}},undo=setmetatable({},{__mode='k'})}
local names={'boundary_effect','leave_enclosure','hazard_passage','winning_contact_available'}
local function active() return generaldata and generaldata.strings and generaldata.strings[CURRLEVEL]=='5level' end
local function clone(v) if type(v)~='table' then return v end local r={} for k,x in pairs(v) do r[k]=clone(x) end return r end
local function fresh() return {flags={},push={}} end
local function prop(u,p) return hasfeature(getname(u),'is',p,u.fixed,u.values[XPOS],u.values[YPOS])~=nil end
local function you(u) return prop(u,'you') or prop(u,'you2') end
local function cell(x,y) return x..','..y end
O.current=fresh()
local function record()
 local ids={};for _,name in ipairs(names) do if O.current.flags[name] then table.insert(ids,name) end end
 local signature=table.concat(ids,',');local a=O.attempts[#O.attempts]
 -- Repeated wall-clock observations cannot enlarge the scoring history.
 if a.last_signature==signature then return end
 O.revision=O.revision+1;a.last_signature=signature
 table.insert(a.snapshots,{revision=O.revision,milestones=ids})
end
local function component(blocked,x,y)
 local seen={};local q={{x,y}};local head=1
 while head<=#q do
  local p=q[head];head=head+1;local k=cell(p[1],p[2])
  if p[1]>=0 and p[1]<roomsizex and p[2]>=0 and p[2]<roomsizey and not blocked[k] and not seen[k] then
   seen[k]=true
   table.insert(q,{p[1]+1,p[2]});table.insert(q,{p[1]-1,p[2]})
   table.insert(q,{p[1],p[2]+1});table.insert(q,{p[1],p[2]-1})
  end
 end
 return seen
end
local function initialize()
 O.current=fresh();O.walls={};O.words={};local blocked={};local start,goal
 for _,u in ipairs(units or {}) do
  local n,x,y=u.strings[UNITNAME],u.values[XPOS],u.values[YPOS];local id=u.values[ID]
  -- Locked original level: WALL/ROCK IS STOP, SKULL IS DEFEAT.
  -- Movable text is deliberately omitted from the relaxed baseline component;
  -- ordinary text pushing alone cannot earn an enclosure-crossing milestone.
  if n=='wall' or n=='rock' or n=='skull' then blocked[cell(x,y)]=true end
  if n=='wall' then O.walls[id]=true end
  if (n=='text_wall' and x==13 and y==10) or (n=='text_is' and x==14 and y==10)
    or (n=='text_stop' and x==15 and y==10) then O.words[id]=true end
  if n=='baba' and x==9 and y==7 then start={x,y} end
  if n=='flag' and x==18 and y==4 then goal={x,y} end
 end
 assert(start and goal,'Off Limits original anchors differ')
 local count=0;for _ in pairs(O.words) do count=count+1 end
 assert(count==3,'Off Limits original WALL IS STOP anchors differ')
 O.start_region=component(blocked,start[1],start[2]);O.goal_region=component(blocked,goal[1],goal[2])
 assert(not O.start_region[cell(goal[1],goal[2])],'Off Limits regions are not initially separated')
 record()
end
local old_push=GamebenchPush
function GamebenchPush(target,x,y,reason,pulling)
 old_push(target,x,y,reason,pulling)
 if not active() or reason~='you' or pulling or not target or target==2 then return end
 local u=mmf.newObject(target);local id=u.values[ID]
 if O.words[id] then O.current.push[id]={x=x,y=y} end
end
local function safe_win_neighbor(u,all)
 -- Exact level has no MOVE/SHIFT/SWAP/FLOAT words; no moving hazard is
 -- predicted here. Conservatively reject any blocking or lethal destination.
 local ux,uy=u.values[XPOS],u.values[YPOS]
 for _,d in ipairs({{1,0},{-1,0},{0,1},{0,-1}}) do
  local x,y=ux+d[1],uy+d[2];local win=false;local unsafe=false
  if x>=0 and x<roomsizex and y>=0 and y<roomsizey then
   for _,v in pairs(all) do
    if v.values[XPOS]==x and v.values[YPOS]==y and prop(u,'float')==prop(v,'float') then
     if prop(v,'win') then win=true end
     if prop(v,'stop') or prop(v,'push') or prop(v,'pull') or prop(v,'defeat') or prop(v,'sink')
       or (prop(v,'hot') and prop(u,'melt')) or (prop(v,'open') and prop(u,'shut'))
       or (prop(v,'shut') and prop(u,'open')) or prop(u,'weak') then unsafe=true end
    end
   end
   if win and not unsafe then return true end
  end
 end
 return false
end
local function collect()
 if not active() or not featureindex or not O.start_region then return end
 local all={};local controlled={}
 for _,u in ipairs(units or {}) do all[u.values[ID]]=u;if you(u) then table.insert(controlled,u) end end
 local flags=O.current.flags;local displaced=false
 for id,p in pairs(O.current.push) do
  local u=all[id];if u and (u.values[XPOS]~=p.x or u.values[YPOS]~=p.y) then displaced=true end
 end
 local walls,stopped=0,0
 for id in pairs(O.walls) do local u=all[id];if u then walls=walls+1;if prop(u,'stop') then stopped=stopped+1 end end end
 if displaced and walls>0 and stopped==0 and #controlled>0 then flags.boundary_effect=true end
 for _,u in ipairs(controlled) do
  local k=cell(u.values[XPOS],u.values[YPOS])
  if not O.start_region[k] and flags.boundary_effect then flags.leave_enclosure=true end
  if O.goal_region[k] then flags.hazard_passage=true end
 end
 -- Read the contact condition from this state, not a union of past states.
 flags.winning_contact_available=false
 for _,u in ipairs(controlled) do if safe_win_neighbor(u,all) then flags.winning_contact_available=true end end
 O.current.push={};record()
end
local original_json=GamebenchProgressJSON
function GamebenchProgressJSON(actions)
 if not active() then return original_json(actions) end
 local attempts={}
 for _,a in ipairs(O.attempts) do
  local snapshots={}
  for _,s in ipairs(a.snapshots) do
   local ids={};for _,id in ipairs(s.milestones) do table.insert(ids,'"'..id..'"') end
   table.insert(snapshots,'{"revision":'..s.revision..',"milestones":['..table.concat(ids,',')..']}')
  end
  table.insert(attempts,'{"id":'..a.id..',"snapshots":['..table.concat(snapshots,',')..']}')
 end
 return '"progress_collector":"baba-offlimits-causal-v1","native_puzzle_actions":'..actions..',"progress_attempts":['..table.concat(attempts,',')..']'
end
local started=false
table.insert(mod_hook_functions.level_start,function()
 if not active() then return end
 if started and generaldata.flags[RESTARTED] then
  O.attempt=O.attempt+1;table.insert(O.attempts,{id=O.attempt,snapshots={}})
  O.undo=setmetatable({},{__mode='k'});O.restore=nil
 end
 started=true;initialize()
end)
table.insert(mod_hook_functions.command_given,function()
 if active() and undobuffer and undobuffer[1] then O.undo[undobuffer[1]]=clone(O.current);O.current.push={} end
end)
table.insert(mod_hook_functions.turn_end,collect)
table.insert(mod_hook_functions.level_win,collect)
table.insert(mod_hook_functions.undoed,function() if active() then O.restore=undobuffer and clone(O.undo[undobuffer[2]]) end end)
table.insert(mod_hook_functions.undoed_after,function() if active() then O.current=O.restore or fresh();O.restore=nil;record() end end)
