import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
OUT = os.path.join(HERE, "..", "docs") + os.sep
from diagram import Diagram

d = Diagram(label="Parcel states: created to delivered along the top; holds, failed attempts, returns and cancellation around it")
d.node("start", shape="dot"); d.node("end", shape="end")
for name, kind in [("created", "neutral"), ("picked_up", "neutral"), ("out_for_delivery", "neutral"), ("delivered", "good"),
                   ("on_hold", "held"), ("attempt_failed", "held"), ("returned", "bad"), ("cancelled", "bad")]:
    d.node(name, [name], kind, shape="pill")
d.grid([[None, None, "on_hold", None, None, None],
        ["start", "created", "picked_up", "out_for_delivery", "delivered", "end"],
        [None, "cancelled", None, "attempt_failed", "returned", None]],
       gap_x=[30, "collected", "loaded on van", "handed over", 30], gap_y=50)

d.link("s", "start", "created"); d.link("e", "delivered", "end")
d.link("a", "created", "picked_up", "collected")
d.link("b", "picked_up", "out_for_delivery", "loaded on van")
d.link("c", "out_for_delivery", "delivered", "handed over")
d.link("h1", "picked_up", "on_hold", "hold", shift=-10); d.link("h2", "on_hold", "picked_up", "cleared", shift=10)
d.link("f1", "out_for_delivery", "attempt_failed", "nobody home", shift=-10); d.link("f2", "attempt_failed", "out_for_delivery", "retry", shift=10)
d.link("r", "attempt_failed", "returned", "3rd failure")
d.link("x1", "created", "cancelled", "cancel"); d.link("x2", "picked_up", "cancelled", "cancel", via="v")
d.legend(kinds=[("neutral", "in progress"), ("held", "waiting"), ("good", "delivered"), ("bad", "ended without delivery")])
d.fit(); d.save(OUT + "states.svg", png=False)
