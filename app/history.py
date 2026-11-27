from copy import deepcopy

class History:
    """Bounded snapshots of editable settings, never mesh or image buffers."""
    def __init__(self, limit=20):
        self.limit=limit
        self.reset(None)
    def reset(self, state):
        self.current=deepcopy(state);self.past=[];self.future=[]
    def record(self, state):
        if state==self.current:return False
        self.past.append(self.current)
        self.past=self.past[-self.limit:]
        self.current=deepcopy(state);self.future=[]
        return True
    def undo(self):
        if not self.past:return None
        self.future.append(self.current);self.current=self.past.pop()
        return deepcopy(self.current)
    def redo(self):
        if not self.future:return None
        self.past.append(self.current);self.current=self.future.pop()
        return deepcopy(self.current)
