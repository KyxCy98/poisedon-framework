import os
from pathlib import Path

class directoryvalidate:
    def __init__(self, path):
        self.path = path

    def __v__(self):
        if not os.path.isdir(self.path):
            print(f"Folder {self.path} is not found, please install folder {self.path} before running me\nor just git pull again to reinstall behaviour")
            return False
        return True

class __dirvalidate__:
    def __init__(self, directory: str):
        self.__path__ = Path(directory)
        self.__check__ = ["plugins", "utils", "system", "module", "workspaces", "function"]

    def __v__(self):
        if not self.__path__.exists() or not self.__path__.is_dir():
            print(f"Folder {self.__path__} is not found, please install folder {self.__path__} before running me\nor just git pull again to reinstall behaviour")
            return False

        data = {}

        for item in self.__check__:
            itempath = self.__path__ / item
            data[item] = itempath.exists() and itempath.is_dir()

        for item, status in data.items():
            return True

        return all(data.values())