import pickle
OK = ("numpy", "pandas", "builtins")
class Safe(pickle.Unpickler):
    def find_class(self, mod, name):
        if mod.split(".")[0] in OK and not (mod == "builtins" and name not in ("slice", "list", "dict", "tuple", "set", "frozenset", "complex")):
            return super().find_class(mod, name)
        raise pickle.UnpicklingError(f"blocked {mod}.{name}")
def load(path):
    with open(path, "rb") as f:
        return Safe(f).load()
