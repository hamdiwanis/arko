"""The same diagram in any style:  python3 architecture.py [aurora|aurora-dark|classic|dark]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
OUT = os.path.join(HERE, "..", "docs") + os.sep
from diagram import Diagram

style = sys.argv[1] if len(sys.argv) > 1 else "aurora"
d = Diagram(label="Parcel tracker: two client apps talk to the API service, which uses PostgreSQL and Redis; "
            "a worker takes jobs from Redis and calls two outside providers", style=style)

d.node("web", ["Web app", "customer, in the browser"], "screen")
d.node("mobile", ["Mobile app", "courier"], "screen")
d.node("api", ["API service", "one or more instances"])
d.node("redis", ["Redis", "queue and channel"], shape="store", logo="redis")
d.node("pg", ["PostgreSQL", "parcels and routes"], shape="store", logo="postgresql")
d.node("worker", ["Worker", "does the slow work"])
d.node("notify", ["Notification provider", "texts and emails"], "external")
d.node("maps", ["Maps provider", "arrival time"], "external")
d.grid([["web", "mobile"],
        ["api", "api"],
        ["redis", "pg"],
        ["worker", "worker"],
        ["notify", "maps"]],
       gap_x=60, groups=[("cluster", "Cluster", ["api", "redis", "pg", "worker"], "service")])

d.link("web_rest", "web", "api", "REST", shift=-10)
d.link("web_ws", "api", "web", "live positions", shift=10)
d.link("mob_rest", "mobile", "api", "its position")
d.link("enqueue", "api", "redis", "job", shift=-12)
d.link("subscribe", "redis", "api", "positions", shift=12)
d.link("api_pg", "api", "pg", "reads, writes")
d.link("jobs", "redis", "worker", "jobs")
d.link("eta_write", "worker", "pg", "arrival time")
d.link("send", "worker", "notify", "texts, emails")
d.link("eta", "worker", "maps", "asks arrival time")

d.legend(kinds=[("screen", "client app"), ("service", "our code"), ("store", "data store"), ("external", "outside provider")])
d.fit(); d.save(OUT + f"architecture-{style}.svg", png=False)
if style == "aurora":
    d.save_animated(OUT + "architecture-animated.svg", "How a parcel update travels", [
        ("1 · The courier's app posts its position", ["mobile", "api"], ["mob_rest"]),
        ("2 · The API pushes it to open browsers", ["api", "redis", "web"], ["subscribe", "web_ws"]),
        ("3 · A state change is saved and queued as a job", ["api", "pg", "redis"], ["api_pg", "enqueue"]),
        ("4 · The worker takes the job", ["redis", "worker"], ["jobs"]),
        ("5 · It asks for the arrival time and saves it", ["worker", "maps", "pg"], ["eta", "eta_write"]),
        ("6 · It tells the customer", ["worker", "notify"], ["send"]),
    ])
