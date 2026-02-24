# filehandler.py
# Written by: Maor Malka
# Purpose: a singleton object which holds refferences to all open files

class TliFileHandler:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TliFileHandler, cls).__new__(cls)
            cls._instance.data = {}
        return cls._instance

    def __getitem__(self, key):
        return self.data.get(key)

    def __setitem__(self, key, value):
        self.data[key] = value

    def __delitem__(self, key):
        if key in self.data:
            del self.data[key]

    def __contains__(self, key):
        return key in self.data

    def __iter__(self):
        return iter(self.data)

    def keys(self):
        return self.data.keys()

    def values(self):
        return self.data.values()

    def items(self):
        return self.data.items()
    
    def get(self, key, default=None):
        if key in self.data:
            return self.data[key]
        else:
            return default

    def __repr__(self):
        return repr(self.data)