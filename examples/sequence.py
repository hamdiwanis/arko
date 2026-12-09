import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
OUT = os.path.join(HERE, "..", "docs") + os.sep
from diagram import Diagram

d = Diagram(label="Checking out with a saved card: the shop API reserves the items, charges the card, then confirms or releases the reservation")
d.sequence(
    [("b", ["Browser"], "screen"), ("api", ["Shop API"]), ("inv", ["Inventory service"]), ("pay", ["Payment provider"], "external")],
    [("b", "api", "order"),
     ("api", "inv", "reserve items"),
     ("inv", "api", "reserved 10 min", True),
     ("api", "pay", "charge saved card"),
     ("charge succeeds", [("pay", "api", "charge id", True), ("api", "inv", "confirm reservation"), ("api", "b", "order confirmation", True)]),
     ("charge declined", [("pay", "api", "decline reason", True), ("api", "inv", "release reservation"), ("api", "b", "decline", True)])])
d.legend(kinds=[("screen", "client"), ("service", "our service"), ("external", "third party")],
         lines=[("request", False, False, None), ("answer", True, False, None)])
d.fit(); d.save(OUT + "sequence.svg", png=False)
