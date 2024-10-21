class AdvancedDictionary(object):
    def __init__(
        self,
        value: dict | None = None
    ) -> None:
        self.value = value

    def _set_path_dict(self, path, value):
        if path == None or len(path) == 0 or self.value == None:
            return self.value
        
        ret_val = self.value
        for id in range(len(path)):
            p = path[id]
            if p not in ret_val:
                if id == len(path) - 1:
                    ret_val[p] = value
                else:
                    ret_val[p] = { }
            ret_val = ret_val[p]
    
    def _get_path_dict(self, path):
        if path == None or len(path) == 0 or self.value == None:
            return self.value
        
        ret_val = self.value
        for p in path:
            if p not in ret_val:
                return None
            ret_val = ret_val[p]

        return ret_val
    
    #string path must be in format $.[key].[key].[key]
    def _format_path(self, path):
        if path == None:
            return None

        if isinstance(path, str):
            path = path.split('.')
            path = path[1:] if path[0] == '$' else path
        
        return path

    def get_value(self, path = None):
        return self._get_path_dict(self._format_path(path))
    
    def set_value(self, value, path = None):
        self._set_path_dict(self._format_path(path), value)
        return self.value
    
    def from_pathed_dict(pathed_dict:dict):
        ret_val =AdvancedDictionary({})

        for k,v in pathed_dict.items():
            ret_val.set_value(v, k)

        return ret_val