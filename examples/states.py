import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
OUT = os.path.join(HERE, "..", "docs") + os.sep
from diagram import Diagram

d = Diagram(1000, 400, "The states of a parcel and the events that move it from one to the next")

names = ["created", "picked_up", "out_for_delivery", "delivered", "on_hold",
         "attempt_failed", "returned", "cancelled"]
W = 112   # fits the longest name, out_for_delivery (d.size gives 140 with generous padding)
H = 38
G = [80, 100, 118]                       # gaps between the four columns
X = [76]
for g in G: X.append(X[-1] + W + g)
Y0, Y1, Y2 = 30, 30 + H + 48, 30 + 2 * (H + 48)
cy = lambda y: y + H / 2
cx = lambda i: X[i] + W / 2

def state(name, col, y, kind): d.box(name, X[col], y, W, H, [name], kind=kind, pill=True)

state("on_hold", 1, Y0, "held")
state("created", 0, Y1, "neutral")
state("picked_up", 1, Y1, "neutral")
state("out_for_delivery", 2, Y1, "neutral")
state("delivered", 3, Y1, "good")
state("cancelled", 0, Y2, "bad")
state("attempt_failed", 2, Y2, "held")
state("returned", 3, Y2, "bad")

d.dot("start", 24, cy(Y1))
d.dot("end_delivered", X[3] + W + 32, cy(Y1), end=True)
d.dot("end_returned", X[3] + W + 32, cy(Y2), end=True)
d.dot("end_cancelled", 24, cy(Y2), end=True)

d.link("e_book", "start", "created", "books")
d.link("e_collect", "created", "picked_up", "collected")
d.link("e_load", "picked_up", "out_for_delivery", "loaded on van")
d.link("e_deliver", "out_for_delivery", "delivered", "handed over")
d.link("e_final1", "delivered", "end_delivered")

ym = (Y0 + H + Y1) / 2 + 4
d.link("e_hold", "picked_up", "on_hold", "put on hold", shift=-10, at=(cx(1) - 18, ym), anchor="end")
d.link("e_clear", "on_hold", "picked_up", "hold cleared", shift=10, at=(cx(1) + 18, ym), anchor="start")

ym = (Y1 + H + Y2) / 2 + 4
d.link("e_fail", "out_for_delivery", "attempt_failed", "nobody home", shift=-10, at=(cx(2) - 18, ym), anchor="end")
d.link("e_retry", "attempt_failed", "out_for_delivery", "retry next working day", shift=10, at=(cx(2) + 18, ym), anchor="start")
d.link("e_return", "attempt_failed", "returned", "3rd failed attempt")
d.link("e_final2", "returned", "end_returned")

d.link("e_cancel1", "created", "cancelled", "cancel")
d.link("e_cancel2", "picked_up", "cancelled", "cancel", via="v")
d.link("e_final3", "cancelled", "end_cancelled")

d.legend(kinds=[("neutral", "in progress"), ("held", "waiting"), ("good", "delivered, final"),
                ("bad", "ended without delivery, final")])
d.fit(); d.save(OUT + "states.svg", png=False)
