"""Read JSON Schemas from installed package resources."""
from importlib.resources import files
_NAMES={"shot","timeline","report"}
def schema_text(name):
 if name not in _NAMES: raise ValueError(f"Unknown schema: {name}")
 return files("omniedit_common").joinpath("schemas",name+".schema.json").read_text(encoding="utf-8")
def schema_path(name):
 if name not in _NAMES: raise ValueError(f"Unknown schema: {name}")
 return files("omniedit_common").joinpath("schemas",name+".schema.json")
