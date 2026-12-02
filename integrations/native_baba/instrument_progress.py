"""Append observers only at the original engine's causal effect boundaries."""
import hashlib
from pathlib import Path


def instrument(source,output,*,insulation=False,gradient=False):
    hashes={}
    def replace_once(text,old,new):
        if text.count(old)!=1:raise ValueError('Baba native effect boundary changed: '+old[:70])
        return text.replace(old,new)
    for name in ('blocks.lua','movement.lua','tools.lua','convert.lua'):
        original=(source/name).read_text();s=original
        if name=='blocks.lua':
            if gradient:
                start=s.index('local issink =');end=s.index('local isboom =',start)
                part=s[start:end]
                target='table.insert(delthese, b)'
                part=replace_once(part,target,'GamebenchCause("sink",b,unit.fixed)\n'+target)
                target='table.insert(delthese, unit.fixed)'
                part=replace_once(part,target,'GamebenchCause("sink",unit.fixed,unit.fixed)\n'+target)
                s=s[:start]+part+s[end:]
                start=s.index('local isweak =');end=s.index('local ismelt =',start)
                part=s[start:end]
                part=replace_once(part,target,'GamebenchCause("weak",unit.fixed,v)\n'+target)
                s=s[:start]+part+s[end:]
            start=s.index('local ismelt =');end=s.index('local isyou =',start)
            part=s[start:end];target='table.insert(delthese, unit.fixed)'
            part=replace_once(part,target,'GamebenchCause("melt",unit.fixed,d)\n\t\t\t\t\t\t\t'+target);s=s[:start]+part+s[end:]
            start=s.index('local isshut =');end=s.index('local iseat =',start)
            part=s[start:end];part=replace_once(part,target,'GamebenchCause("lock",unit.fixed,b)\n\t\t\t\t\t\t\t\t'+target);s=s[:start]+part+s[end:]
        elif name=='movement.lua':
            if insulation:
                start=s.index('local swapped = {}');end=s.index('local swaps = findfeatureat',start)
                part=s[start:end]
                target='addaction(b,{"update",x,y,nil})'
                part=replace_once(part,target,target+'\n GamebenchSwap(data.unitid,b,x,y,x+ox,y+oy,data.reason)')
                s=s[:start]+part+s[end:]
            start=s.index('if (reason == "lock") then');end=s.index('elseif (reason == "eat") then',start)
            part=s[start:end]
            for call,first,second in [('delete(b,bx,by)','b','unitid'),('delete(unitid,x,y)','unitid','b')]:
                part=replace_once(part,call,f'GamebenchCause("lock",{first},{second})\n\t\t\t\t\t\t\t'+call)
            s=s[:start]+part+s[end:]
            target='table.insert(moving_units, {unitid = b, reason = "shift", state = 0, moves = 1, dir = unit.values[DIR], xpos = x, ypos = y})'
            s=replace_once(s,target,target+'\n GamebenchShift(b,v,x,y)')
            start=s.index('function dopush(');end=s.index('\nfunction ',start+1)
            part=s[start:end]
            target='table.insert(movelist, {unitid,ox,oy,dir,specials,x,y})'
            part=replace_once(part,target,target+'\n GamebenchPush(unitid,x,y,reason,pulling)')
            s=s[:start]+part+s[end:]
        elif name=='tools.lua':
            target='create(object,x,y,dir,nil,nil,nil,nil,leveldata)'
            s=replace_once(s,target,'local gb_created=create(object,x,y,dir,nil,nil,nil,nil,leveldata)\n GamebenchHas(unitid,object,gb_created)')
        elif gradient:
            target='newunit.originalname = unit.originalname'
            s=replace_once(s,target,target+'\n GamebenchTransform(baseingameid,ingameid,name,mat2,x,y,dir)')
            target='table.insert(levelmats, mat2)'
            s=replace_once(s,target,target+'\n GamebenchMapTransform(mat2)')
        (output/name).write_text(s)
        hashes[name]={'source_sha256':hashlib.sha256(original.encode()).hexdigest(),'instrumented_sha256':hashlib.sha256(s.encode()).hexdigest()}
    return hashes
