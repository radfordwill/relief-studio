"""Local recent-project paths; never embeds project contents."""
from pathlib import Path
from preferences import read_preferences,write_preferences,DEFAULT_PATH

def read_recent(path=DEFAULT_PATH):
    values=read_preferences(path).get('recent_projects',[])
    if not isinstance(values,list):return []
    result=[];seen=set()
    for item in values:
        if not isinstance(item,str) or not item or '\0' in item:continue
        key=item.casefold()
        if key not in seen:result.append(item);seen.add(key)
    return result[:10]

def remember(project,path=DEFAULT_PATH):
    project=str(Path(project).resolve())
    data=read_preferences(path)
    data['recent_projects']=([project]+[p for p in read_recent(path) if p.casefold()!=project.casefold()])[:10]
    write_preferences(data,path)

def forget(project,path=DEFAULT_PATH):
    data=read_preferences(path)
    data['recent_projects']=[p for p in read_recent(path) if p.casefold()!=project.casefold()]
    write_preferences(data,path)

def clear(path=DEFAULT_PATH):
    data=read_preferences(path);data['recent_projects']=[];write_preferences(data,path)
