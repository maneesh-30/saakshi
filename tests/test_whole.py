"""A page with no place to sign may be cut off:  python tests/test_whole.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from app import whole
r = lambda verdict="NO MISMATCH", kind="address_change": dict(verdict=verdict, kind=kind, why="It matches.", say="It matches.")
assert whole(r(), "CHANGE OF ADDRESS FORM. Signature or thumb impression")["verdict"] == "NO MISMATCH"
cut = whole(r(), "CHANGE OF ADDRESS FORM. Please record the new address"); assert cut["verdict"] == "CANNOT TELL" and "whole page" in cut["say"]
assert whole(r("MISMATCH"), "CHANGE OF ADDRESS FORM")["verdict"] == "MISMATCH"   # a warning is never softened
more = whole(r(kind="other"), "NON-DISCLOSURE AGREEMENT. This agreement is made between"); assert more["verdict"] == "NO MISMATCH" and "other pages" in more["say"]
print("4 whole page checks passed")
