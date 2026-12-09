import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
OUT = os.path.join(HERE, "..", "docs") + os.sep
from diagram import Diagram

d = Diagram(900, 640, "Checkout with a saved card: reserve, charge, then confirm or release")

B, A, I, P = 110, 290, 470, 650          # lifeline x's
FX, FW = 20, 720

d.frame("ok", FX, 222, FW, 124, "charge succeeds")
d.frame("no", FX, 362, FW, 152, "charge declined")

for id, x in (("lb", B), ("la", A), ("li", I), ("lp", P)):
    d.lifeline(id, x, 64, 532)

W, H = 140, 44
d.box("browser", B - W / 2, 20, W, H, ["Browser"], kind="screen")
d.box("api", A - W / 2, 20, W, H, ["Shop API"], kind="service")
d.box("inv", I - W / 2, 20, W, H, ["Inventory service"], kind="service")
d.box("pay", P - W / 2, 20, W, H, ["Payment provider"], kind="external")

def msg(id, a, b, y, label, dashed=False, mid=None):
    d.edge(id, [(a, y), (b, y)], label, at=(mid or (a + b) / 2, y - 7), anchor="middle", dashed=dashed)

msg("m1", B, A, 100, "order")
msg("m2", A, I, 132, "reserve items")
msg("m3", I, A, 164, "reserved 10 min", dashed=True)
msg("m4", A, P, 196, "charge saved card", mid=(I + P) / 2)

msg("s1", P, A, 262, "charge id", dashed=True, mid=(I + P) / 2)
msg("s2", A, I, 294, "confirm reservation")
msg("s3", A, B, 326, "order confirmation", dashed=True)

msg("f1", P, A, 402, "decline reason", dashed=True, mid=(I + P) / 2)
msg("f2", A, I, 434, "release reservation")
msg("f3", A, B, 466, "decline", dashed=True)
d.note(B + 12, 484, ["shows a message,", "keeps the basket"])

d.legend(kinds=[("screen", "client"), ("service", "our service"), ("external", "third party")],
         lines=[("request", False, False, None), ("answer", True, False, None)])
d.fit(); d.save(OUT + "sequence.svg", png=False)
