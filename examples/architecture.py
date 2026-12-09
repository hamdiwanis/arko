"""The same diagram in any style:  python3 architecture.py [classic|dark|aurora|aurora-dark]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
OUT = os.path.join(HERE, "..", "docs") + os.sep
from diagram import Diagram

style = sys.argv[1] if len(sys.argv) > 1 else "classic"
aurora = style.startswith("aurora")
d = Diagram(700, 700, "Parcel tracker: two client apps talk to the API service, which uses PostgreSQL and Redis; "
            "a worker takes jobs from Redis and calls two outside providers", style=style)

W = 214 if aurora else 170        # aurora cards carry an icon chip, so they are wider
XA, XB = 80, 80 + W + 60          # two columns
FULL = XB + W - XA                # a box spanning both columns
SH = 60 if aurora else 90         # a store is a card in aurora, a cylinder in classic
Y = [20, 150, 254, 254 + SH + 48, 254 + SH + 168]

d.group("cluster", XA - 14, 120, FULL + 28, Y[3] + 70 - 120, "Cluster", kind="service")
d.box("web", XA, Y[0], W, 56, ["Web app", "customer, in the browser"], kind="screen")
d.box("mobile", XB, Y[0], W, 56, ["Mobile app", "courier"], kind="screen")
d.box("api", XA, Y[1], FULL, 56, ["API service", "one or more instances"])
d.store("redis", XA, Y[2], W, SH, ["Redis", "queue and channel"], logo="redis")
d.store("pg", XB, Y[2], W, SH, ["PostgreSQL", "parcels and routes"], logo="postgresql")
d.box("worker", XA, Y[3], FULL, 56, ["Worker", "does the slow work"])
d.box("notify", XA, Y[4], W, 56, ["Notification provider", "texts and emails"], kind="external")
d.box("maps", XB, Y[4], W, 56, ["Maps provider", "estimated arrival time"], kind="external")

d.link("web_rest", "web", "api", "REST", shift=-10, at=(XA + W / 2 - 22, 98), anchor="end")
d.link("web_ws", "api", "web", "live positions", shift=10)
d.link("mob_rest", "mobile", "api", "REST: its position")
d.link("enqueue", "api", "redis", "job", shift=-12, at=(XA + W / 2 - 24, Y[1] + 80), anchor="end")
d.link("subscribe", "redis", "api", "positions", shift=12)
d.link("api_pg", "api", "pg", "reads, writes")
d.link("jobs", "redis", "worker", "jobs")
d.link("eta_write", "worker", "pg", "arrival time")
d.link("send", "worker", "notify", "texts, emails")
d.link("eta", "worker", "maps", "asks arrival time")

d.legend(kinds=[("screen", "client app"), ("service", "our code"), ("store", "data store"), ("external", "outside provider")])
d.fit(); d.save(OUT + f"architecture-{style}.svg", png=False)
if style == "classic":
    d.save_animated(OUT + "architecture-animated.svg", "How a parcel update travels", [
        ("1 · The courier's app posts its position", ["mobile", "api"], ["mob_rest"]),
        ("2 · The API pushes it to open browsers", ["api", "redis", "web"], ["subscribe", "web_ws"]),
        ("3 · A state change is saved and queued as a job", ["api", "pg", "redis"], ["api_pg", "enqueue"]),
        ("4 · The worker takes the job", ["redis", "worker"], ["jobs"]),
        ("5 · It asks for the arrival time and saves it", ["worker", "maps", "pg"], ["eta", "eta_write"]),
        ("6 · It tells the customer", ["worker", "notify"], ["send"]),
    ])
